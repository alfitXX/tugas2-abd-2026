Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

PENTING: Jangan pernah melakukan git commit atau git push file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui .gitignore.

Informasi Dataset Kelompok
Nama Dataset: Indonesian News Datasets (iqballx/indonesian_news_datasets, Hugging Face), berkas data.csv
Sumber Data: https://huggingface.co/datasets/iqballx/indonesian_news_datasets. Lisensi cc-by-nc-4.0 (non-komersial); hak cipta artikel milik portal berita asal.
Ukuran File Mentah: 738 MB (data.csv). Sebagian besar ukuran berasal dari kolom embedding. Ukuran Parquet hasil konversi: [isi setelah konversi, mis. hasil du -sh data/berita_parquet]
Jumlah Baris: ±32,7 ribu artikel (diperkirakan dari jumlah baris berkas di Excel). Nilai pasti: [isi setelah dihitung, lihat cara cek di bawah]
Format File: CSV (mentah) dan Parquet (hasil konversi, data/berita_parquet/berita.parquet)
Sumber berita: Tempo, CNN Indonesia, CNBC Indonesia, Okezone, Suara, Kumparan, JawaPos
Rentang tanggal: [isi setelah dihitung; diperkirakan Maret–April 2023]
Instruksi Pengunduhan & Penyiapan Data

Dari root repositori:

bash
pip install -r requirements.txt

# Unduh data.csv dari Hugging Face lalu ubah menjadi Parquet ringkas (tanpa kolom embedding)
python src/download_data.py

# Jika data.csv sudah diunduh manual ke data/raw/data.csv, lewati unduhan
python src/download_data.py --lewati-unduh

Jika unduhan otomatis gagal, unduh manual data.csv dari halaman Files and versions dataset di Hugging Face, simpan sebagai data/raw/data.csv, lalu jalankan perintah kedua. Jangan memakai data_with_nomic_embeddings.csv karena skemanya berbeda.

Cek jumlah baris, rentang tanggal, dan jumlah portal setelah konversi:

bash
python -c "import duckdb; print(duckdb.sql(\"SELECT COUNT(*), MIN(tanggal), MAX(tanggal), COUNT(DISTINCT sumber) FROM read_parquet('data/berita_parquet/berita.parquet')\").fetchall())"

Jangan membuka lalu menyimpan ulang data.csv dari Excel: teks panjang dan format tanggal dapat rusak.

Skema Struktur Kolom Data

Kolom pada Parquet hasil konversi (data/berita_parquet/berita.parquet):

Nama Kolom	Tipe Data	Deskripsi Makna Bisnis
id	Utf8	Pengenal unik artikel pada dataset asal
sumber	Utf8	Portal berita (mis. tempo, cnnindonesia, okezone)
judul	Utf8	Judul artikel
url	Utf8	Tautan ke artikel asli di portal
isi	Utf8	Teks lengkap artikel
ringkasan	Utf8	Ringkasan singkat artikel (dibuat otomatis dengan model bahasa)
tanggal	Datetime	Waktu publikasi artikel, dalam UTC
panjang_kata	Int64	Jumlah kata pada isi artikel

Kolom pada data.csv asal yang tidak dibawa ke Parquet: image, embedding, created_at, updated_at.