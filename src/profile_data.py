"""Audit CSV berita secara streaming (Phase 1); tidak mengubah dataset mentah."""

import argparse
import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

COLUMNS = (
    "id", "source", "title", "image", "url", "content", "date",
    "embedding", "created_at", "updated_at", "summary",
)
EXPECTED_SHA256 = "cdde95f6de7c2f6a2af5d52df532f934f5ddb7381a59b3d1f99e7a475deadcbb"


def profile_csv(stream, size_bytes, sha256):
    """Menghitung profil tanpa menampung embedding atau isi artikel di memori."""
    csv.field_size_limit(max(csv.field_size_limit(), 100_000_000))
    reader = csv.DictReader(stream)
    if tuple(reader.fieldnames or ()) != COLUMNS:
        raise ValueError("Skema bukan data.csv yang diharapkan; periksa file sumber.")

    missing = Counter({column: 0 for column in COLUMNS})
    sources, days, months = Counter(), Counter(), Counter()
    ids, urls = set(), set()
    rows = malformed = invalid_dates = duplicate_ids = duplicate_urls = embedding_bytes = 0
    earliest = latest = None

    for row in reader:
        rows += 1
        if None in row or any(row.get(c) is None for c in COLUMNS):
            malformed += 1
        for column in COLUMNS:
            if not (row.get(column) or "").strip():
                missing[column] += 1

        source = (row.get("source") or "").strip()
        if source:
            sources[source] += 1
        article_id = (row.get("id") or "").strip()
        if article_id:
            duplicate_ids += article_id in ids
            ids.add(article_id)
        url = (row.get("url") or "").strip()
        if url:
            duplicate_urls += url in urls
            urls.add(url)

        try:
            dt = datetime.fromisoformat(row.get("date") or "")
            dt = dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except (TypeError, ValueError, OverflowError):
            invalid_dates += 1
        else:
            earliest = dt if earliest is None else min(earliest, dt)
            latest = dt if latest is None else max(latest, dt)
            days[dt.date().isoformat()] += 1
            months[dt.strftime("%Y-%m")] += 1

        embedding_bytes += len((row.get("embedding") or "").encode("utf-8"))

    return {
        "source_dataset": "iqballx/indonesian_news_datasets",
        "source_file": "data.csv",
        "file_size_bytes": size_bytes,
        "sha256": sha256,
        "matches_reference_sha256": sha256 == EXPECTED_SHA256,
        "column_count": len(COLUMNS),
        "columns": list(COLUMNS),
        "row_count": rows,
        "source_counts": dict(sorted(sources.items())),
        "unique_source_count": len(sources),
        "earliest_date_utc": earliest.isoformat() if earliest else None,
        "latest_date_utc": latest.isoformat() if latest else None,
        "observed_day_count_utc": len(days),
        "monthly_counts_utc": dict(sorted(months.items())),
        "malformed_row_count": malformed,
        "invalid_date_count": invalid_dates,
        "missing_or_blank_counts": dict(missing),
        "unique_nonempty_ids": len(ids),
        "duplicate_id_rows": duplicate_ids,
        "unique_nonempty_urls": len(urls),
        "duplicate_url_rows": duplicate_urls,
        "embedding_utf8_payload_bytes": embedding_bytes,
        "embedding_payload_pct_of_raw_bytes": round(
            100 * embedding_bytes / size_bytes, 2
        ) if size_bytes else 0.0,
    }


def profile_file(path):
    """Baca file CSV atau anggota data.csv di ZIP, tanpa mengekstrak ZIP."""
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            info = archive.getinfo("data.csv")
            with archive.open(info) as raw:
                digest = hashlib.file_digest(raw, "sha256").hexdigest()
            with archive.open(info) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
                return profile_csv(text, info.file_size, digest)
    with path.open("rb") as raw:
        digest = hashlib.file_digest(raw, "sha256").hexdigest()
    with path.open("r", encoding="utf-8-sig", newline="") as text:
        return profile_csv(text, path.stat().st_size, digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw/data.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/profile_raw.json"))
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("File input dan output harus berbeda.")
    result = profile_file(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    args.output.write_text(payload, encoding="utf-8")
    print(payload)
    if not result["matches_reference_sha256"]:
        print("PERINGATAN: SHA-256 tidak sama dengan snapshot sumber yang dicatat.")


if __name__ == "__main__":
    main()
