# Dashboard Analitik Berita Online Indonesia

**Tugas 2 — Data Product | Analisis Big Data**  
Kelompok Analitik Berita Online Indonesia – 124

Dashboard interaktif untuk memahami volume artikel, distribusi rubrik, perbedaan antarportal, panjang isi, pola waktu dan kata kunci tematik dari korpus tujuh portal berita Indonesia. Analisis diarahkan untuk mahasiswa, peneliti media, dan analis yang membutuhkan eksplorasi data historis; bukan pemantauan berita terkini.

## Tautan Produk Data

- **Live Dashboard:** [indonesian-news-analytics-124.streamlit.app](https://indonesian-news-analytics-124.streamlit.app/)
- **Dataset olahan:** [fitokhan/indonesian-news-analytics-124](https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124)
- **Dataset mentah:** [iqballx/indonesian_news_datasets — data.csv](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/blob/main/data.csv)
- **Repository GitHub:** [alfitXX/tugas2-abd-2026](https://github.com/alfitXX/tugas2-abd-2026)
- **Video presentasi (3–4 menit):** belum diunggah; tautan aktual akan ditambahkan setelah perekaman dan pengujian akses.
- **Rilis v1.0:** akan dipublikasikan setelah tautan video dan dokumentasi final masuk ke main melalui PR.

## Anggota dan peran

| Nama | NIM | GitHub | Peran |
|---|---|---|---|
| Rizqullah Zuhayr Alfito Khan | 202310370311124 | [@alfitXX](https://github.com/alfitXX) | Data Backend, Aplikasi Frontend, Repo & Deploy Maintainer |

Pengerjaan individu (ketiga peran dipegang oleh satu mahasiswa). Rincian kontribusi: [identitas.md](identitas.md).

## Data, kualitas, dan skala

| Parameter | Hasil |
|---|---:|
| Artikel CSV asli | 32.735 |
| Ukuran CSV asli | 737.915.204 byte (737,92 MB) |
| Jumlah kolom mentah | 11 |
| Artikel valid hasil pembersihan | 32.735 |
| Baris terhapus karena metadata invalid / duplikat ID atau URL | 0 / 0 |
| Portal berita | 7 |
| Tanggal publikasi teramati (UTC) | 41 hari |
| Rentang tanggal UTC | 10 Agustus 2018 – 11 April 2023 |
| Artikel tanpa isi | 441 |
| Pasangan artikel–kata kunci unik | 67.152 |
| Ukuran metadata & indeks kata kunci publik | 1.654.959 byte (1,65 MB) |
| Ukuran Parquet teks lokal | 24.639.508 byte (24,64 MB) |

File mentah memenuhi kriteria ukuran >500 MB, tetapi 86,12% byte mentah berasal dari nilai embedding. Embedding tidak dibutuhkan oleh analisis dan dibuang pada transformasi. Ukuran Parquet olahan jauh lebih kecil daripada CSV mentah, tanpa memperbanyak baris secara artifisial. Kriteria ini dipahami sebagai ukuran sumber; bila dosen mensyaratkan ukuran minimum pada hasil olahan, perlu konfirmasi.

Tabel dan angka dapat diperiksa pada [profil mentah](data/profile_raw.json), [profil olahan](data/profile_processed.json), [panduan dataset](data/README.md), dan [dataset card](docs/hf_dataset_card.md).

## Arsitektur dan pipeline

```mermaid
flowchart LR
    A["CSV mentah 737,92 MB"] --> B["DuckDB: audit dan transformasi"]
    B --> C["Parquet teks lokal"]
    C --> D["TF-IDF + Logistic Regression offline"]
    D --> E["Evaluasi JSON"]
    B --> F["Metadata & indeks kata kunci Parquet"]
    F --> G["Hugging Face Datasets"]
    G -->|"hf:// + SQL parameter"| H["DuckDB + Polars"]
    H --> I["Cache Streamlit"]
    I --> J["Dashboard Plotly"]
    E --> J
```

1. Audit SHA-256 memastikan snapshot CSV sesuai sumber.
2. DuckDB membaca kolom yang diperlukan, membersihkan nilai kosong, memvalidasi metadata, memeriksa duplikasi, memetakan rubrik dari URL dan menghitung fitur teks offline. Batas memori engine 512 MB, dua thread dan penyimpanan staging di disk.
3. Data ditulis sebagai Parquet ZSTD; Polars lazy scan mengaudit hasil.
4. Hanya dua berkas Parquet publik diunggah ke Hugging Face; judul, isi, embedding dan model tetap lokal.
5. Streamlit membaca langsung Parquet publik menggunakan kueri DuckDB berparameter dalam `src/queries.py`, memproses agregat dengan Polars, dan memakai `st.cache_data` dengan TTL satu jam serta jumlah cache terbatas.

Dokumentasi: [Arsitektur](docs/architecture.md) · [Pipeline](docs/phase2_pipeline.md) · [Model](docs/phase2_model.md).

## Analitik lanjutan: klasifikasi rubrik berita

Analitik NLP offline mengklasifikasikan judul ke dua rubrik sumber (`ekonomi_bisnis` dan `nasional_umum`). Label diambil dari aturan URL; tidak mengklaim sebagai anotasi semantik manual.

- Normalisasi judul, buang judul yang konflik label serta duplikat identik.
- TF-IDF unigram dan bigram (maksimum 20.000 fitur) di-fit hanya pada data latih.
- Logistic Regression dengan class weight balanced dan pembanding DummyClassifier kelas mayoritas.
- Split stratified 80:20, random seed 42, tanpa overlap judul kanonis antara train dan test.
- Uji tambahan menahan seluruh data portal CNN Indonesia dari pelatihan eksperimen tersebut.

| Metrik | Hasil aktual |
|---|---:|
| Artikel dua rubrik sebelum pembersihan judul | 28.494 |
| Judul layak untuk eksperimen | 28.302 |
| Data latih | 22.641 |
| Data uji | 5.661 |
| Accuracy | 86,89% |
| Macro-F1 | 85,36% |
| Macro-F1 baseline mayoritas | 40,69% |
| Accuracy holdout CNN Indonesia | 91,07% |
| Macro-F1 holdout CNN Indonesia | 88,51% |

Confusion matrix pada data uji utama (baris aktual, kolom prediksi):

| Aktual / prediksi | Ekonomi & bisnis | Nasional & umum |
|---|---:|---:|
| Ekonomi & bisnis | 1.543 | 235 |
| Nasional & umum | 507 | 3.376 |

[Laporan evaluasi lengkap dan versi library](data/model_metrics.json). Hasil model di dashboard bersifat offline dan tetap ketika widget filter berubah; model dan vocabulary tidak diunggah.

## Fitur dashboard

- **Filter:** portal, rubrik, tanggal UTC dan kata kunci tematik.
- **KPI:** artikel terfilter, portal aktif, jumlah hari teramati, rata-rata panjang artikel.
- **Tren waktu:** line chart volume hari teramati, heatmap hari/jam UTC, narasi dinamis.
- **Portal & rubrik:** bar portal, donut komposisi rubrik, stacked bar rubrik per portal, box plot panjang artikel (whisker min–maks).
- **Kata kunci & model:** frekuensi dokumen, tren kata kunci, confusion matrix dan perbandingan model/baseline.
- **Eksplorasi:** tabel metadata sampai 1.000 baris, tautan sumber berita asli, unduhan agregat portal dalam CSV.
- Hasil kosong ditangani dengan KPI dan pesan informatif; tidak mengganti dataset gagal dengan data sintetis.

[Dokumentasi Phase 3A](docs/phase3_dashboard.md).

## Insight Utama

Temuan berikut merujuk pada kondisi **tanpa filter** di dashboard. Narasi di aplikasi dihitung ulang saat filter berubah.

1. **Kontribusi portal tidak merata.** Kumparan menyumbang 8.579 dari 32.735 artikel (26,21%) sebagai kontributor terbesar; JawaPos terkecil, 1.015 artikel (3,10%). Bar portal menunjukkan komposisi korpus, bukan popularitas media.
2. **Rubrik nasional/umum paling dominan.** Sebanyak 19.540 artikel (59,69%) masuk nasional/umum dan 8.954 (27,35%) ekonomi/bisnis. Komposisi membantu melihat fokus korpus berdasarkan kanal URL, bukan kesimpulan tentang keberpihakan redaksi.
3. **Cakupan pemetaan rubrik tidak sempurna.** Sebanyak 1.446 artikel (4,42%) berlabel tidak terpetakan. Label tersebut dipertahankan supaya kategori yang tidak dikenal tidak disamarkan sebagai rubrik lain.
4. **Rentang waktu panjang, tetapi observasi berkelompok.** Sebanyak 21.223 artikel pada Maret 2023 dan 11.511 pada April 2023, sementara hanya satu artikel pada Agustus 2018. Korpus memuat 41 hari kalender teramati, sehingga celah tidak diisi nol dan tidak cocok untuk menyimpulkan tren tahunan kontinu.
5. **Kualitas isi mempengaruhi analisis panjang.** Dari total artikel, 32.294 (98,65%) memiliki isi; 441 (1,35%) tidak. Rata-rata panjang dari isi yang tersedia sebesar sekitar 328,2 kata, bukan rata-rata atas teks kosong yang dianggap nol.
6. **Model lebih informatif daripada baseline mayoritas.** Macro-F1 model 85,36% melampaui baseline 40,69% sekitar 44,67 poin persentase. Evaluasi menunjukkan kemampuan membedakan dua rubrik URL, bukan memverifikasi kebenaran berita. Uji holdout CNN Indonesia menghasilkan macro-F1 88,51% untuk satu portal terpisah.

## Menjalankan secara lokal

Gunakan Python 3.12 agar konsisten dengan CI, Docker dan konfigurasi Streamlit Cloud. Versi library dikunci di [requirements.txt](requirements.txt).

```powershell
git clone https://github.com/alfitXX/tugas2-abd-2026.git
cd tugas2-abd-2026
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install pytest ruff
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Buka http://localhost:8501. Internet diperlukan karena aplikasi membaca dataset publik melalui URI `hf://`. Tidak perlu mengunduh CSV atau token untuk membuka dashboard.

### Mereproduksi pipeline dan model secara offline

```powershell
python src/download_data.py
python src/train_model.py
python src/prepare_hf_dataset.py
```

Jika CSV asli sudah ada dalam `data/raw/data.csv`, gunakan `python src/download_data.py --lewati-unduh`. Hash diverifikasi sebelum pemrosesan. Folder `data/processed` diabaikan Git. Hanya direktori staging `data/processed/hf_publish` yang boleh diunggah ke repo dataset publik, sesuai [panduan dataset](data/README.md).

### Menjalankan melalui Docker

```powershell
docker build -t dashboard-news-124 .
docker run --rm -p 127.0.0.1:8502:8501 dashboard-news-124
```

Buka http://localhost:8502. Build Docker berbasis Python 3.12 berhasil (11/11 tahap; build context 189 KB) dan dashboard berhasil dibuka dari container pada pengujian lokal. File mentah, model lokal, virtualenv, dan token tidak dikirim ke build context berkat `.dockerignore`. Docker digunakan untuk reprodusibilitas, bukan sebagai metode hosting Streamlit Community Cloud.

## Git, CI/CD, dan deployment

Alur: branch fitur → push → pull request → CI `validate` → merge main terlindungi → Streamlit Community Cloud memperbarui aplikasi dari main.

| Tahapan | Bukti / status |
|---|---|
| Phase 1 — Pitch & Architecture | [PR #1](https://github.com/alfitXX/tugas2-abd-2026/pull/1) merged |
| Phase 2A — Data Pipeline & Query Engine | [PR #2](https://github.com/alfitXX/tugas2-abd-2026/pull/2) merged |
| Phase 2B — Model & Dataset Publication | [PR #3](https://github.com/alfitXX/tugas2-abd-2026/pull/3) merged |
| Phase 3A — Streamlit UI | [PR #4](https://github.com/alfitXX/tugas2-abd-2026/pull/4) merged |
| Phase 3B — Deployment Configuration | [PR #5](https://github.com/alfitXX/tugas2-abd-2026/pull/5) merged |
| Final — dokumentasi, video dan release | Dalam finalisasi |

- 23 pengujian lokal lulus; CI push dan PR #5 juga lulus ([workflow PR #5](https://github.com/alfitXX/tugas2-abd-2026/actions/runs/52718946425)).
- Proteksi main: PR wajib, status check `validate` wajib, branch mutakhir, berlaku untuk admin; force push dan penghapusan dilarang. Karena proyek individu, approval anggota lain tidak diwajibkan.
- Keep-alive dijadwalkan setiap enam jam UTC (`17 */6 * * *`); manual dispatch telah lulus dalam 42 detik ([run 52720240919](https://github.com/alfitXX/tugas2-abd-2026/actions/runs/52720240919)). Skrip memeriksa dashboard dan KPI 32.735 artikel. Variable `STREAMLIT_URL` tersimpan di repository sendiri.
- URL live menggunakan branch main; dataset publik tidak membutuhkan token. Keep-alive membantu menjaga akses, bukan jaminan layanan tidak pernah mengalami downtime.
- Pengujian memakai fixture sintetis kecil, bukan data mentah yang dipublikasikan. Warning kompatibilitas DuckDB/scikit-learn/Actions dicatat; versi paket produksi dikunci.

Detail: [Phase 3B](docs/phase3_deploy.md) · [Tutorial deploy dosen](docs/tutorial_deploy.md).

## Struktur repositori

```text
.
├── app.py                      # UI Streamlit + chart/caching
├── .streamlit/config.toml      # Tema
├── src/
│   ├── profile_data.py         # Audit CSV
│   ├── download_data.py        # Pipeline DuckDB dan Polars
│   ├── queries.py              # Query engine berparameter
│   ├── train_model.py          # Eksperimen NLP offline
│   ├── prepare_hf_dataset.py   # Staging dataset publik minimum
│   └── dashboard_logic.py      # Narasi dan transformasi visual
├── data/                       # README dan laporan JSON agregat
├── docs/                       # Arsitektur, pipeline, evaluasi, deployment
├── tests/                      # Unit test & smoke test
├── .github/workflows/          # CI dan keep-alive
├── Dockerfile
├── .dockerignore
├── requirements.txt
└── identitas.md
```

## Etika Data dan UU PDP

Dataset berita publik berpotensi memuat nama, lokasi, kutipan, tautan dan data pribadi atau informasi sensitif mengenai individu, sehingga status publik sumber bukan alasan untuk menganggap semua isinya bebas dari risiko. Risiko yang diantisipasi adalah publikasi ulang informasi pribadi, profiling individu, penyalahgunaan URL, interpretasi rubrik yang keliru, serta penggunaan data melampaui tujuan akademik.

Sebagai langkah minimisasi sejalan dengan tujuan [UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi](https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022):

- Tidak mengunggah kembali judul, konten penuh, ringkasan, foto, embedding atau vocabulary/model yang berasal dari teks.
- Memprioritaskan agregasi portal, rubrik, tanggal, panjang isi, serta indeks kosakata tematik yang ditentukan sebelumnya; bukan indeks nama individu.
- Eksplorasi dibatasi ke metadata minimum dan tautan sumber; tidak melakukan identifikasi atau pencarian profil individu.
- Menjaga CSV, teks lokal, model, token dan Secrets di luar repository publik maupun Docker image. Hak cipta artikel tetap pada pemilik aslinya.
- Atribusi sumber, lisensi CC BY-NC 4.0 yang dicantumkan pada dataset asli, dan penggunaan akademik/nonkomersial. Tidak mengklaim data publik sepenuhnya anonim atau bebas hak cipta.

Keterbatasan: korpus tidak representatif untuk semua media Indonesia, tanggal tidak kontinu, rubrik merupakan label lemah dari URL, kata kunci terbatas pada kosakata tematik, dan model hanya menguji dua rubrik. Dashboard bukan alat penilaian kredibilitas, sentimen, atau kebenaran berita.

## Pernyataan Penggunaan AI

- **Menggunakan AI:** Ya.
- **Alat:** ChatGPT.
- **Komponen yang dibantu:** penelaahan rubrik; audit dan rancangan pipeline DuckDB/Polars; penyusunan kode, test dan evaluasi model; UI Streamlit, grafik Plotly, dan insight; Git/CI, Docker, deployment, perbaikan keep-alive dan dokumentasi.
- **Tanggung jawab:** mahasiswa menjalankan pengujian pada data asli, memeriksa keluaran model, melakukan commit/push dan deployment pada akun sendiri, memahami algoritme dan alur kode, serta bertanggung jawab atas integritas hasil yang dikumpulkan. Tidak mengklaim review oleh anggota lain, angka model, video, atau rilis yang belum dibuat.
