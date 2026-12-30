"""Siapkan paket publik Hugging Face dari whitelist metadata/kata kunci saja."""

import argparse
import json
import shutil
from pathlib import Path

import pyarrow.parquet as pq

PROCESSED = Path("data/processed")
CARD = Path("docs/hf_dataset_card.md")
PROFILE = Path("data/profile_processed.json")
STAGING = Path("data/processed/hf_publish")

PUBLIC_SCHEMAS = {
    "berita.parquet": {
        "id", "sumber", "tanggal", "kategori", "url", "panjang_kata", "memiliki_isi",
    },
    "kata_kunci.parquet": {"id", "kata_kunci"},
}
ALLOWED_STAGE_FILES = {
    "README.md", "data/berita.parquet", "data/kata_kunci.parquet",
}


def stage_public_dataset(processed=PROCESSED, profile=PROFILE, card=CARD, destination=STAGING):
    """Verifikasi skema dan jumlah baris; tidak membaca atau menyalin teks lokal."""
    processed, profile, card, destination = map(Path, (processed, profile, card, destination))
    if destination.resolve() == processed.resolve():
        raise ValueError("Folder staging harus terpisah dari seluruh output processed.")
    report = json.loads(profile.read_text(encoding="utf-8"))
    if not report.get("matches_reference_sha256"):
        raise ValueError("Dataset tidak cocok dengan snapshot sumber.")

    if destination.exists():
        existing = {
            p.relative_to(destination).as_posix()
            for p in destination.rglob("*") if p.is_file() or p.is_symlink()
        }
        unexpected = existing - ALLOWED_STAGE_FILES
        if unexpected:
            raise ValueError(f"Staging berisi file di luar whitelist: {sorted(unexpected)}")
    # Preflight membaca metadata saja, sebelum menulis file staging.
    for name, allowed in PUBLIC_SCHEMAS.items():
        source = processed / name
        pf = pq.ParquetFile(source)
        if set(pf.schema_arrow.names) != allowed:
            raise ValueError(f"Skema publik tidak sesuai whitelist: {name}")
        expected_rows = report["clean_rows"] if name == "berita.parquet" else report["keyword_document_pairs"]
        if pf.metadata.num_rows != expected_rows:
            raise ValueError(f"Jumlah baris berbeda dari profil: {name}")
    if not card.is_file():
        raise FileNotFoundError(card)

    (destination / "data").mkdir(parents=True, exist_ok=True)
    shutil.copy2(card, destination / "README.md")
    for name in PUBLIC_SCHEMAS:
        shutil.copy2(processed / name, destination / "data" / name)
    actual = {
        p.relative_to(destination).as_posix()
        for p in destination.rglob("*") if p.is_file()
    }
    if actual != ALLOWED_STAGE_FILES:
        raise ValueError("Pemeriksaan file staging gagal.")
    return sorted(actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", type=Path, default=PROCESSED)
    parser.add_argument("--profile", type=Path, default=PROFILE)
    parser.add_argument("--card", type=Path, default=CARD)
    parser.add_argument("--destination", type=Path, default=STAGING)
    args = parser.parse_args()
    files = stage_public_dataset(args.processed, args.profile, args.card, args.destination)
    print("Folder publik disiapkan. Hanya unggah file berikut:")
    for name in files:
        print(f" - {args.destination / name}")


if __name__ == "__main__":
    main()
