# Dashboard Analitik Berita Online Indonesia

**Tugas 2 — Data Product: Dashboard Analitik Interaktif**  
Mata Kuliah Analisis Big Data · Kelompok Analitik Berita Online Indonesia - 124

Dashboard ini dirancang untuk mengeksplorasi pola pemberitaan pada korpus tujuh portal Indonesia berdasarkan waktu, sumber, rubrik, panjang artikel, dan kata kunci. Pemrosesan dilakukan secara offline menggunakan DuckDB dan Polars; Streamlit akan menyajikan hasil analitik yang interaktif.

## Identitas dan peran

| Nama | NIM | Akun GitHub | Peran |
|------|-----|-------------|-------|
| Rizqullah Zuhayr Alfito Khan | 202310370311124 | [@alfitXX](https://github.com/alfitXX) | Data Backend, Aplikasi Frontend, Repo & Deploy Maintainer |

Pengerjaan individu sesuai ketentuan rubrik. Rincian tanggung jawab ada di [identitas.md](identitas.md).

## Data dan hasil audit awal

| Parameter | Nilai terverifikasi |
|-----------|--------------------|
| Sumber | [Indonesian News Datasets](https://huggingface.co/datasets/iqballx/indonesian_news_datasets) |
| File mentah | [data.csv](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/blob/main/data.csv) |
| Jumlah artikel | 32.735 |
| Ukuran CSV | 737,92 MB |
| Jumlah portal | 7 |
| Kolom mentah | 11 |
| Rentang publikasi (UTC) | 10 Agustus 2018 – 11 April 2023 |
| Hari teramati (UTC) | 41, tidak kontinu |
| Lisensi yang dicantumkan sumber | CC BY-NC 4.0 |

Syarat ukuran mentah >500 MB terpenuhi, tetapi 86,12% byte mentah berasal dari nilai embedding. Ukuran dua Parquet publik adalah 1.654.959 byte; jika syarat ukuran berlaku untuk olahan, perlu konfirmasi dosen. Rencana penambahan rubrik dari metadata URL dan pemrosesan tanpa mengubah data asli dijelaskan di [arsitektur](docs/architecture.md).

Bukti: [profil data mentah (JSON)](data/profile_raw.json) dan [panduan dataset](data/README.md).

## Milestone pengerjaan

| Fase | Deliverable | Status saat revisi ini |
|------|-------------|------------------------|
| Phase 1 — Pitch & Architecture | Identitas, proposal, arsitektur, audit data mentah | Selesai (PR #1 merged) |
| Phase 2 — Data Pipeline & Query Engine | DuckDB/Polars, Parquet, pemetaan kategori, analitik lanjutan, test, HF Datasets | Pipeline, model dan publikasi dataset terverifikasi lokal |
| Phase 3 — Streamlit UI & Deploy | Filter, KPI, minimal enam grafik, minimal lima insight, GitHub Actions, Streamlit Cloud | Dashboard lokal selesai; deployment menyusul |
| Final Release & Presentasi | Dashboard production, README final, video 3–4 menit, tag v1.0 | Belum selesai |

[Ketentuan dan rubrik resmi tugas (repository dosen)](https://github.com/UMM-GURU/tugas2-abd-2026/tree/main) tetap menjadi acuan milestone, minimal lima pull request yang digabungkan, CI, dan kontribusi nyata. Untuk pengerjaan individu, tidak membuat akun/review atau riwayat kontribusi palsu.

## Arsitektur dan rencana teknologi

CSV mentah lokal → DuckDB/Polars untuk validasi dan transformasi → Parquet olahan dan analitik NLP offline → Hugging Face Datasets → kueri DuckDB berparameter → caching Streamlit → grafik Plotly/insight → Streamlit Community Cloud.

Diagram, pertanyaan analitik, dan strategi evaluasi model ada di [docs/architecture.md](docs/architecture.md).

## Menjalankan Phase 1

Dari root repository, letakkan CSV di `data/raw/data.csv` (ikuti [panduan dataset](data/README.md)). Jalankan audit dengan Python 3.12/3.13:

```powershell
python src/profile_data.py --input data/raw/data.csv --output data/profile_raw.json
```

Alternatif jika dataset masih berupa ZIP berisi data.csv:

```powershell
python src/profile_data.py --input data/raw/data.zip --output data/profile_raw.json
```

Uji profil tanpa membutuhkan dataset besar:

```powershell
python -m unittest discover -s tests -p test_profile_data.py -v
```

Untuk menjalankan pemeriksaan keseluruhan template dan kode project (di virtual environment):

```powershell
python -m pip install -r requirements.txt
python -m pip install pytest ruff
python -m compileall src app.py
python -m ruff check src app.py --select=E9,F63,F7,F82
python -m pytest -q
```

`src/queries.py` sudah memuat query engine berita. `app.py` sudah mengimplementasikan dashboard berita interaktif. Ikuti [tutorial deploy resmi](docs/tutorial_deploy.md) saat sampai tahap deployment.

## Hasil evaluasi aktual Phase 2B

Model: TF-IDF + Logistic Regression, klasifikasi dua rubrik berita.

| Metrik | Hasil |
|---|---:|
| Data latih | 22.641 |
| Data uji | 5.661 |
| Accuracy | 86,89% |
| Macro-F1 | 85,36% |
| Macro-F1 baseline mayoritas | 40,69% |
| Accuracy holdout CNN Indonesia | 91,07% |
| Macro-F1 holdout CNN Indonesia | 88,51% |

Target model merupakan label lemah berdasarkan rubrik URL, bukan anotasi manual topik. Evaluasi lengkap dan versi library tercatat dalam laporan model JSON.

Pengujian lokal: 17 passed, 5 warnings. Pembacaan dataset Hugging Face melalui DuckDB berhasil: 32.735 artikel dan 67.152 pasangan artikel-kata kunci.

Dataset publik: [https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124](https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124)


## Menjalankan dashboard

Jalankan: python -m streamlit run app.py

Validasi lokal Phase 3A: 23 pengujian berhasil.

Dokumentasi: [Phase 3A](docs/phase3_dashboard.md).

## Tautan produk data

- Repository: [alfitXX/tugas2-abd-2026](https://github.com/alfitXX/tugas2-abd-2026).
- Sumber dataset mentah: [Indonesian News Datasets](https://huggingface.co/datasets/iqballx/indonesian_news_datasets).
- Dataset Parquet olahan Hugging Face: [https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124](https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124).
- Dashboard Streamlit Community Cloud: belum di-deploy (Phase 3).
- Video presentasi 3–4 menit: belum direkam (Final Release).

## Temuan awal profil data

Temuan berikut adalah hasil audit data mentah, bukan pengganti lima insight dashboard akhir.

1. File asli memiliki 32.735 artikel, dengan Kumparan sebagai kontributor terbesar (8.579).
2. JawaPos memiliki kontribusi terkecil (1.015 artikel) di antara tujuh portal dalam korpus.
3. Seluruh ID dan URL pada file mentah unik; pemeriksaan kemiripan isi dilakukan pada Phase 2.
4. Ada 441 artikel tanpa isi, sehingga perlu aturan eksplisit sebelum pemodelan berbasis teks.
5. Walaupun rentang tanggal 2018–2023, artikel hanya tercatat pada 41 hari UTC. Sebanyak 32.734 artikel berada pada Maret–April 2023 dan satu artikel pada Agustus 2018. Deret waktu tidak kontinu, sehingga analisis tidak mengasumsikan hari yang tidak tersedia sebagai nol.

## Etika data dan UU PDP

Teks berita dapat memuat data pribadi maupun informasi sensitif, meskipun berasal dari halaman berita publik. Pengerjaan menggunakan sumber untuk tujuan akademik/nonkomersial dengan atribusi. Publikasi olahan akan meminimalkan data individual, tidak mempublikasikan ulang teks lengkap artikel, dan mengutamakan agregasi/fitur turunan. Penggunaan metadata, label kategori lemah, keterbatasan cakupan, dan hak cipta pemegang hak asli akan dijelaskan dalam dataset card dan dashboard. Tidak menyimpan token atau file mentah di GitHub. Pemeriksaan lebih lanjut dilakukan sebelum rilis publik.

## Pernyataan penggunaan AI

- **Menggunakan AI:** Ya, ChatGPT.
- **Komponen yang dibantu:** penelaahan persyaratan, audit dan perencanaan pengolahan dataset, penyusunan dokumen arsitektur/pitch, pembuatan skrip profil/test dan panduan Git.
- **Tanggung jawab:** mahasiswa memeriksa dan menguji hasil, memahami kode yang diserahkan, dan mencatat kontribusi AI tambahan pada setiap tahap. Hasil model, grafik, deployment, atau review tidak dinyatakan selesai sebelum benar-benar diverifikasi.
