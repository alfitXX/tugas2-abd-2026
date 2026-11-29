# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data  
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)  
**Nama Tim:**   Analitik Berita Online Indonesia_124
**Topik / Judul Produk Data:** Dashboard Analitik Berita Online Indonesia  

---

## 1. Problem Statement & Sasaran Pengguna (The Pitch)

### 1.1 Latar Belakang Masalah
Setiap hari portal berita Indonesia menerbitkan ribuan artikel tentang politik, ekonomi, hukum, dan kehidupan sosial. Volume dan keragaman teks ini membuat pembaca sulit melihat gambaran besarnya: portal mana yang paling aktif, kapan lonjakan pemberitaan terjadi, dan isu apa yang sedang ramai dibicarakan. Membaca artikel satu per satu tidak mungkin dilakukan untuk menjawab pertanyaan tersebut.

Produk data ini menyajikan korpus artikel dari tujuh portal berita sebagai dashboard interaktif. Pengguna dapat memilih portal, rentang tanggal, dan kata kunci, lalu langsung melihat tren volume pemberitaan, perbandingan antarportal, serta kata kunci yang dominan, tanpa mengolah data teks mentah yang besar secara manual.

### 1.2 Target Pengguna (Target Audience)
- **Mahasiswa dan peneliti media/komunikasi/NLP** yang membutuhkan eksplorasi cepat atas korpus berita berbahasa Indonesia.
- **Jurnalis dan analis media** yang memantau intensitas pemberitaan sebuah isu pada berbagai portal.
- **Praktisi humas dan komunikasi** yang ingin melihat seberapa sering sebuah topik muncul dan di portal mana.
- **Masyarakat umum** yang ingin memahami pola pemberitaan online.

### 1.3 Nilai Tambah & Wawasan Utama
Setelah berinteraksi dengan dashboard, pengguna dapat:
1. Mengetahui **portal dan hari dengan volume pemberitaan tertinggi**, serta lonjakan yang menandai peristiwa besar.
2. Membandingkan **gaya pemberitaan antarportal** (jumlah artikel, panjang artikel, jam terbit favorit).
3. Menemukan **kata kunci dan frasa dominan** per portal atau per periode.
4. Melacak **tren kemunculan sebuah kata kunci** (misalnya isu tertentu) dari hari ke hari.
5. Menelusuri artikel yang relevan lewat pencarian, lalu membuka sumber aslinya, dan mengunduh ringkasan hasil filter.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | `iqballx/indonesian_news_datasets` (Hugging Face), berkas `data.csv` |
| **Sumber Resmi** | [https://huggingface.co/datasets/iqballx/indonesian_news_datasets](https://huggingface.co/datasets/iqballx/indonesian_news_datasets); lisensi cc-by-nc-4.0 (non-komersial). Hak cipta tiap artikel tetap milik portal asalnya |
| **Format Awal** | CSV (berkas `data.csv`), dikonversi oleh `src/download_data.py` menjadi Parquet |
| **Ukuran Data** | **738 MB** (berkas `data.csv` mentah), memenuhi syarat >500 MB. Ukuran ini sebagian besar berasal dari kolom `embedding` (vektor numerik per artikel); jumlah artikelnya sekitar 32,7 ribu. Jumlah baris pasti dicatat di `data/README.md` setelah dihitung |
| **Dimensi Waktu / Temporal** | Artikel bertanggal sekitar Maret–April 2023 (rentang pasti dikonfirmasi setelah data dihitung), dengan cap waktu per artikel |
| **Fitur / Kolom Kunci** | `id`, `source`, `title`, `url`, `content`, `date`, `summary` (kolom `embedding`, `image`, `created_at`, `updated_at` tidak dipakai di dashboard) |

**Sumber berita:** Tempo, CNN Indonesia, CNBC Indonesia, Okezone, Suara, Kumparan, dan JawaPos.

**Catatan skala:** selain berukuran 738 MB, teks lengkap puluhan ribu artikel setara jutaan kata sehingga pemrosesan teks (tokenisasi dan penghitungan frekuensi kata) tetap memerlukan mesin analitik kolumnar seperti DuckDB. Setelah kolom `embedding` dibuang, data yang dipakai dashboard menjadi jauh lebih ringkas, dan hal ini sengaja dilakukan agar aplikasi cepat dan muat di HuggingFace Spaces.

**Catatan kualitas data:** dataset hanya mencakup rentang waktu pendek dan 7 portal, sehingga hasil tidak mewakili seluruh pemberitaan Indonesia. Kolom `summary` dibuat otomatis dengan model bahasa dan bukan tulisan redaksi.

---

## 3. Diagram Arsitektur Data & Aliran Informasi

```mermaid
flowchart TD
    S[Hugging Face Datasets<br/>iqballx/indonesian_news_datasets data.csv 738 MB] -->|src/download_data.py<br/>unduh sekali| R[data/raw/data.csv<br/>CSV mentah, tidak dikomit]
    R -->|DuckDB read_csv<br/>buang kolom embedding, rapikan tipe data| P[Parquet ringkas<br/>data/berita_parquet/berita.parquet]
    P --> A[DuckDB In-Process Analytics Engine<br/>read_parquet]
    A -->|Agregasi SQL<br/>per hari, sumber, jam, kata| B[Polars Transformation<br/>moving average, pivot, filter stopword]
    B -->|Hasil ringkas terstruktur| C[Streamlit Caching Layer @st.cache_data]
    C --> D[Interactive UI Controls<br/>Sidebar Widgets dan Date Pickers]
    D --> E[Plotly Express Charts dan Tabel]
    E --> F[HuggingFace Spaces Live Web App<br/>Docker, port 8501]
```

Alur singkat: CSV mentah diunduh sekali, kolom `embedding` yang berat dibuang, dan hasilnya disimpan sebagai Parquet kolumnar. Setiap interaksi pengguna dijawab oleh kueri DuckDB atas Parquet tersebut, hasilnya diolah Polars, di-cache Streamlit, lalu digambar dengan Plotly.

---

## 4. Rencana Pemrosesan Data & Strategi Caching

### 4.1 Peran DuckDB (SQL Engine)
- **Cara membaca data:** `read_csv` untuk konversi awal (dengan penanganan teks multibaris), lalu `read_parquet('data/berita_parquet/*.parquet')` untuk seluruh kueri dashboard.
- **Operasi berat yang didelegasikan ke DuckDB:**
  - Agregasi jumlah artikel per hari, minggu, dan sumber (`date_trunc`, `GROUP BY`).
  - Distribusi panjang artikel dan jam terbit (heatmap jam × hari).
  - Penghitungan frekuensi kata: `string_split` dan `unnest` pada kolom isi, disaring dengan daftar stopword bahasa Indonesia.
  - Tren kata kunci: jumlah artikel per hari yang memuat kata tertentu (`ILIKE`).
  - `SUMMARIZE` untuk profil cepat kualitas data dan nilai hilang.

### 4.2 Peran Polars (Transformasi Data)
- Merapikan hasil agregasi (tipe tanggal, zona waktu WIB) dan membuat kolom turunan (`tanggal`, `jam`, `hari`).
- Menghitung **rata-rata bergerak** 7 hari pada deret volume harian.
- Membuat *pivot* jam × hari untuk heatmap serta *top-N* kata per portal.
- Opsional: pengelompokan topik sederhana (TF-IDF dan KMeans dengan scikit-learn) atas sampel artikel.

### 4.3 Strategi Optimasi Memori & Caching Streamlit
- Setiap fungsi kueri berat dibungkus `@st.cache_data` dengan parameter filter sebagai kunci cache.
- **Teks mentah seluruh artikel tidak disimpan di `st.session_state`.** Yang masuk ke UI hanya hasil agregasi dan cuplikan hasil pencarian terbatas (misalnya 100 baris).
- Koneksi DuckDB dibuat sekali dengan `@st.cache_resource`.
- Kolom `embedding` dibuang saat konversi sehingga Parquet jauh lebih kecil daripada CSV mentah.
- File data (`*.parquet`, `*.csv`, `data/raw/`) diabaikan oleh `.gitignore` dan tidak dikomit ke GitHub. Cara menyediakan data di Spaces (unduh saat container pertama berjalan, atau dari HuggingFace Dataset repo tim) diputuskan dan diuji pada Phase 2.

---

## 5. Rencana Tampilan Dashboard (Wireframe & Fitur UI)

1. **Header & Key Metrics KPI:**
   - 4 kartu metrik: total artikel terfilter, jumlah portal, rata-rata panjang artikel (kata), dan hari dengan artikel terbanyak.
2. **Filter Interaktif (Sidebar):**
   - Pemilihan portal (multiselect), slider rentang tanggal, granularitas (hari/minggu), dan kolom input kata kunci.
3. **Panel Visualisasi Utama:**
   - **Tab 1 — Tren Volume:** line chart jumlah artikel per hari per portal dengan range slider dan rata-rata bergerak 7 hari.
   - **Tab 2 — Perbandingan Portal:** bar chart jumlah artikel per portal, box plot panjang artikel, dan heatmap jam × hari terbit.
   - **Tab 3 — Kata Kunci:** kata dan frasa teratas per portal atau periode, serta grafik tren kemunculan kata kunci yang diketik pengguna.
   - **Tab 4 — Cari Artikel:** pencarian di judul dan ringkasan, tabel hasil (judul, portal, tanggal, tautan sumber), dan tombol unduh CSV hasil filter. Teks lengkap artikel tidak ditampilkan ulang.
4. **Keterangan Sumber:** nama dataset, lisensi cc-by-nc-4.0, dan catatan bahwa hak cipta artikel milik portal asal.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

| Anggota Tim | Tanggung Jawab Utama di Phase 1 - 4 |
|-------------|-------------------------------------|
| Mahasiswa 1 | Desain arsitektur, data pipeline (`src/download_data.py`, konversi Parquet), dan integrasi Dockerfile |
| Mahasiswa 2 | Penyusunan kueri analitik DuckDB (`src/queries.py`), frekuensi kata, dan optimasi Parquet |
| Mahasiswa 3 | Desain antarmuka Streamlit, visualisasi Plotly, dan deployment ke HF Spaces |

Nama lengkap, NIM, dan akun GitHub masing-masing anggota tercantum di `identitas.md`.

---

## 7. Risiko dan Mitigasi

| Risiko | Mitigasi |
|--------|----------|
| Ukuran 738 MB sebagian besar berasal dari kolom `embedding`, bukan dari banyaknya baris | Dinyatakan terbuka di dokumen ini; ukuran data yang dipakai aplikasi dilaporkan terpisah setelah kolom `embedding` dibuang; skala pemrosesan teks dijelaskan pada bagian 2 |
| Teks artikel multibaris merusak pembacaan CSV | Memakai `read_csv` DuckDB dengan penanganan kutip dan multibaris, diuji pada Phase 2 |
| Dataset punya dua berkas dengan skema berbeda | Hanya `data.csv` yang dipakai; berkas `data_with_nomic_embeddings.csv` diabaikan |
| Hak cipta artikel milik portal | Dashboard hanya menampilkan judul, ringkasan, dan tautan ke sumber asli; lisensi non-komersial dicantumkan |
| Rentang waktu pendek dan hanya 7 portal | Dicatat sebagai keterbatasan di dashboard; kesimpulan tidak digeneralisasi ke seluruh media Indonesia |