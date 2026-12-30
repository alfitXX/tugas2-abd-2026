"""Streamlit smoke test: local fixture, no real HF request or article text."""
from datetime import datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def local_news(tmp_path, monkeypatch):
    rows = [
        {"id": "1", "sumber": "tempo", "tanggal": datetime(2023, 4, 1, 7),
         "kategori": "ekonomi_bisnis", "url": "https://bisnis.tempo.co/read/1",
         "panjang_kata": 90, "memiliki_isi": True},
        {"id": "2", "sumber": "tempo", "tanggal": datetime(2023, 4, 2, 8),
         "kategori": "ekonomi_bisnis", "url": "https://bisnis.tempo.co/read/2",
         "panjang_kata": 110, "memiliki_isi": True},
        {"id": "3", "sumber": "cnnindonesia", "tanggal": datetime(2023, 4, 4, 9),
         "kategori": "nasional_umum", "url": "https://www.cnnindonesia.com/nasional/3",
         "panjang_kata": 60, "memiliki_isi": True},
        {"id": "4", "sumber": "suara", "tanggal": datetime(2023, 4, 4, 10),
         "kategori": "tidak_terpetakan", "url": "https://www.suara.com/news/4",
         "panjang_kata": None, "memiliki_isi": False},
    ]
    pq.write_table(pa.Table.from_pylist(rows), tmp_path / "berita.parquet")
    pq.write_table(pa.Table.from_pylist([
        {"id": "1", "kata_kunci": "ekonomi"},
        {"id": "1", "kata_kunci": "pajak"},
        {"id": "2", "kata_kunci": "ekonomi"},
        {"id": "3", "kata_kunci": "hukum"},
    ]), tmp_path / "kata_kunci.parquet")
    monkeypatch.setenv("NEWS_DATA_MODE", "local")
    monkeypatch.setenv("NEWS_DATA_DIR", str(tmp_path))


def test_dashboard_widgets_and_empty_results(local_news):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    assert not app.exception
    assert not app.error
    assert app.metric[0].value == "4"
    assert app.metric[1].value == "3"
    assert len(app.tabs) == 4
    assert len(app.get("plotly_chart")) >= 8
    assert len(app.sidebar.multiselect) == 2
    assert len(app.sidebar.date_input) == 1
    assert len(app.sidebar.selectbox) == 1

    app.sidebar.multiselect[0].set_value(["tempo"]).run()
    assert not app.exception
    assert not app.error
    assert app.metric[0].value == "2"
    assert app.metric[1].value == "1"

    app.sidebar.multiselect[1].set_value(["nasional_umum"]).run()
    assert not app.exception
    assert not app.error
    assert app.metric[0].value == "0"
    assert any("Tidak ada artikel" in warning.value for warning in app.warning)


def test_dashboard_keyword_filter(local_news):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    assert not app.exception
    assert not app.error
    app.sidebar.selectbox[0].set_value("hukum").run()
    assert not app.exception
    assert not app.error
    assert app.metric[0].value == "1"
    assert app.metric[1].value == "1"
