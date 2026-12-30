# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data  
**Target Check-in:** Pertemuan 10  
**Nama Tim:** Analitik Berita Online Indonesia - 124  
**Topik / Judul Produk Data:** Dashboard Analitik Berita Online Indonesia  
**Pelaksana:** Rizqullah Zuhayr Alfito Khan — 202310370311124 (@alfitXX)

## 1. Problem Statement & Sasaran Pengguna (The Pitch)

### 1.1 Latar belakang

Portal berita Indonesia menerbitkan artikel dalam berbagai rubrik dan waktu. Membandingkan pola volume artikel, cakupan isu, dan perbedaan antarportal secara manual membutuhkan banyak waktu. Dataset teks juga memiliki kolom besar, sehingga pemrosesan dan pemuatan langsung seluruh CSV ke dalam dashboard tidak efisien.

Produk data ini dirancang sebagai dashboard interaktif untuk mengeksplorasi korpus berita dari tujuh portal. Pengguna dapat memahami distribusi artikel menurut periode, portal, dan rubrik, melihat kata kunci dominan, serta menelusuri sumber berita secara terbatas. Analisis didasarkan pada artikel yang ada dalam korpus, bukan keseluruhan berita di Indonesia.

### 1.2 Target pengguna

- Mahasiswa dan peneliti media, komunikasi, atau NLP yang membutuhkan eksplorasi korpus berita Indonesia.
- Jurnalis, analis media, dan praktisi humas yang membandingkan volume dan fokus pemberitaan antarportal.
- Masyarakat umum yang ingin memahami pola pemberitaan dari data yang tersedia.

### 1.3 Pertanyaan analitik

1. Portal mana yang paling banyak berkontribusi pada dataset?
2. Bagaimana volume artikel pada tanggal yang teramati dan apakah ada konsentrasi periode tertentu?
3. Bagaimana distribusi rubrik berita dan variasinya antarportal?
4. Bagaimana distribusi panjang artikel dan jam publikasi antarportal?
5. Kata kunci apa yang dominan pada rubrik atau portal tertentu, dan bagaimana kinerja model klasifikasi rubrik berbasis teks?

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| Nama dataset | `iqballx/indonesian_news_datasets`, file `data.csv` |
| Sumber | [Dataset card Hugging Face](https://huggingface.co/datasets/iqballx/indonesian_news_datasets), [file mentah](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/blob/main/data.csv) |
| Lisensi sumber | CC BY-NC 4.0, hak cipta artikel tetap pada pemegang hak masing-masing |
| Skala | 32.735 artikel, 11 kolom, 737.915.204 byte (737,92 MB) |
| Waktu publikasi (UTC) | 10 Agustus 2018 – 11 April 2023; 41 hari kalender teramati dan tidak kontinu |
| Cakupan | 7 portal: Kumparan, Okezone, CNBC Indonesia, Suara, CNN Indonesia, Tempo, JawaPos |
| Kolom utama | `id`, `source`, `title`, `url`, `content`, `date`, `summary` |
| Audit | [Profil data mentah](../data/profile_raw.json) dan [panduan dataset](../data/README.md) |

File CSV telah diperiksa hingga seluruh baris; SHA-256 sesuai snapshot sumber. Terdapat 441 isi artikel kosong, 160 URL gambar kosong, dan 10 ringkasan kosong. ID serta URL tidak kosong dan tidak berulang pada file mentah. Distribusi bulan UTC: Agustus 2018 satu artikel, Maret 2023 sebanyak 21.223, dan April 2023 sebanyak 11.511. Satu artikel 2018 akan diperiksa pada tahap pembersihan; tidak dihapus tanpa alasan.

**Skala data:** syarat ukuran mentah >500 MB terpenuhi, tetapi payload kolom embedding menyumbang 86,12% byte CSV. Kolom itu tidak diperlukan untuk dashboard dan akan dibuang pada konversi agar output efisien. Dua Parquet publik telah berukuran total 1.654.959 byte; perlu konfirmasi dosen jika ukuran minimum juga diterapkan pada data olahan.

**Metadata kategori:** sumber berita dan waktu sudah tersedia, tetapi dataset tidak memiliki label rubrik eksplisit. Pada Phase 2, domain/subdomain dan segmen URL yang telah diperiksa akan digunakan untuk memetakan rubrik sumber (contohnya `bisnis.tempo.co`, `economy.okezone.com`, atau segmen `ekonomi` dan `nasional`). Aturan dan cakupannya didokumentasikan. Artikel yang tidak cocok menjadi tidak terpetakan; label rubrik asal bukan anotasi manual topik artikel.

## 3. Diagram Arsitektur Data & Aliran Informasi

```mermaid
flowchart TD
    S["Hugging Face: data.csv (737,92 MB)"] --> R["CSV mentah lokal, tidak di-commit"]
    R --> D["DuckDB: baca CSV, validasi, bersihkan, ekstraksi metadata"]
    D --> P["Parquet lokal: metadata dan fitur turunan"]
    P --> N["NLP offline: kata kunci, TF-IDF, klasifikasi dan evaluasi"]
    N --> O["Parquet olahan minimum dan tabel agregat"]
    O --> H["Hugging Face Datasets: publikasi data olahan"]
    H -->|"read_parquet hf://"| Q["DuckDB: kueri SQL berparameter"]
    P -.->|"uji lokal"| Q
    Q --> T["Polars: transformasi hasil ringkas"]
    T --> C["Streamlit cache_data / cache_resource"]
    C --> U["Filter, KPI, grafik Plotly, insight"]
    U --> W["Streamlit Community Cloud"]
    G["GitHub: branch fitur, PR, lint dan pytest"] -->|"merge main"| W
```

Pemrosesan teks dan evaluasi model dilakukan offline. Aplikasi production membaca Parquet olahan dari Hugging Face menggunakan DuckDB, bukan membaca raw CSV atau melatih model saat pengguna mengubah filter. Dockerfile dipertahankan untuk reprodusibilitas lokal, bukan sebagai metode deployment Streamlit Cloud.

## 4. Rencana Pemrosesan Data, Analitik, dan Caching

### 4.1 DuckDB (SQL engine)

- Membaca `data/raw/data.csv` dengan penanganan CSV bertanda kutip dan teks multibaris; memilih kolom yang diperlukan, menghindari materialisasi embedding.
- Mengonversi tanggal ke tipe timestamp UTC, normalisasi portal dan string, menandai nilai kosong, memvalidasi ID/URL, serta memeriksa duplikat sebelum ekspor Parquet.
- Mengekstraksi rubrik dari aturan domain/segmen URL, memisahkan label yang tidak dapat dipastikan.
- Menyusun kueri berparameter (`?`) untuk agregasi berdasarkan tanggal, portal, kategori dan filter lain; tidak menyisipkan masukan pengguna langsung ke SQL.
- Menghitung statistik dan kualitas data serta menyimpan output olahan yang diperlukan saja.

### 4.2 Polars untuk transformasi

- Membentuk tabel ringkas untuk KPI, pivot, distribusi jam/hari, dan kontribusi antarportal.
- Melakukan transformasi data secara lazy atau pada hasil agregasi agar memori terjaga.
- Tidak mengisi hari yang tidak teramati sebagai nol tanpa dasar. Grafik menampilkan tanggal teramati dan memberi penanda celah. Waktu UTC konsisten; jika ditampilkan sebagai WIB, zona waktu akan dilabeli jelas.

### 4.3 Analitik lanjutan (implementasi Phase 2)

Membangun klasifikasi teks biner untuk rubrik ekonomi/bisnis vs nasional/berita umum, menggunakan label lemah yang diturunkan dari rubrik URL dengan aturan terdokumentasi. Label lain atau tidak terpetakan tidak digunakan sebagai target untuk eksperimen tersebut.

- Masukan model: hanya teks judul yang tersedia, setelah normalisasi dan pembersihan; URL, nama portal, label rubrik, dan metadata yang secara langsung menentukan label tidak digunakan sebagai fitur.
- TF-IDF berdimensi terbatas dan Logistic Regression sebagai model awal, dibandingkan dengan baseline kelas mayoritas; pemrosesan sparse untuk hemat memori.
- Bagi data latih dan uji secara stratified dengan seed tercatat setelah pemeriksaan artikel mirip; bila cakupan kelas memungkinkan, evaluasi tambahan pada portal yang ditahan agar pengaruh gaya portal dapat diperiksa.
- TF-IDF di-fit hanya pada data latih. Laporkan distribusi kelas, jumlah data, accuracy, precision, recall, macro-F1, dan confusion matrix pada data uji.
- Hasil evaluasi mengukur kesesuaian dengan label lemah rubrik sumber, bukan kebenaran topik hasil anotasi manusia. Tidak mengklaim akurasi yang belum diukur.

Kata kunci dihitung secara offline dengan kosakata tematik tetap (27 istilah), pencocokan batas kata, deduplikasi pasangan ID–kata kunci dan agregasi frekuensi dokumen, lalu disimpan ke Parquet. Mengingat cakupan waktu terbatas dan tidak kontinu, forecasting jangka panjang tidak dipilih sebagai analitik utama.

### 4.4 Optimasi memori, caching, dan publikasi

- Raw CSV dan embedding tidak dimuat oleh Streamlit. DuckDB digunakan sebagai engine agregasi, dengan hasil kueri berukuran terbatas; Polars digunakan setelah agregasi.
- Gunakan `@st.cache_data` untuk agregat kueri dengan filter dan URI sebagai kunci cache, TTL satu jam serta jumlah cache terbatas. Satu koneksi DuckDB per kelompok kueri ditutup setelah hasil didapat.
- Simpan raw CSV lokal dan Parquet olahan pada Hugging Face Datasets; aplikasi cloud membaca melalui `hf://`. Tidak menyimpan token pada repository.
- Batasi data yang dipublikasikan pada metadata yang perlu, tautan sumber, fitur turunan dan agregat. Teks lengkap, embedding, data pribadi yang tidak perlu, serta token tidak dipublikasikan.

## 5. Dashboard yang diimplementasikan

- **Filter sidebar:** portal, rentang tanggal, kategori, dan pemilihan kata kunci yang telah diproses offline.
- **KPI:** artikel terfilter, jumlah portal, rata-rata panjang artikel yang isinya tersedia, dan jumlah hari teramati.
- **Tab Tren:** line chart volume artikel pada hari teramati dan tren kata kunci jika cakupan cukup.
- **Tab Portal & Kategori:** bar chart jumlah artikel, stacked bar rubrik per portal, box plot panjang artikel, heatmap jam/hari.
- **Tab Kata Kunci & Model:** bar chart frekuensi dokumen per kata kunci, confusion matrix dan metrik klasifikasi hasil offline.
- **Tab Eksplorasi:** tabel metadata yang relevan dan tautan ke sumber asli, tanpa menampilkan ulang isi lengkap; ekspor hasil agregasi bila sesuai kebijakan data.
- Minimal enam grafik, tiga jenis grafik, tiga widget filter, lima narasi insight berdasarkan angka aktual, serta pesan ketika hasil filter kosong.

## 6. Pembagian Tugas & Tanggung Jawab

| Peran | Pelaksana | Tanggung jawab |
|-------|-----------|----------------|
| Data Backend | Rizqullah Zuhayr Alfito Khan | Audit data, pipeline DuckDB/Polars, Parquet, analitik lanjutan, evaluasi, tests, Hugging Face Datasets |
| Aplikasi Frontend | Rizqullah Zuhayr Alfito Khan | Streamlit, filter, caching, KPI, chart, narasi insight |
| Repo & Deploy Maintainer | Rizqullah Zuhayr Alfito Khan | Branch fitur, PR, CI/CD, Docker, deployment, README, keep-alive, release |

Pengerjaan individu sesuai ketentuan rubrik; ketiga peran dipegang oleh mahasiswa yang sama. Detail nama, NIM, dan akun GitHub tercatat dalam [identitas.md](../identitas.md).

## 7. Risiko dan Mitigasi

| Risiko | Mitigasi |
|--------|----------|
| Ukuran mentah dominan embedding dan Parquet olahan berpotensi jauh lebih kecil | Laporkan ukuran mentah/olahan dengan jelas, tidak menggandakan data, konfirmasi dosen jika perlu |
| CSV berisi teks multibaris dan tanda kutip | Audit streaming dan konversi dengan parser CSV yang benar; uji data multibaris |
| Dua file dataset memiliki skema berbeda | Hanya memakai data.csv dan memeriksa SHA-256 serta skema |
| Teks kosong dan artikel mirip | Aturan null sesuai kebutuhan metrik, inspeksi duplikasi ID/URL/judul sebelum split model |
| Rubrik URL adalah label lemah | Dokumentasikan mapping, cakupan, label tidak terpetakan dan batas interpretasi metrik |
| Cakupan waktu dan portal tidak representatif | Tampilkan celah waktu dan batas generalisasi; tidak menyamakan data tidak tersedia dengan nol |
| Data pribadi dan hak cipta | Gunakan data secara nonkomersial, atribusi sumber, kurangi kolom yang dipublikasikan, agregasi, hindari teks lengkap |
| RAM terbatas / token terekspos | Parquet + pushdown/projection, caching, kueri berparameter, rahasia melalui Secrets |
| Pengerjaan individu | Semua peran tetap dikerjakan; PR, status check, commit bertahap, dan bukti evaluasi yang nyata (tidak membuat review palsu) |

## 8. Status checkpoint

Phase 1 (PR #1) mencakup identitas, pitch, arsitektur, sumber, dan audit data mentah. Phase 2A dan 2B (PR #2–3) menghasilkan pipeline, query engine, evaluasi model dan dataset publik. Phase 3A dan 3B (PR #4–5) menghasilkan dashboard, deployment, konfigurasi dependensi dan keep-alive. Seluruh lima PR telah merged. Dashboard live: [Streamlit](https://indonesian-news-analytics-124.streamlit.app/). Dataset: [Hugging Face olahan](https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124).

## 9. Hasil aktual

- Data: 32.735 artikel bersih dan 67.152 pasangan ID–kata kunci; 0 metadata invalid/dedup ID/URL; 441 artikel dengan isi kosong.
- Model: 28.302 judul layak eksperimen, train 22.641 dan test 5.661; accuracy 86,89%, macro-F1 85,36%, baseline mayoritas macro-F1 40,69%.
- Holdout CNN Indonesia: accuracy 91,07%, macro-F1 88,51%. Label lemah dan hasil eksperimen offline tidak dipengaruhi filter dashboard.
- Dashboard membaca langsung dua Parquet publik melalui URI `hf://`. Caching menyimpan agregat kueri, bukan CSV atau model.
- Test: 23 lulus lokal; CI PR #5 lulus. Docker build berhasil dan dashboard dibuka melalui container. Keep-alive manual sukses (run 52720240919).
- Insight final disajikan di [README utama](../README.md#insight-utama).
- Video dan rilis v1.0 diselesaikan setelah pengujian akses tautan video.
