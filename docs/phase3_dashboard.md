# Phase 3A — Dashboard Streamlit

## Menjalankan

Dari root repository, aktifkan virtual environment dan jalankan:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```

Default aplikasi membaca dua Parquet publik dari
[fitokhan/indonesian-news-analytics-124](https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124)
melalui URI `hf://` dalam fungsi-fungsi `src/queries.py`. Tidak perlu akun atau token HF untuk dataset publik. Tidak ada data sintetis pada mode produksi. Koneksi internet dibutuhkan.

Mode lokal opsional (untuk debugging, bukan default produksi):

```powershell
$env:NEWS_DATA_MODE = "local"
python -m streamlit run app.py
```

Aplikasi membaca `data/processed/berita.parquet` dan `data/processed/kata_kunci.parquet`.
Setelah uji lokal selesai, hapus variabel agar kembali ke HF:

```powershell
Remove-Item Env:NEWS_DATA_MODE -ErrorAction SilentlyContinue
Remove-Item Env:NEWS_DATA_DIR -ErrorAction SilentlyContinue
```

Tidak diperlukan training ulang atau CSV mentah untuk menjalankan dashboard. Evaluasi model dibaca dari `data/model_metrics.json` yang sudah dikomit pada Phase 2B.

## Fitur dan kecocokan dengan rubrik

| Kriteria frontend | Implementasi |
|---|---|
| Minimal tiga widget filter | Empat filter sidebar: portal, rubrik, rentang tanggal UTC, kata kunci |
| KPI | Total artikel, portal aktif, hari teramati, rata-rata panjang |
| Minimal enam grafik, tiga jenis | Volume harian (garis/marker), heatmap jam-hari, bar portal, donut rubrik, bar bertumpuk rubrik per portal, box plot panjang, bar kata kunci, tren kata kunci, confusion matrix, bar baseline vs model |
| Minimal lima narasi berbasis hasil | Cakupan, portal dominan, rubrik dominan, puncak volume, kualitas/panjang isi, kata kunci; ditambah narasi evaluasi model dan holdout portal |
| Caching | `st.cache_data` TTL satu jam, jumlah cache dibatasi, filter dan URI menjadi kunci; koneksi DuckDB dibuat per kelompok kueri dan ditutup |
| Hasil kosong | KPI nol dan pesan relevan, tanpa grafik palsu atau pembagian nol |
| Eksplorasi | Metadata hingga 1.000 catatan dan tautan artikel asli; ekspor CSV agregat portal |
| Etika | Tidak mempublikasikan judul, teks lengkap, ringkasan, embedding, atau model lokal; batas cakupan, metadata URL, atribusi sumber |

## Interpretasi visual

- Grafik tanggal mengagregasikan tanggal yang teramati melalui DuckDB. Sumbu kategorikal memberi jarak visual sama untuk setiap tanggal teramati; garis diputus saat ada tanggal kalender yang tidak teramati. Gap bukan nol publikasi.
- Rubrik adalah label lemah yang diekstrak dari URL. Komposisi dalam dataset tidak membuktikan distribusi seluruh berita atau popularitas portal.
- Box plot memakai kuartil 1–3, median, dan rentang min–maks; null panjang kata dikeluarkan.
- Kata kunci dihitung berdasarkan jumlah dokumen yang memuat istilah dari kosakata tematik. Satu artikel bisa muncul pada beberapa istilah.
- Model klasifikasi dua rubrik dilatih offline. Metrik tetap global, **tidak berubah oleh filter**, dan tidak mengukur kebenaran isi berita.

## Checklist verifikasi Phase 3A

Jalankan `python -m pytest -q` (mencakup test logika narasi, celah tanggal, heatmap, dan smoke test Streamlit menggunakan Parquet sintetis kecil dalam direktori temporer). Data contoh ini digunakan **hanya untuk test**, tidak pernah digunakan oleh dashboard produksi.

Saat menjalankan aplikasi dengan HF sesuai default, verifikasi:

1. Kondisi awal membaca 32.735 artikel, 7 portal, 41 tanggal teramati.
2. Filter hanya Tempo (tanpa filter lain) menunjukkan 3.642 artikel dan 1 portal.
3. Filter hanya rubrik ekonomi/bisnis (tanpa filter lain) menunjukkan 8.954 artikel.
4. Filter hanya rubrik tidak terpetakan menunjukkan 1.446 artikel.
5. Filter yang tidak menemukan artikel menampilkan pesan, bukan traceback.
6. Keempat tab, hover grafik, filter kata kunci, tautan sumber, dan unduhan CSV agregat berjalan.
7. Metrik model utama sesuai laporan: accuracy 86,89%, macro-F1 85,36%; tidak berubah saat filter diubah.
8. Secara opsional, uji viewport sempit di browser; perhatikan sidebar, tab, grafik, dan tabel.
9. Commit/PR Phase 3A dan CI hijau sebelum melanjutkan deployment.

Cloud deployment, branch protection, cron keep-alive, pin dependensi final, verifikasi Docker, release dan video adalah tahap berikut; tidak ditandai selesai sebelum diuji.

## Penggunaan AI

ChatGPT membantu menyusun komponen Streamlit, visualisasi Plotly, narasi dinamis, pengujian, dan dokumentasi. Mahasiswa memeriksa hasil, menjalankan pengujian, memahami implementasi dan memverifikasi dashboard.
