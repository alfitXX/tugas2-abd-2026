from typing import List, Optional
import duckdb
import polars as pl


def _execute_to_polars(con: duckdb.DuckDBPyConnection, sql: str) -> pl.DataFrame:
    """Helper konversi kueri SQL DuckDB ke Polars DataFrame yang kompatibel lintas versi DuckDB."""
    try:
        return con.sql(sql).pl()
    except (AttributeError, Exception):
        return pl.from_arrow(con.execute(sql).arrow())


def query_ringkasan_wilayah(con: duckdb.DuckDBPyConnection, table_name: str = "transaksi") -> pl.DataFrame:
    """Melakukan agregasi metrik data berdasarkan wilayah menggunakan DuckDB in-process.

    Args:
        con: Koneksi database DuckDB aktif.
        table_name: Nama tabel atau path file Parquet.

    Returns:
        pl.DataFrame: DataFrame Polars berisi ringkasan agregasi per wilayah.
    """
    sql = f"""
        SELECT
            wilayah,
            COUNT(*) AS total_transaksi,
            ROUND(AVG(nilai_metrik), 2) AS rata_rata_metrik,
            ROUND(MIN(nilai_metrik), 2) AS nilai_minimum,
            ROUND(MAX(nilai_metrik), 2) AS nilai_maksimum,
            ROUND(SUM(nilai_metrik), 2) AS total_metrik
        FROM {table_name}
        GROUP BY wilayah
        ORDER BY total_transaksi DESC;
    """
    return _execute_to_polars(con, sql)


def query_agregasi_temporal(
    con: duckdb.DuckDBPyConnection,
    table_name: str = "transaksi",
    time_col: str = "tanggal",
    interval: str = "1 DAY"
) -> pl.DataFrame:
    """Melakukan windowing agregasi waktu menggunakan DuckDB.

    Args:
        con: Koneksi DuckDB aktif.
        table_name: Nama tabel atau file Parquet.
        time_col: Nama kolom bertipe tanggal/waktu.
        interval: Interval truncating waktu (misal '1 DAY', '1 MONTH').

    Returns:
        pl.DataFrame: Deret waktu hasil agregasi.
    """
    sql = f"""
        SELECT
            date_trunc('{interval.split()[-1].lower()}', {time_col}) AS periode_waktu,
            COUNT(*) AS volume,
            ROUND(AVG(nilai_metrik), 2) AS rata_nilai,
            ROUND(SUM(nilai_metrik), 2) AS total_nilai
        FROM {table_name}
        GROUP BY 1
        ORDER BY 1 ASC;
    """
    return _execute_to_polars(con, sql)


def query_distribusi_kategori(con: duckdb.DuckDBPyConnection, table_name: str = "transaksi") -> pl.DataFrame:
    """Menghitung sebaran frekuensi dan kontribusi persentase per kategori data."""
    sql = f"""
        WITH hitung_total AS (
            SELECT COUNT(*) AS grand_total FROM {table_name}
        )
        SELECT
            t.kategori,
            COUNT(*) AS jumlah_item,
            ROUND(COUNT(*) * 100.0 / h.grand_total, 2) AS persentase_kontribusi,
            ROUND(AVG(t.nilai_metrik), 2) AS rata_rata
        FROM {table_name} t, hitung_total h
        GROUP BY t.kategori, h.grand_total
        ORDER BY jumlah_item DESC;
    """
    return _execute_to_polars(con, sql)


def query_top_n(
    con: duckdb.DuckDBPyConnection,
    table_name: str = "transaksi",
    group_col: str = "wilayah",
    metric_col: str = "nilai_metrik",
    n: int = 10
) -> pl.DataFrame:
    """Mengambil Top-N grup berdasarkan jumlah agregat tertentu."""
    sql = f"""
        SELECT
            {group_col},
            COUNT(*) AS total_frekuensi,
            ROUND(SUM({metric_col}), 2) AS akumulasi_metrik
        FROM {table_name}
        GROUP BY {group_col}
        ORDER BY akumulasi_metrik DESC
        LIMIT {n};
    """
    return _execute_to_polars(con, sql)



def hitung_moving_average_polars(
    df: pl.DataFrame,
    col_name: str = "rata_nilai",
    window_size: int = 7
) -> pl.DataFrame:
    """Menghitung rata-rata bergerak (moving average) menggunakan Polars Expressions.

    Args:
        df: DataFrame input dengan kolom terurut.
        col_name: Nama kolom numerik target.
        window_size: Ukuran jendela geser (misal 7 hari).

    Returns:
        pl.DataFrame: DataFrame dengan kolom baru berisi nilai moving average.
    """
    return df.with_columns(
        pl.col(col_name)
        .rolling_mean(window_size=window_size)
        .round(2)
        .alias(f"ma_{window_size}d")
    )


def deteksi_anomali_iqr_polars(
    df: pl.DataFrame,
    col_name: str = "nilai_metrik",
    multiplier: float = 1.5
) -> pl.DataFrame:
    """Mendeteksi data pencilan (outlier) menggunakan metode Interquartile Range (IQR) di Polars.

    Args:
        df: DataFrame input.
        col_name: Nama kolom numerik.
        multiplier: Faktor pengali IQR (default 1.5).

    Returns:
        pl.DataFrame: DataFrame dengan kolom boolean 'is_outlier'.
    """
    q1 = df[col_name].quantile(0.25)
    q3 = df[col_name].quantile(0.75)
    iqr = q3 - q1
    lower_bound = q1 - (multiplier * iqr)
    upper_bound = q3 + (multiplier * iqr)

    return df.with_columns(
        ((pl.col(col_name) < lower_bound) | (pl.col(col_name) > upper_bound)).alias("is_outlier")
    )


# --- Query engine berita (Phase 2A) ---
# Fungsi template di atas dipertahankan sementara agar app.py bawaan dan test
# dosen tetap berjalan sampai antarmuka berita dibuat pada Phase 3.

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class NewsFilters:
    """Filter dashboard. Tuple kosong berarti semua portal/rubrik."""

    sources: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    start_date: date | str | None = None
    end_date: date | str | None = None
    keyword: str | None = None


def _as_date(value):
    if value is None:
        return None
    return value if isinstance(value, date) else date.fromisoformat(value)


def _news_filtered_sql(article_path, filters=None, keyword_path=None):
    """Bangun CTE dengan nilai masukan sebagai parameter, bukan SQL langsung."""
    f = filters or NewsFilters()
    clauses, params = [], [str(article_path)]
    start, end = _as_date(f.start_date), _as_date(f.end_date)
    if start and end and start > end:
        raise ValueError("Tanggal awal tidak boleh setelah tanggal akhir.")
    for values, column in ((f.sources, "sumber"), (f.categories, "kategori")):
        if values:
            clauses.append(f"a.{column} IN ({', '.join('?' for _ in values)})")
            params.extend(values)
    if start:
        clauses.append("CAST(a.tanggal AS DATE) >= ?")
        params.append(start)
    if end:
        clauses.append("CAST(a.tanggal AS DATE) <= ?")
        params.append(end)
    if f.keyword:
        if keyword_path is None:
            raise ValueError("keyword_path diperlukan ketika memakai filter kata kunci.")
        clauses.append(
            "EXISTS (SELECT 1 FROM read_parquet(?) AS k "
            "WHERE k.id = a.id AND k.kata_kunci = ?)"
        )
        params.extend([str(keyword_path), f.keyword])
    where = " AND ".join(clauses) if clauses else "TRUE"
    return (
        f"WITH filtered AS (SELECT a.* FROM read_parquet(?) AS a WHERE {where}) ",
        params,
    )


def _query_news(con, article_path, query, filters=None, keyword_path=None, extra=()):
    cte, params = _news_filtered_sql(article_path, filters, keyword_path)
    result = con.execute(cte + query, [*params, *extra])
    if hasattr(result, "to_arrow_table"):
        table = result.to_arrow_table()
    else:
        table = result.fetch_arrow_table()
    return pl.from_arrow(table)


def query_news_options(con, article_path):
    """Daftar kategori, sumber, dan rentang tanggal untuk sidebar."""
    return _query_news(
        con, article_path,
        """SELECT list(DISTINCT sumber ORDER BY sumber) AS sumber,
                  list(DISTINCT kategori ORDER BY kategori) AS kategori,
                  min(CAST(tanggal AS DATE)) AS tanggal_awal,
                  max(CAST(tanggal AS DATE)) AS tanggal_akhir
           FROM filtered""",
    )


def query_news_summary(con, article_path, filters=None, keyword_path=None):
    """KPI dan jumlah isi valid; AVG SQL mengabaikan panjang kata NULL."""
    return _query_news(
        con, article_path,
        """SELECT count(*) AS total_artikel,
                  count(DISTINCT sumber) AS total_portal,
                  count(DISTINCT CAST(tanggal AS DATE)) AS hari_teramati,
                  count(panjang_kata) AS artikel_dengan_isi,
                  round(avg(panjang_kata), 2) AS rata_panjang_kata
           FROM filtered""",
        filters, keyword_path,
    )


def query_news_daily(con, article_path, filters=None, keyword_path=None):
    """Hanya tanggal teramati; hari yang hilang tidak diisi nol."""
    return _query_news(
        con, article_path,
        """SELECT CAST(tanggal AS DATE) AS hari, sumber, count(*) AS jumlah
           FROM filtered GROUP BY 1, 2 ORDER BY 1, 2""",
        filters, keyword_path,
    )


def query_news_sources(con, article_path, filters=None, keyword_path=None):
    return _query_news(
        con, article_path,
        """SELECT sumber, count(*) AS jumlah FROM filtered
           GROUP BY sumber ORDER BY jumlah DESC, sumber""",
        filters, keyword_path,
    )


def query_news_categories(con, article_path, filters=None, keyword_path=None):
    return _query_news(
        con, article_path,
        """SELECT kategori, count(*) AS jumlah FROM filtered
           GROUP BY kategori ORDER BY jumlah DESC, kategori""",
        filters, keyword_path,
    )


def query_news_source_categories(con, article_path, filters=None, keyword_path=None):
    return _query_news(
        con, article_path,
        """SELECT sumber, kategori, count(*) AS jumlah FROM filtered
           GROUP BY sumber, kategori ORDER BY sumber, kategori""",
        filters, keyword_path,
    )


def query_news_lengths(con, article_path, filters=None, keyword_path=None):
    """Statistik box plot per portal, kecuali artikel dengan isi kosong."""
    return _query_news(
        con, article_path,
        """SELECT sumber, count(*) AS jumlah, min(panjang_kata) AS minimum,
                  quantile_cont(panjang_kata, 0.25) AS q1,
                  median(panjang_kata) AS median,
                  quantile_cont(panjang_kata, 0.75) AS q3,
                  max(panjang_kata) AS maksimum
           FROM filtered WHERE panjang_kata IS NOT NULL
           GROUP BY sumber ORDER BY sumber""",
        filters, keyword_path,
    )


def query_news_heatmap(con, article_path, filters=None, keyword_path=None):
    """ISO day 1=Senin…7=Minggu, jam UTC 0…23."""
    return _query_news(
        con, article_path,
        """SELECT extract(isodow FROM tanggal)::INTEGER AS hari_iso,
                  extract(hour FROM tanggal)::INTEGER AS jam_utc,
                  count(*) AS jumlah
           FROM filtered GROUP BY 1, 2 ORDER BY 1, 2""",
        filters, keyword_path,
    )


def query_news_keywords(con, article_path, keyword_path, filters=None, limit=20):
    """Frekuensi dokumen kata kunci (bukan frekuensi total token)."""
    limit = int(limit)
    if not 1 <= limit <= 100:
        raise ValueError("Limit kata kunci harus 1–100.")
    return _query_news(
        con, article_path,
        """SELECT k.kata_kunci, count(*) AS jumlah_artikel
           FROM filtered AS f INNER JOIN read_parquet(?) AS k ON f.id = k.id
           GROUP BY k.kata_kunci ORDER BY jumlah_artikel DESC, kata_kunci LIMIT ?""",
        filters, keyword_path, (str(keyword_path), limit),
    )


def query_news_keyword_trend(con, article_path, keyword_path, keyword, filters=None):
    return _query_news(
        con, article_path,
        """SELECT CAST(f.tanggal AS DATE) AS hari, count(*) AS jumlah_artikel
           FROM filtered AS f JOIN read_parquet(?) AS k ON f.id = k.id
           WHERE k.kata_kunci = ? GROUP BY 1 ORDER BY 1""",
        filters, keyword_path, (str(keyword_path), keyword),
    )


def query_news_explore(con, article_path, filters=None, keyword_path=None, limit=100):
    """Batasi hasil metadata dan tautan sumber; tidak mengambil teks lokal."""
    limit = int(limit)
    if not 1 <= limit <= 1000:
        raise ValueError("Limit eksplorasi harus 1–1000.")
    return _query_news(
        con, article_path,
        """SELECT id, sumber, tanggal, kategori, url, panjang_kata, memiliki_isi
           FROM filtered ORDER BY tanggal DESC, id LIMIT ?""",
        filters, keyword_path, (limit,),
    )
