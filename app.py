"""Dashboard Analitik Berita Online Indonesia — Phase 3A."""

from datetime import date
import json
import os
from pathlib import Path

import duckdb
import plotly.graph_objects as go
import streamlit as st

from src import queries as q
from src.dashboard_logic import (
    CATEGORIES, DAYS, PORTALS, broken_line, by_day, category,
    heatmap_values, insights, number, percent, portal,
)

ROOT = Path(__file__).resolve().parent
HF_REPO = "fitokhan/indonesian-news-analytics-124"
HF_URL = f"https://huggingface.co/datasets/{HF_REPO}"
RAW_URL = "https://huggingface.co/datasets/iqballx/indonesian_news_datasets"
HF_DATA = f"hf://datasets/{HF_REPO}/data"
TEAL = "#087F8C"
NAVY = "#152D40"
BLUE = "#356FB6"
MUTED = "#60798A"
PALETTE = ["#087F8C", "#356FB6", "#DA9438", "#7655A5", "#6D9C65",
           "#D96C68", "#7295A5", "#C2C9D0"]
SOURCE_COLORS = dict(zip(PORTALS, PALETTE))
CATEGORY_COLORS = dict(zip(CATEGORIES, PALETTE))
CATEGORY_COLORS["tidak_terpetakan"] = "#A0ABB2"
ALL_KEYWORDS = "__all_keywords__"


def dataset_paths():
    """Production always defaults to public HF; local mode is explicit."""
    if os.getenv("NEWS_DATA_MODE", "hf").lower() == "local":
        folder = Path(os.getenv("NEWS_DATA_DIR", str(ROOT / "data" / "processed")))
        return str(folder / "berita.parquet"), str(folder / "kata_kunci.parquet"), "Parquet lokal"
    return f"{HF_DATA}/berita.parquet", f"{HF_DATA}/kata_kunci.parquet", "Hugging Face Datasets"


@st.cache_data(ttl=3600, max_entries=8, show_spinner=False)
def load_options(articles, keywords):
    with duckdb.connect() as con:
        options = q.query_news_options(con, articles).row(0, named=True)
        vocabulary = q.query_news_keywords(con, articles, keywords, limit=100)
    return options, vocabulary["kata_kunci"].to_list()


@st.cache_data(ttl=3600, max_entries=48, show_spinner=False)
def load_dashboard(articles, keywords, filters):
    """One connection for a group of queries; cached results, not live connections."""
    with duckdb.connect() as con:
        summary = q.query_news_summary(con, articles, filters, keywords).row(0, named=True)
        if not summary["total_artikel"]:
            return {"summary": summary}
        return {
            "summary": summary,
            "daily": q.query_news_daily(con, articles, filters, keywords),
            "sources": q.query_news_sources(con, articles, filters, keywords),
            "categories": q.query_news_categories(con, articles, filters, keywords),
            "source_categories": q.query_news_source_categories(con, articles, filters, keywords),
            "lengths": q.query_news_lengths(con, articles, filters, keywords),
            "heatmap": q.query_news_heatmap(con, articles, filters, keywords),
            "keywords": q.query_news_keywords(con, articles, keywords, filters, limit=27),
        }


@st.cache_data(ttl=3600, max_entries=48, show_spinner=False)
def load_explore(articles, keywords, filters, limit):
    with duckdb.connect() as con:
        return q.query_news_explore(con, articles, filters, keywords, limit=limit)


@st.cache_data(ttl=3600, max_entries=48, show_spinner=False)
def load_keyword_trend(articles, keywords, filters, keyword):
    with duckdb.connect() as con:
        return q.query_news_keyword_trend(con, articles, keywords, keyword, filters)


@st.cache_data(ttl=3600, max_entries=4, show_spinner=False)
def load_model_report(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def style(fig, title, xaxis=None, yaxis=None, height=340):
    fig.update_layout(
        template="plotly_white", title={"text": title, "x": 0, "xanchor": "left",
                                         "font": {"size": 17, "color": NAVY}},
        height=height, margin={"l": 18, "r": 18, "t": 52, "b": 24},
        font={"family": "Arial, sans-serif", "size": 12, "color": NAVY},
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF",
        legend={"orientation": "h", "yanchor": "top", "y": -0.20, "x": 0},
        hoverlabel={"bgcolor": NAVY, "font_color": "white"},
        separators=",.",
    )
    fig.update_xaxes(title_text=xaxis, gridcolor="#E7EDF1", automargin=True)
    fig.update_yaxes(title_text=yaxis, gridcolor="#E7EDF1", automargin=True)
    return fig


def show_chart(fig, key):
    st.plotly_chart(fig, width="stretch", theme=None, key=key,
                    config={"displaylogo": False, "responsive": True})


def observed_line(points, title, yaxis, color=TEAL):
    """Categorical spacing is explicit: no claim of uniform calendar intervals."""
    x, y = broken_line(points)
    labels = [str(day) for day, _ in points]
    step = max(1, (len(labels) + 9) // 10)
    fig = go.Figure(go.Scatter(
        x=x, y=y, mode="lines+markers", connectgaps=False,
        line={"color": color, "width": 2.5}, marker={"size": 7, "color": color},
        hovertemplate="%{x}<br>%{y:,} artikel<extra></extra>",
    ))
    style(fig, title, "Tanggal teramati (UTC)", yaxis, height=365)
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=labels,
                     tickmode="array", tickvals=labels[::step], tickangle=-35,
                     showgrid=False)
    fig.update_yaxes(rangemode="tozero")
    return fig


def horizontal_bar(rows, label_key, value_key, formatter, title, xaxis, colors=None):
    rows = sorted(rows, key=lambda row: (row[value_key], row[label_key]))
    values = [row[value_key] for row in rows]
    labels = [formatter(row[label_key]) for row in rows]
    fig = go.Figure(go.Bar(
        x=values, y=labels, orientation="h",
        marker_color=[(colors or {}).get(row[label_key], TEAL) for row in rows],
        text=[number(v) for v in values], textposition="auto",
        hovertemplate="%{y}<br>%{x:,} artikel<extra></extra>",
    ))
    style(fig, title, xaxis, None, max(335, 31 * len(rows) + 115))
    fig.update_xaxes(rangemode="tozero")
    fig.update_yaxes(showgrid=False)
    return fig


def cards(summary):
    cols = st.columns(4)
    valid = summary["artikel_dengan_isi"]
    cols[0].metric("Artikel terfilter", number(summary["total_artikel"]), border=True)
    cols[1].metric("Portal aktif", number(summary["total_portal"]), border=True)
    cols[2].metric("Hari teramati", number(summary["hari_teramati"]), border=True)
    cols[3].metric("Rata-rata panjang",
                   f"{number(summary['rata_panjang_kata'], 1)} kata" if valid else "—",
                   help="Rata-rata hanya artikel dengan isi tersedia.", border=True)


def temporal_tab(data, daily, narrative):
    with st.container(border=True):
        show_chart(observed_line(daily, "Volume artikel per tanggal teramati",
                                 "Jumlah artikel"), "daily_volume")
        st.caption("Sumbu menampilkan tanggal yang teramati dengan jarak visual sama. "
                   "Garis diputus pada celah kalender; tanggal tanpa observasi bukan nol publikasi.")
    left, right = st.columns([1.25, 1])
    with left:
        with st.container(border=True):
            matrix = heatmap_values(data["heatmap"].to_dicts())
            fig = go.Figure(go.Heatmap(
                z=matrix, x=[f"{hour:02d}:00" for hour in range(24)], y=DAYS,
                colorscale=[[0, "#F1F5F7"], [0.4, "#8CD0D1"], [1, TEAL]],
                colorbar={"title": "Artikel"},
                hovertemplate="%{y}, %{x} UTC<br>%{z:,} artikel<extra></extra>",
            ))
            style(fig, "Pola publikasi menurut hari dan jam", "Jam (UTC)", "Hari", 345)
            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(tickmode="array", tickvals=[f"{h:02d}:00" for h in range(0, 24, 3)])
            show_chart(fig, "hour_heatmap")
            st.caption("Nol pada heatmap = tidak ada catatan di korpus terfilter untuk kombinasi hari/jam.")
    with right:
        with st.container(border=True):
            st.subheader("Insight berdasarkan filter")
            for item in narrative:
                st.markdown(item)


def portal_tab(data, total):
    source_rows = data["sources"].to_dicts()
    cat_rows = data["categories"].to_dicts()
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            show_chart(horizontal_bar(source_rows, "sumber", "jumlah", portal,
                                      "Kontribusi masing-masing portal", "Jumlah artikel",
                                      SOURCE_COLORS), "source_counts")
    with right:
        with st.container(border=True):
            fig = go.Figure(go.Pie(
                labels=[category(row["kategori"]) for row in cat_rows],
                values=[row["jumlah"] for row in cat_rows],
                hole=0.58, sort=False,
                marker={"colors": [CATEGORY_COLORS.get(row["kategori"], TEAL) for row in cat_rows],
                        "line": {"color": "#FFFFFF", "width": 2}},
                hovertemplate="%{label}<br>%{value:,} artikel (%{percent})<extra></extra>",
                textinfo="percent",
            ))
            style(fig, "Komposisi rubrik berita", height=365)
            fig.update_layout(annotations=[{
                "text": f"<b>{number(total)}</b><br>Artikel", "x": 0.5, "y": 0.5,
                "showarrow": False, "font": {"size": 14, "color": NAVY},
            }])
            show_chart(fig, "category_composition")
            st.caption("Rubrik diturunkan dari URL; label tidak terpetakan dipertahankan.")
    with st.container(border=True):
        values = {(r["sumber"], r["kategori"]): r["jumlah"]
                  for r in data["source_categories"].to_dicts()}
        sources = [r["sumber"] for r in source_rows]
        categories = [r["kategori"] for r in cat_rows]
        fig = go.Figure()
        for cat in categories:
            fig.add_bar(
                x=[portal(s) for s in sources], y=[values.get((s, cat), 0) for s in sources],
                name=category(cat), marker_color=CATEGORY_COLORS.get(cat, MUTED),
                hovertemplate="%{x}<br>%{y:,} artikel<extra>%{fullData.name}</extra>",
            )
        style(fig, "Distribusi rubrik pada setiap portal", "Portal berita", "Jumlah artikel", 405)
        fig.update_layout(barmode="stack")
        show_chart(fig, "source_categories")
    with st.container(border=True):
        lengths = data["lengths"].to_dicts()
        if not lengths:
            st.info("Tidak ada artikel dengan isi yang tersedia untuk box plot panjang.")
        else:
            fig = go.Figure()
            for row in lengths:
                fig.add_trace(go.Box(
                    name=portal(row["sumber"]), q1=[row["q1"]], median=[row["median"]],
                    q3=[row["q3"]], lowerfence=[row["minimum"]],
                    upperfence=[row["maksimum"]], boxpoints=False,
                    marker_color=SOURCE_COLORS.get(row["sumber"], TEAL), showlegend=False,
                ))
            style(fig, "Distribusi panjang isi artikel", "Portal berita", "Jumlah kata", 375)
            show_chart(fig, "article_lengths")
            st.caption("Kotak = kuartil 1–3, garis tengah = median, whisker = min–maks "
                       "(bukan aturan 1,5 IQR). Artikel tanpa isi dikeluarkan.")


def model_section():
    st.subheader("Evaluasi model klasifikasi rubrik")
    st.caption("Eksperimen offline TF-IDF + Logistic Regression pada dua kelas. "
               "Metrik tidak berubah ketika filter dashboard diubah.")
    try:
        report = load_model_report(str(ROOT / "data" / "model_metrics.json"))
        main = report["stratified_holdout"]
        model, baseline = main["model"], main["majority_baseline"]
        labels = report["labels"]
        accuracy, f1, base_f1 = model["accuracy"], model["macro_f1"], baseline["macro_f1"]
    except (OSError, ValueError, KeyError, TypeError):
        st.warning("Laporan model tidak tersedia atau tidak valid. "
                   "Jalankan src/train_model.py secara lokal dan verifikasi laporan JSON.")
        return
    cols = st.columns(4)
    cols[0].metric("Accuracy", percent(accuracy, 1, 2), border=True)
    cols[1].metric("Macro-F1", percent(f1, 1, 2), border=True)
    cols[2].metric("Macro-F1 baseline", percent(base_f1, 1, 2), border=True)
    cols[3].metric("Judul uji", number(main["test_rows"]), border=True)
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            matrix = model["confusion_matrix"]
            fig = go.Figure(go.Heatmap(
                z=matrix, x=[category(v) for v in labels], y=[category(v) for v in labels],
                colorscale=[[0, "#EFF7F7"], [1, TEAL]], showscale=False,
                text=[[number(cell) for cell in row] for row in matrix],
                texttemplate="%{text}", hovertemplate="Aktual %{y}<br>Prediksi %{x}<br>%{z:,}<extra></extra>",
            ))
            style(fig, "Confusion matrix — data uji", "Prediksi", "Aktual", 330)
            fig.update_yaxes(autorange="reversed")
            show_chart(fig, "model_confusion")
    with right:
        with st.container(border=True):
            fig = go.Figure()
            fig.add_bar(name="Logistic Regression", x=["Accuracy", "Macro-F1"],
                        y=[100 * accuracy, 100 * f1], marker_color=TEAL)
            fig.add_bar(name="Mayoritas", x=["Accuracy", "Macro-F1"],
                        y=[100 * baseline["accuracy"], 100 * base_f1], marker_color="#ACC0CD")
            style(fig, "Perbandingan dengan baseline", "Metrik", "Skor (%)", 330)
            fig.update_layout(barmode="group")
            fig.update_yaxes(range=[0, 100], ticksuffix="%")
            show_chart(fig, "model_comparison")
    delta = (f1 - base_f1) * 100
    st.markdown(f"**Insight model.** Macro-F1 model {percent(f1, 1, 2)} "
                f"dibanding baseline {percent(base_f1, 1, 2)} "
                f"(selisih {number(delta, 2)} poin persentase). "
                "Perbandingan menggunakan data uji yang sama dan menunjukkan kemampuan membedakan dua rubrik URL.")
    hold = report.get("portal_holdout", {})
    if hold.get("status") == "completed":
        st.markdown(
            f"**Uji portal terpisah.** Pada {portal(hold['held_out_source'])}, "
            f"accuracy {percent(hold['model']['accuracy'], 1, 2)} dan macro-F1 "
            f"{percent(hold['model']['macro_f1'], 1, 2)}. Hasil hanya menguji satu portal yang ditahan."
        )
    with st.expander("Rincian eksperimen dan keterbatasan"):
        st.write(f"Data latih: {number(main['train_rows'])}; data uji: "
                 f"{number(main['test_rows'])}; overlap judul kanonis: "
                 f"{number(main['canonical_title_overlap'])}.")
        rows = []
        for label in labels:
            metrics = model["classification_report"][label]
            rows.append({"Rubrik": category(label), "Precision": percent(metrics["precision"], 1),
                         "Recall": percent(metrics["recall"], 1), "F1": percent(metrics["f1-score"], 1),
                         "Support": int(metrics["support"])})
        st.dataframe(rows, hide_index=True, width="stretch")
        st.caption("Rubrik URL adalah label lemah, bukan anotasi manual. "
                   "Model dan vocabulary berasal dari judul lokal; tidak tersedia sebagai inferensi publik. "
                   "Tidak melakukan training ulang saat aplikasi berjalan.")


def keyword_tab(data, articles, keywords, filters):
    rows = data["keywords"].to_dicts()
    if not rows:
        st.info("Tidak ditemukan kata kunci tematik pada artikel terfilter.")
    else:
        left, right = st.columns([1, 1])
        with left:
            with st.container(border=True):
                show_chart(horizontal_bar(rows[:12], "kata_kunci", "jumlah_artikel", str.title,
                                          "12 kata kunci dengan dokumen terbanyak",
                                          "Jumlah artikel yang memuat kata"), "keyword_counts")
                st.caption("Frekuensi dokumen; kata yang diulang dalam satu artikel dihitung sekali.")
        with right:
            with st.container(border=True):
                selected = st.selectbox("Kata kunci untuk tren", [r["kata_kunci"] for r in rows],
                                        format_func=str.title, key="keyword_trend_choice")
                try:
                    trend = load_keyword_trend(articles, keywords, filters, selected)
                    points = [(r["hari"], r["jumlah_artikel"]) for r in trend.to_dicts()]
                    if not points:
                        st.info("Tidak ada tanggal teramati untuk kata kunci ini.")
                    else:
                        show_chart(observed_line(points, f"Tren kemunculan: {selected}",
                                                 "Jumlah artikel", BLUE), "keyword_trend")
                        st.caption("Hanya tanggal dengan catatan kata kunci; celah tidak diinterpolasi.")
                except Exception:
                    st.warning("Tren kata kunci tidak dapat dibaca. Coba ubah filter atau muat ulang.")
    st.divider()
    model_section()


def explore_tab(articles, keywords, filters, data):
    st.subheader("Metadata artikel")
    st.caption("Tampilkan hingga 1.000 catatan terbaru sesuai filter. "
               "Tidak memuat judul, ringkasan, isi lengkap, maupun embedding artikel.")
    limit = st.selectbox("Jumlah baris maksimal", [100, 250, 500, 1000], key="explore_limit")
    try:
        df = load_explore(articles, keywords, filters, limit)
    except Exception:
        st.warning("Metadata artikel gagal dibaca. Coba ubah filter atau muat ulang.")
        return
    st.caption(f"Ditampilkan {number(df.height)} dari {number(data['summary']['total_artikel'])} artikel terfilter.")
    rows = []
    for row in df.iter_rows(named=True):
        rows.append({
            "Tanggal (UTC)": row["tanggal"].strftime("%Y-%m-%d %H:%M"),
            "Portal": portal(row["sumber"]), "Rubrik": category(row["kategori"]),
            "Panjang kata": row["panjang_kata"],
            "Isi tersedia": bool(row["memiliki_isi"]), "Sumber asli": row["url"],
        })
    st.dataframe(rows, hide_index=True, width="stretch", height=420,
                 column_config={"Sumber asli": st.column_config.LinkColumn(
                     "Sumber asli", display_text="Buka artikel"),
                     "Panjang kata": st.column_config.NumberColumn("Panjang kata", format="%d")})
    st.download_button(
        "Unduh distribusi portal (CSV)",
        data=data["sources"].write_csv(),
        file_name="distribusi_portal_terfilter.csv", mime="text/csv",
        key="download_sources",
    )
    st.caption("Ekspor dibatasi pada distribusi agregat portal.")


def main():
    st.set_page_config(page_title="Dashboard Analitik Berita Online Indonesia",
                       page_icon="📰", layout="wide", initial_sidebar_state="expanded")
    st.markdown(
        """<style>
        .block-container {max-width: 1450px; padding-top: 2.0rem; padding-bottom: 2rem;}
        [data-testid="stMetric"] {min-height: 116px;}
        [data-testid="stMetricValue"] {font-weight: 700; color: #087F8C;}
        [data-testid="stSidebar"] {border-right: 1px solid #DCE6ED;}
        h1 {letter-spacing: -0.035em;}
        .stTabs [data-baseweb="tab-list"] {gap: .65rem;}
        </style>""",
        unsafe_allow_html=True,
    )
    articles, keywords, mode = dataset_paths()
    st.title("Dashboard Analitik Berita Online Indonesia")
    st.caption("Data Product • Analisis Big Data | Rizqullah Zuhayr Alfito Khan — 202310370311124")
    st.markdown("Jelajahi volume pemberitaan, rubrik, dan pola kata kunci pada tujuh portal Indonesia. "
                "Seluruh angka bersumber dari korpus berita historis, bukan pemantauan berita real-time.")

    with st.sidebar:
        st.header("Filter analisis")
        st.caption(f"Sumber aktif: {mode}")
    try:
        with st.spinner("Membaca skema dan pilihan filter…"):
            options, vocabulary = load_options(articles, keywords)
    except Exception as exc:
        st.error("Dataset tidak dapat diakses. Periksa koneksi internet atau lokasi Parquet lokal.")
        st.markdown(f"[Buka dataset publik]({HF_URL})")
        st.caption(f"Jenis kendala: {type(exc).__name__}. Tidak ada data contoh yang menggantikan dataset asli.")
        return

    start, end = options["tanggal_awal"], options["tanggal_akhir"]
    if not isinstance(start, date) or not isinstance(end, date):
        st.warning("Dataset tidak memiliki tanggal artikel yang valid.")
        return
    with st.sidebar:
        sources = st.multiselect("Portal berita", options["sumber"] or [],
                                 format_func=portal, key="portal_filter",
                                 help="Kosong berarti seluruh portal.")
        categories = st.multiselect("Rubrik berita", options["kategori"] or [],
                                    format_func=category, key="category_filter",
                                    help="Kosong berarti seluruh rubrik.")
        selected_dates = st.date_input("Rentang tanggal (UTC)", value=(start, end),
                                       min_value=start, max_value=end, key="date_filter")
        selected_keyword = st.selectbox("Kata kunci tematik",
                                        [ALL_KEYWORDS, *vocabulary],
                                        format_func=lambda x: "Semua kata kunci" if x == ALL_KEYWORDS else x.title(),
                                        key="keyword_filter")
        st.caption("Portal dan rubrik kosong berarti semua opsi. Kata kunci menyaring artikel "
                   "yang mengandung istilah terpilih dalam indeks offline.")
        st.divider()
        st.markdown(f"[Dataset olahan]({HF_URL}) · [Dataset asli]({RAW_URL})")
        st.caption("CC BY-NC 4.0 sesuai lisensi yang dicantumkan sumber. Hak cipta artikel tetap pada pemilik aslinya.")
    if not isinstance(selected_dates, (tuple, list)) or len(selected_dates) != 2:
        st.info("Pilih tanggal awal dan tanggal akhir untuk memperbarui dashboard.")
        return
    filters = q.NewsFilters(
        sources=tuple(sorted(sources)), categories=tuple(sorted(categories)),
        start_date=selected_dates[0], end_date=selected_dates[1],
        keyword=None if selected_keyword == ALL_KEYWORDS else selected_keyword,
    )
    try:
        with st.spinner("Menghitung agregasi DuckDB…"):
            data = load_dashboard(articles, keywords, filters)
    except Exception as exc:
        st.error("Kueri dashboard gagal. Periksa koneksi ke dataset dan coba ulang.")
        st.caption(f"Jenis kendala: {type(exc).__name__}")
        return
    summary = data["summary"]
    cards(summary)
    st.caption(f"Periode pilihan: {filters.start_date} sampai {filters.end_date} (UTC). "
               "Angka dan visualisasi eksplorasi mengikuti filter. Evaluasi model tetap.")
    if not summary["total_artikel"]:
        st.warning("Tidak ada artikel yang cocok dengan filter. Perluas tanggal atau ubah portal, rubrik, dan kata kunci.")
        return
    daily = by_day(data["daily"].to_dicts())
    narrative = insights(summary, data["sources"].to_dicts(), data["categories"].to_dicts(),
                         daily, data["keywords"].to_dicts())
    tabs = st.tabs(["Tren waktu", "Portal & rubrik", "Kata kunci & model", "Eksplorasi"])
    with tabs[0]:
        temporal_tab(data, daily, narrative)
    with tabs[1]:
        portal_tab(data, summary["total_artikel"])
    with tabs[2]:
        keyword_tab(data, articles, keywords, filters)
    with tabs[3]:
        explore_tab(articles, keywords, filters, data)
    st.divider()
    st.caption("Metode: DuckDB untuk agregasi berparameter, Polars untuk hasil tabular, "
               "Plotly untuk grafik dan Streamlit cache_data. Tanggal dalam UTC; "
               "atribusi dan keterbatasan ada di dataset card.")


if __name__ == "__main__":
    main()
