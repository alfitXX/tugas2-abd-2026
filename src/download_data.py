"""Phase 2A: unduh/verifikasi CSV, olah dengan DuckDB, dan audit Parquet dengan Polars."""

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import duckdb
import polars as pl

try:
    from src.profile_data import EXPECTED_SHA256
except ModuleNotFoundError:
    from profile_data import EXPECTED_SHA256

DATA_URL = "https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv"
RAW_CSV = Path("data/raw/data.csv")
OUTPUT_DIR = Path("data/processed")
REPORT_PATH = Path("data/profile_processed.json")
PUBLIC_ARTICLES = "berita.parquet"
PUBLIC_KEYWORDS = "kata_kunci.parquet"
PRIVATE_TEXT = "berita_teks_lokal.parquet"

# Kosakata tematik yang ditentukan terlebih dahulu, bukan nama individu atau
# daftar kata bebas dari artikel. Hitung artikel yang memuat tiap kata sekali.
KEYWORDS = (
    "anggaran", "bank", "bisnis", "bursa", "daerah", "ekonomi", "energi",
    "harga", "hukum", "inflasi", "investasi", "kesehatan", "keuangan",
    "lingkungan", "modal", "olahraga", "pajak", "pasar", "pekerjaan",
    "pemerintah", "pendidikan", "perdagangan", "politik", "rupiah",
    "saham", "teknologi", "transportasi",
)

# Mapping hanya berdasarkan rubrik/kanal URL yang dapat dijelaskan. Nilai
# tidak_terpetakan tidak dipaksakan menjadi kategori lain.
CATEGORY_SQL = """
CASE
    WHEN (sumber = 'tempo' AND host = 'bisnis.tempo.co')
      OR (sumber = 'okezone' AND host = 'economy.okezone.com')
      OR (sumber = 'cnnindonesia' AND segmen = 'ekonomi')
      OR (sumber = 'cnbcindonesia' AND segmen = 'market')
      OR (sumber = 'suara' AND segmen = 'bisnis')
      OR (sumber = 'jawapos' AND segmen = 'ekonomi')
      OR (sumber = 'kumparan' AND segmen = 'kumparanbisnis')
        THEN 'ekonomi_bisnis'
    WHEN (sumber = 'tempo' AND host = 'nasional.tempo.co')
      OR (sumber = 'okezone' AND host IN ('nasional.okezone.com', 'news.okezone.com'))
      OR (sumber = 'cnnindonesia' AND segmen = 'nasional')
      OR (sumber = 'cnbcindonesia' AND segmen = 'news')
      OR (sumber = 'suara' AND segmen = 'news')
      OR (sumber = 'jawapos' AND segmen = 'nasional')
      OR (sumber = 'kumparan' AND segmen IN ('kumparannews', 'berita-terkini'))
        THEN 'nasional_umum'
    WHEN (sumber = 'okezone' AND host = 'megapolitan.okezone.com')
      OR (sumber = 'kumparan' AND segmen IN (
          'lampunggeh', 'hipontianak', 'beritaanaksurabaya', 'tugujogja',
          'urbanid', 'manadobacirita'
      )) THEN 'regional'
    WHEN sumber = 'kumparan' AND segmen IN ('kumparanbola', 'kumparansport') THEN 'olahraga'
    WHEN sumber = 'kumparan' AND segmen = 'kumparanhits' THEN 'hiburan'
    WHEN sumber = 'kumparan' AND segmen = 'kumparanoto' THEN 'otomotif'
    WHEN sumber = 'kumparan' AND segmen IN ('kumparanmom', 'kumparanwoman') THEN 'gaya_hidup'
    ELSE 'tidak_terpetakan'
END
"""


def sql_string(value):
    """Escaping literal internal untuk path COPY/SET yang tidak memakai parameter."""
    return "'" + str(value).replace("'", "''") + "'"


def file_sha256(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def ensure_csv(path, raw_zip=None, skip_download=False):
    """Jangan unduh lagi jika CSV lokal tersedia; ekstrak hanya anggota data.csv."""
    path = Path(path)
    if path.is_file():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    try:
        if raw_zip is not None:
            with zipfile.ZipFile(raw_zip) as archive:
                with archive.open("data.csv") as source, partial.open("wb") as target:
                    shutil.copyfileobj(source, target, length=8 * 1024 * 1024)
        elif skip_download:
            raise FileNotFoundError(f"CSV belum ada: {path}. Gunakan --raw-zip atau unduh dari sumber.")
        else:
            with urllib.request.urlopen(DATA_URL, timeout=120) as source:
                with partial.open("wb") as target:
                    shutil.copyfileobj(source, target, length=8 * 1024 * 1024)
        if file_sha256(partial) != EXPECTED_SHA256:
            raise ValueError("SHA-256 hasil unduh/ekstrak tidak sesuai snapshot Phase 1.")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)
    return path


def _copy_parquet(con, query, target):
    con.execute(
        f"COPY ({query}) TO {sql_string(target)} (FORMAT PARQUET, COMPRESSION ZSTD)"
    )


def build_parquet(raw_csv, output_dir=OUTPUT_DIR, report_path=REPORT_PATH, *, verify_hash=True):
    """Baca CSV secara kolumnar/streaming, materialisasi sementara di disk, audit hasil."""
    raw_csv, output_dir, report_path = map(Path, (raw_csv, output_dir, report_path))
    if not raw_csv.is_file():
        raise FileNotFoundError(raw_csv)
    digest = file_sha256(raw_csv)
    if verify_hash and digest != EXPECTED_SHA256:
        raise ValueError("SHA-256 CSV berbeda dari dataset yang sudah divalidasi; hentikan pipeline.")
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="abd_work_", dir=output_dir.parent) as working:
        work = Path(working)
        # Database di disk, bukan menyimpan seluruh CSV/embedding di RAM.
        con = duckdb.connect(str(work / "staging.duckdb"))
        try:
            con.execute("SET memory_limit = '512MB'")
            con.execute("SET threads = 2")
            con.execute("SET preserve_insertion_order = false")
            con.execute("SET TimeZone = 'UTC'")
            con.execute(f"SET temp_directory = {sql_string(work / 'spill')}")
            con.execute(
                """
                CREATE TABLE parsed AS
                SELECT
                    NULLIF(TRIM(id), '') AS id,
                    NULLIF(LOWER(TRIM(source)), '') AS sumber,
                    NULLIF(TRIM(title), '') AS judul,
                    NULLIF(TRIM(url), '') AS url,
                    NULLIF(TRIM(content), '') AS isi,
                    timezone('UTC', TRY_CAST("date" AS TIMESTAMPTZ)) AS tanggal
                FROM read_csv(
                    ?, header=true, all_varchar=true, delim=',',
                    quote='"', escape='"', ignore_errors=false,
                    parallel=false, max_line_size=2097152, buffer_size=16777216
                )
                """,
                [str(raw_csv)],
            )
            raw_rows = int(con.execute("SELECT count(*) FROM parsed").fetchone()[0])
            valid_condition = (
                "id IS NOT NULL AND sumber IS NOT NULL AND tanggal IS NOT NULL "
                "AND url IS NOT NULL AND regexp_matches(url, '^https?://')"
            )
            valid_rows = int(con.execute(
                f"SELECT count(*) FROM parsed WHERE {valid_condition}"
            ).fetchone()[0])
            con.execute(
                f"""
                CREATE TABLE clean AS
                WITH valid AS (
                    SELECT * FROM parsed WHERE {valid_condition}
                ), unique_id AS (
                    SELECT * FROM valid
                    QUALIFY row_number() OVER (
                        PARTITION BY id
                        ORDER BY tanggal DESC, url, sumber, judul NULLS LAST, isi NULLS LAST
                    ) = 1
                ), unique_url AS (
                    SELECT * FROM unique_id
                    QUALIFY row_number() OVER (
                        PARTITION BY url ORDER BY tanggal DESC, id
                    ) = 1
                ), parsed_url AS (
                    SELECT *, regexp_extract(lower(url), '^https?://([^/?#]+)', 1) AS host,
                        regexp_extract(lower(url), '^https?://[^/]+/([^/?#]+)', 1) AS segmen
                    FROM unique_url
                )
                SELECT id, sumber, tanggal, url, judul, isi,
                       {CATEGORY_SQL} AS kategori,
                       CASE WHEN isi IS NULL THEN NULL
                            ELSE CAST(len(regexp_extract_all(isi, '[\\p{{L}}\\p{{N}}]+')) AS INTEGER)
                       END AS panjang_kata,
                       isi IS NOT NULL AS memiliki_isi
                FROM parsed_url
                """
            )
            clean_rows = int(con.execute("SELECT count(*) FROM clean").fetchone()[0])
            if not clean_rows:
                raise ValueError("Tidak ada artikel valid; periksa skema/tanggal.")
            # Parquet publik tidak mengandung judul, teks lengkap, ringkasan, atau embedding.
            _copy_parquet(
                con,
                "SELECT id, sumber, tanggal, kategori, url, panjang_kata, memiliki_isi FROM clean",
                work / PUBLIC_ARTICLES,
            )
            _copy_parquet(
                con,
                "SELECT id, sumber, tanggal, kategori, judul, isi FROM clean",
                work / PRIVATE_TEXT,
            )
            pattern = r"\b(?:" + "|".join(re.escape(term) for term in KEYWORDS) + r")\b"
            # Ekstraksi dilakukan offline. list_distinct mencegah penghitungan
            # pengulangan satu kata berkali-kali dalam artikel yang sama.
            con.execute(
                """
                CREATE TABLE keywords AS
                SELECT id, kata_kunci
                FROM clean
                CROSS JOIN UNNEST(
                    list_distinct(regexp_extract_all(lower(coalesce(isi, '')), ?))
                ) AS k(kata_kunci)
                """,
                [pattern],
            )
            _copy_parquet(con, "SELECT id, kata_kunci FROM keywords", work / PUBLIC_KEYWORDS)
        finally:
            con.close()

        # Polars lazy scan hanya mengumpulkan hasil agregat; tidak memuat teks lokal.
        articles = pl.scan_parquet(work / PUBLIC_ARTICLES)
        stats = articles.select(
            pl.len().alias("rows"),
            pl.col("id").n_unique().alias("unique_ids"),
            pl.col("url").n_unique().alias("unique_urls"),
            pl.col("tanggal").min().alias("date_min_utc"),
            pl.col("tanggal").max().alias("date_max_utc"),
            pl.col("tanggal").dt.date().n_unique().alias("observed_days"),
            pl.col("panjang_kata").null_count().alias("missing_content_rows"),
        ).collect().row(0, named=True)
        categories = (
            articles.group_by("kategori").agg(pl.len().alias("count"))
            .sort("kategori").collect()
        )
        sources = (
            articles.group_by("sumber").agg(pl.len().alias("count"))
            .sort("sumber").collect()
        )
        keyword_count = pl.scan_parquet(work / PUBLIC_KEYWORDS).select(
            pl.len().alias("rows")
        ).collect().item()
        if stats["rows"] != stats["unique_ids"] or stats["rows"] != stats["unique_urls"]:
            raise ValueError("Duplikat ditemukan setelah cleaning.")
        sizes = {name: (work / name).stat().st_size for name in (
            PUBLIC_ARTICLES, PUBLIC_KEYWORDS, PRIVATE_TEXT
        )}
        report = {
            "source_sha256": digest,
            "matches_reference_sha256": digest == EXPECTED_SHA256,
            "raw_size_bytes": raw_csv.stat().st_size,
            "raw_rows": raw_rows,
            "invalid_metadata_rows_removed": raw_rows - valid_rows,
            "duplicate_id_or_url_rows_removed": valid_rows - clean_rows,
            "clean_rows": clean_rows,
            "unique_ids": stats["unique_ids"],
            "unique_urls": stats["unique_urls"],
            "date_min_utc": stats["date_min_utc"].isoformat() + "Z",
            "date_max_utc": stats["date_max_utc"].isoformat() + "Z",
            "observed_days_utc": stats["observed_days"],
            "missing_content_rows": stats["missing_content_rows"],
            "category_counts": dict(zip(categories["kategori"], categories["count"])),
            "source_counts": dict(zip(sources["sumber"], sources["count"])),
            "keyword_document_pairs": keyword_count,
            "keyword_vocabulary": list(KEYWORDS),
            "output_size_bytes": sizes,
            "public_files": [PUBLIC_ARTICLES, PUBLIC_KEYWORDS],
            "local_only_files": [PRIVATE_TEXT],
        }
        # Semua hasil divalidasi sebelum mengganti file final.
        for name in sizes:
            (work / name).replace(output_dir / name)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=RAW_CSV)
    parser.add_argument("--raw-zip", type=Path, help="ZIP dengan anggota data.csv")
    parser.add_argument("--lewati-unduh", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    args = parser.parse_args()
    raw = ensure_csv(args.input, args.raw_zip, args.lewati_unduh)
    result = build_parquet(raw, args.output_dir, args.report)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
