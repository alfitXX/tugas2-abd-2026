"""Test pipeline dan kueri berita memakai CSV kecil, tidak perlu dataset asli."""

import csv
from datetime import date

import duckdb
import pytest

from src import queries as q
from src.download_data import PUBLIC_ARTICLES, PUBLIC_KEYWORDS, PRIVATE_TEXT, build_parquet
from src.profile_data import COLUMNS


def _article(uid, source, url, body, published="2023-03-04 06:18:13+00"):
    return {
        **dict.fromkeys(COLUMNS, ""),
        "id": uid, "source": source, "title": "Berita contoh",
        "image": "", "url": url, "content": body, "date": published,
        "embedding": "[0.1,0.2]", "summary": "",
    }


@pytest.fixture(scope="module")
def artifacts(tmp_path_factory):
    root = tmp_path_factory.mktemp("news_pipeline")
    csv_path = root / "data.csv"
    rows = [
        _article("1", "tempo", "https://bisnis.tempo.co/read/1", 'Ekonomi ekonomi\nPajak "naik".'),
        _article("2", "cnnindonesia", "https://www.cnnindonesia.com/nasional/2", "Pemerintah dan hukum."),
        _article("3", "kumparan", "https://kumparan.com/kanal-baru/3", ""),
        _article("1", "tempo", "https://bisnis.tempo.co/read/1", "Ekonomi ekonomi"),
        _article("5", "suara", "https://www.suara.com/news/5", "Hukum", "tanggal rusak"),
        _article("6", "okezone", "https://economy.okezone.com/read/6", "Pasar saham", "2023-03-06 01:00:00+00"),
        _article("7", "okezone", "https://economy.okezone.com/read/6", "Pasar", "2023-03-05 01:00:00+00"),
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    out = root / "processed"
    report = build_parquet(csv_path, out, root / "report.json", verify_hash=False)
    return out, report


def test_quality_and_deduplication(artifacts):
    _, report = artifacts
    assert report["raw_rows"] == 7
    assert report["invalid_metadata_rows_removed"] == 1
    assert report["duplicate_id_or_url_rows_removed"] == 2
    assert report["clean_rows"] == 4
    assert report["unique_ids"] == report["unique_urls"] == 4
    assert report["missing_content_rows"] == 1


def test_category_and_private_columns(artifacts):
    out, report = artifacts
    assert report["category_counts"] == {
        "ekonomi_bisnis": 2, "nasional_umum": 1, "tidak_terpetakan": 1,
    }
    with duckdb.connect() as con:
        public = con.execute("SELECT * FROM read_parquet(?)", [str(out / PUBLIC_ARTICLES)])
        assert set(c[0] for c in public.description) == {
            "id", "sumber", "tanggal", "kategori", "url", "panjang_kata", "memiliki_isi",
        }
        private = con.execute("SELECT * FROM read_parquet(?)", [str(out / PRIVATE_TEXT)])
        assert {"judul", "isi"} <= set(c[0] for c in private.description)


def test_keyword_document_frequency(artifacts):
    out, _ = artifacts
    with duckdb.connect() as con:
        dups = con.execute(
            """SELECT count(*) FROM (
                   SELECT id, kata_kunci FROM read_parquet(?)
                   GROUP BY id, kata_kunci HAVING count(*) > 1
               )""", [str(out / PUBLIC_KEYWORDS)]
        ).fetchone()[0]
        assert dups == 0
        result = q.query_news_keywords(con, out / PUBLIC_ARTICLES, out / PUBLIC_KEYWORDS)
        assert "ekonomi" in result["kata_kunci"].to_list()


def test_queries_and_empty_filter(artifacts):
    out, _ = artifacts
    articles, keywords = out / PUBLIC_ARTICLES, out / PUBLIC_KEYWORDS
    with duckdb.connect() as con:
        result = q.query_news_summary(con, articles)
        assert result["total_artikel"][0] == 4
        assert result["total_portal"][0] == 4
        assert result["hari_teramati"][0] == 2
        result = q.query_news_summary(con, articles, q.NewsFilters(keyword="ekonomi"), keywords)
        assert result["total_artikel"][0] == 1
        result = q.query_news_summary(
            con, articles, q.NewsFilters(sources=("portal_tidak_ada",))
        )
        assert result["total_artikel"][0] == 0
        assert result["rata_panjang_kata"][0] is None


def test_parameterized_filters_and_query_shapes(artifacts):
    out, _ = artifacts
    articles, keywords = out / PUBLIC_ARTICLES, out / PUBLIC_KEYWORDS
    with duckdb.connect() as con:
        f = q.NewsFilters(
            sources=("tempo",),
            categories=("ekonomi_bisnis",),
            start_date=date(2023, 3, 4),
            end_date=date(2023, 3, 4),
        )
        assert q.query_news_daily(con, articles, f)["jumlah"].sum() == 1
        assert q.query_news_explore(con, articles, f, limit=1).height == 1
        assert q.query_news_sources(con, articles)["jumlah"].sum() == 4
        assert q.query_news_categories(con, articles)["jumlah"].sum() == 4
        assert q.query_news_source_categories(con, articles)["jumlah"].sum() == 4
        assert q.query_news_lengths(con, articles).height == 3
        assert q.query_news_heatmap(con, articles)["jumlah"].sum() == 4
        assert q.query_news_options(con, articles).height == 1
        assert q.query_news_keyword_trend(con, articles, keywords, "ekonomi")["jumlah_artikel"].sum() == 1
        malicious = q.NewsFilters(sources=("tempo'; DROP TABLE clean; --",))
        assert q.query_news_summary(con, articles, malicious)["total_artikel"][0] == 0
        with pytest.raises(ValueError):
            q.query_news_summary(con, articles, q.NewsFilters(start_date="2023-03-06", end_date="2023-03-04"))
