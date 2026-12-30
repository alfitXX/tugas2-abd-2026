# Phase 2A — Data Pipeline dan Query Engine

## Tujuan

Menyediakan data berita olahan dan query engine untuk tahap dashboard. Ruang lingkup PR ini adalah konversi, kualitas data, label rubrik URL, kata kunci offline, SQL berparameter, dan pengujian. Klasifikasi berbasis teks serta evaluasinya berada pada PR Phase 2B.

## Cara menjalankan

Dari root repository, aktifkan virtual environment yang sama dengan Phase 1. Pastikan `data/raw/data.csv` adalah file sumber yang sudah lolos verifikasi SHA-256.

```powershell
python -m pytest -q
python src/download_data.py --lewati-unduh
Get-Content data/profile_processed.json
```

Jalankan kembali test setelah pipeline selesai. Test hanya memakai CSV kecil buatan sendiri; tidak membutuhkan file 738 MB pada GitHub Actions.

## Teknik pengolahan

1. SHA-256 diverifikasi terhadap profil Phase 1. CSV yang berbeda tidak diproses diam-diam.
2. DuckDB membaca CSV secara streaming/kolumnar, menangani kutip, memilih enam kolom penting, membatasi memori 512 MB dan dua thread, serta memakai database sementara di disk. Raw embedding tidak dimaterialisasi dalam tabel staging.
3. ID, portal, URL, waktu diparsing dan divalidasi. URL harus diawali http(s); tanggal dikonversi menjadi UTC. Baris tanpa metadata wajib dibuang dan dihitung. Duplikat ID dipilih secara deterministik berdasarkan waktu/URL; duplikat URL dipilih berdasarkan waktu/ID.
4. Isi kosong dipertahankan sebagai NULL agar statistik metadata tidak kehilangan artikel tersebut; panjang kata NULL dan indikator `memiliki_isi` false. Model teks nanti hanya melibatkan data yang memenuhi syarat.
5. Rubrik diekstrak dari metadata URL. Kata kunci dihitung offline pada teks dengan kosakata tematik yang ditentukan sebelumnya; output hanya pasangan ID–kata kunci unik.
6. DuckDB menulis Parquet ZSTD. Polars lazy scan mengambil agregat kualitas, distribusi kategori/portal, dan jumlah pasangan kata kunci. Data olahan final ditulis sesudah pemeriksaan ID/URL unik.

### Aturan rubrik (label lemah)

| Kategori | Sinyal URL yang digunakan |
|----------|---------------------------|
| ekonomi_bisnis | domain bisnis.tempo.co, economy.okezone.com; segmen ekonomi (CNN/JawaPos), market (CNBC), bisnis (Suara), kumparanbisnis |
| nasional_umum | domain nasional.tempo.co, nasional.okezone.com, news.okezone.com; segmen nasional (CNN/JawaPos), news (CNBC/Suara), kumparannews atau berita-terkini |
| regional | domain megapolitan.okezone.com dan kanal Kumparan regional eksplisit dalam skrip |
| olahraga | kumparanbola, kumparansport |
| hiburan | kumparanhits |
| otomotif | kumparanoto |
| gaya_hidup | kumparanmom, kumparanwoman |
| tidak_terpetakan | URL tidak cocok dengan mapping yang terdokumentasi |

Label ini merupakan rubrik asal, bukan label hasil anotasi manual isi, dan tidak mengasumsikan satu portal selalu hanya memiliki satu topik. Cakupan mapping dilaporkan setelah pipeline berjalan. Analitik klasifikasi akan dibatasi pada rubrik yang memiliki sinyal jelas.

Pemeriksaan independen awal pada CSV asli dengan aturan yang sama menghasilkan jumlah berikut (bukan laporan eksekusi DuckDB/Parquet):

| Kategori | Artikel mentah |
|----------|---------------:|
| ekonomi_bisnis | 8.954 |
| nasional_umum | 19.540 |
| regional | 1.685 |
| olahraga | 412 |
| hiburan | 312 |
| otomotif | 178 |
| gaya_hidup | 208 |
| tidak_terpetakan | 1.446 |
| **Total** | **32.735** |

Cakupan pemetaan awal 95,58%; bandingkan hasil ini dengan `profile_processed.json` setelah pipeline berhasil. Perbedaan hanya dapat diterima jika dijelaskan oleh aturan cleaning atau perbedaan ekstraksi yang dilaporkan.

## Query engine

`src/queries.py` menyediakan fungsi berita berikut dengan filter portal, tanggal UTC, kategori, dan kata kunci. File Parquet lokal atau URI `hf://` digunakan sebagai parameter `read_parquet(?)`. Nilai filter di-bind dengan placeholder, bukan interpolasi string SQL. Apabila keyword dipilih, EXISTS terhadap tabel kata kunci membatasi dokumen yang cocok.

| Fungsi | Hasil |
|--------|-------|
| query_news_options | Pilihan portal, kategori, rentang tanggal |
| query_news_summary | KPI total, portal, hari teramati, artikel berisi, rata-rata panjang |
| query_news_daily | Jumlah per tanggal teramati dan portal |
| query_news_sources / query_news_categories | Distribusi portal / rubrik |
| query_news_source_categories | Jumlah per portal dan rubrik |
| query_news_lengths | Min, Q1, median, Q3, maks panjang artikel berisi |
| query_news_heatmap | Hari ISO dan jam UTC |
| query_news_keywords | Frekuensi dokumen kata kunci tematik |
| query_news_keyword_trend | Hitungan dokumen bertanggal untuk satu kata kunci |
| query_news_explore | Metadata dan tautan artikel, jumlah baris dibatasi |

`NewsFilters()` dengan tuple sumber/rubrik kosong berarti seluruh opsi; antarmuka nanti dapat menampilkan pesan bila pengguna memilih filter yang tidak mempunyai hasil. Celah tanggal tetap tidak diisi nol. Koneksi DuckDB untuk Cloud dan caching Streamlit akan dikelola pada Phase 3.

Fungsi query template dosen dipertahankan sementara supaya test dan app awal tidak rusak. Dashboard berita akan menggunakan fungsi baru saat Phase 3.

## Privasi dan output

Hanya `berita.parquet` dan `kata_kunci.parquet` yang merupakan kandidat publikasi setelah pemeriksaan. Tidak boleh mengunggah `berita_teks_lokal.parquet`, raw CSV, ZIP, atau database staging. Data pihak ketiga tetap harus digunakan sesuai lisensi dan pembatasan yang berlaku, termasuk minimisasi data pribadi dan atribusi. HF repository olahan akan dibuat setelah output aktual diuji; jangan mengisi URL publik atau metrik dengan placeholder yang seolah sudah berhasil.

## Verifikasi yang dibutuhkan

- Test seluruh repository harus lulus di lingkungan pengguna dan GitHub CI.
- `data/profile_processed.json` harus dihasilkan dari CSV yang SHA-256-nya cocok.
- Total baris bersih harus sesuai aturan penanganan invalid/duplikat yang dilaporkan; ID dan URL unik setelah cleaning.
- Jumlah kategori harus sama dengan jumlah artikel bersih.
- Ukuran masing-masing Parquet harus dicatat. Tidak perlu menggandakan data untuk memenuhi batas ukuran.
- Komit skrip, test dan ringkasan JSON agregat setelah berhasil; tidak komit data besar.

**Catatan:** metrik klasifikasi, dataset Hugging Face yang telah dipublikasikan, UI Streamlit, serta video presentasi berada di PR lanjut dan bukan hasil PR ini.
