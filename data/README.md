# Panduan Dataset — Dashboard Analitik Berita Online Indonesia

## 1. Identitas dan sumber dataset

| Parameter | Hasil verifikasi |
|-----------|-----------------|
| Nama dataset | Indonesian News Datasets |
| Sumber resmi | [iqballx/indonesian_news_datasets](https://huggingface.co/datasets/iqballx/indonesian_news_datasets) |
| File yang digunakan | [data.csv](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/blob/main/data.csv) |
| DOI | [10.57967/hf/9024](https://doi.org/10.57967/hf/9024) |
| Lisensi yang dicantumkan sumber | CC BY-NC 4.0 (non-komersial); hak cipta artikel tetap pada pemegang hak masing-masing |
| Ukuran CSV mentah | 737.915.204 byte (737,92 MB desimal, sekitar 703,73 MiB) |
| Jumlah artikel mentah | 32.735 |
| Jumlah kolom | 11 |
| Rentang publikasi (UTC) | 10 Agustus 2018 05:11:58 – 11 April 2023 20:13:25 |
| Hari publikasi teramati (UTC) | 41 hari, tidak kontinu |
| Jumlah portal | 7 |
| SHA-256 CSV | `cdde95f6de7c2f6a2af5d52df532f934f5ddb7381a59b3d1f99e7a475deadcbb` |

Hash CSV yang diperiksa sama dengan hash pada halaman file sumber. Hasil audit yang dapat direproduksi tersimpan pada [profile_raw.json](profile_raw.json).

Syarat ukuran data mentah >500 MB terpenuhi oleh file tersebut. Namun, nilai string embedding mengandung sekitar 635,51 MB payload (86,12% dari byte CSV), sehingga ukuran output Parquet yang benar-benar dipakai dashboard adalah 1.654.959 byte (1,65 MB). Jika penilaian mensyaratkan ukuran olahan >500 MB, perlu konfirmasi dosen. Tidak menggelembungkan data atau menggandakan baris untuk memenuhi ukuran.

## 2. Distribusi sumber dan kualitas data mentah

| Portal | Artikel |
|--------|--------:|
| Kumparan | 8.579 |
| Okezone | 7.066 |
| CNBC Indonesia | 4.691 |
| Suara | 4.004 |
| CNN Indonesia | 3.738 |
| Tempo | 3.642 |
| JawaPos | 1.015 |
| **Total** | **32.735** |

- Seluruh 32.735 ID dan URL tidak kosong dan unik dalam file yang diaudit.
- Tidak ada tanggal yang gagal diparsing atau baris CSV yang jumlah kolomnya tidak sesuai.
- Isian kosong/whitespace: `content` 441, `image` 160, `summary` 10; kolom lain tidak memiliki isian kosong.
- Tidak adanya duplikat ID/URL tidak membuktikan tidak adanya judul, isi, atau artikel yang mirip antarsumber; pemeriksaan tambahan direncanakan pada Phase 2.
- Distribusi bulan UTC: Agustus 2018 = 1, Maret 2023 = 21.223, April 2023 = 11.511. Satu artikel tahun 2018 dipertahankan sebagai observasi asli dan akan diperiksa pada Phase 2; 32.734 artikel lainnya terbit pada Maret–April 2023.
- Hanya 41 tanggal UTC teramati; tanggal yang tidak teramati tidak boleh langsung dianggap nol artikel. Dataset tidak mewakili keseluruhan pemberitaan Indonesia.

## 3. Pengunduhan dan audit Phase 1

Simpan CSV asli di `data/raw/data.csv`. Bila sudah punya ZIP yang memuat `data.csv`, ekstrak terlebih dahulu atau gunakan ZIP langsung untuk audit. Jangan membuka dan menyimpan ulang CSV melalui Excel karena kolom teks multibaris dan embedding bisa berubah.

Jika belum memiliki CSV, unduh secara manual dari tautan file resmi atau jalankan dari root repository (Windows PowerShell):

```powershell
New-Item -ItemType Directory -Force data/raw
curl.exe -L -o data/raw/data.csv "https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv"
```

Audit memakai Python standar dan membaca baris secara streaming, tanpa Pandas dan tanpa memuat seluruh teks/embedding ke memori:

```powershell
python src/profile_data.py --input data/raw/data.csv --output data/profile_raw.json
```

Alternatif jika ZIP ditempatkan di `data/raw/data.zip`:

```powershell
python src/profile_data.py --input data/raw/data.zip --output data/profile_raw.json
```

Jangan gunakan `data_with_nomic_embeddings.csv`: skema berbeda dan audit ini dibuat khusus untuk `data.csv`.

## 4. Skema data mentah dan rencana pengolahan

| Kolom asli | Makna | Rencana Phase 2 |
|------------|-------|-----------------|
| id | Pengenal artikel | `id`, kunci unik |
| source | Portal berita | `sumber`, normalisasi |
| title | Judul artikel | Judul untuk pencarian terbatas, setelah pemeriksaan risiko |
| image | URL gambar | Tidak dipakai |
| url | Tautan sumber | `url`, atribut dan ekstraksi metadata kategori |
| content | Teks berita | Diproses offline; teks lengkap tidak dipublikasikan |
| date | Waktu publikasi | `tanggal`, tipe timestamp UTC |
| embedding | Vektor numerik | Dibuang pada konversi |
| created_at | Waktu pencatatan | Tidak dipakai |
| updated_at | Waktu perubahan | Tidak dipakai |
| summary | Ringkasan dari sumber | Opsional pada analisis lokal; bukan keluaran redaksi yang telah diverifikasi |

Fitur turunan yang dihasilkan: `kategori` (rubrik portal berdasarkan domain/segmen URL yang terverifikasi), `panjang_kata` (token teks; null jika isi tidak tersedia), serta hasil pengolahan kata kunci dan klasifikasi offline. Kategori yang tidak dapat dipetakan diberi label tidak terpetakan, bukan diisi secara acak.


## 5. Pipeline Phase 2A

Setelah CSV berada di `data/raw/data.csv`, jalankan:

```powershell
python src/download_data.py --lewati-unduh
```

Jika belum diekstrak dan ZIP berada di `data/raw/data.zip`:

```powershell
python src/download_data.py --raw-zip data/raw/data.zip
```

Skrip memeriksa SHA-256 file sumber, membaca CSV dengan DuckDB, hanya memilih kolom yang diperlukan, membersihkan metadata, menangani ID/URL duplikat, mengekstrak rubrik URL, menghitung panjang kata dan frekuensi dokumen kata kunci, lalu menulis Parquet terkompresi. Polars lazy scan menghitung audit hasil olahan tanpa membaca teks lokal.

| Output | Peruntukan |
|--------|------------|
| `data/processed/berita.parquet` | Metadata artikel dan fitur turunan; dataset publik di Hugging Face |
| `data/processed/kata_kunci.parquet` | Pasangan ID dan kata kunci tematik, unik per artikel; dataset publik di Hugging Face |
| `data/processed/berita_teks_lokal.parquet` | Judul dan isi untuk analisis/model lokal; **dilarang dipublikasikan** |
| `data/profile_processed.json` | Ringkasan audit dan ukuran output setelah pipeline berhasil; boleh di-commit |

### Skema Parquet publik

| Kolom | Tipe | Makna |
|-------|------|-------|
| id | String | ID unik artikel |
| sumber | String | Portal berita |
| tanggal | Timestamp (UTC, tanpa offset tersimpan) | Cap waktu yang sudah dikonversi ke UTC |
| kategori | String | Rubrik sumber hasil mapping URL |
| url | String | Tautan ke artikel asli |
| panjang_kata | Int | Jumlah token huruf/angka pada isi; NULL jika isi kosong |
| memiliki_isi | Boolean | Ketersediaan isi artikel |

`kata_kunci.parquet` memiliki dua kolom: `id` dan `kata_kunci`. Satu artikel hanya dihitung sekali untuk satu kata kunci; kosakata tematik didefinisikan di skrip. Data tidak berisi teks artikel bebas.

Pemetaan kategori, penanganan kualitas data, dan API kueri dijelaskan di [dokumen pipeline](../docs/phase2_pipeline.md).

**Status:** Pipeline, pelatihan model, publikasi Hugging Face, pembacaan DuckDB dan deployment sudah terverifikasi. Jangan commit file CSV, ZIP, Parquet, database sementara, atau token.

## 6. Phase 2B: pelatihan model dan publikasi

Pelatihan klasifikasi rubrik berjalan offline memakai hanya judul dari Parquet teks lokal. Jalankan `python src/train_model.py`; hasil agregat berada di `data/model_metrics.json`, model disimpan lokal dan tidak dipublikasikan. Metode dan pembanding dijelaskan di [Phase 2B](../docs/phase2_model.md).

Paket publik dibuat memakai `python src/prepare_hf_dataset.py`. Hanya file `data/berita.parquet`, `data/kata_kunci.parquet`, dan dataset card yang boleh diunggah dari folder `data/processed/hf_publish`. Dataset card sumber ada di [docs/hf_dataset_card.md](../docs/hf_dataset_card.md).

Dataset yang dipublikasikan: [fitokhan/indonesian-news-analytics-124](https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124). Pembacaan DuckDB via hf:// telah diverifikasi pada laptop dan deployment.

## 7. Audit output aktual

| Berkas | Baris / unit | Ukuran (byte) | Akses |
|---|---:|---:|---|
| berita.parquet | 32.735 artikel | 1.487.226 | Publik |
| kata_kunci.parquet | 67.152 pasangan artikel–kata kunci | 167.733 | Publik |
| berita_teks_lokal.parquet | 32.735 artikel | 24.639.508 | Lokal saja |

Jumlah baris input dan metadata bersih sama (32.735); tidak ada metadata invalid atau duplikat ID/URL yang dibuang. 441 artikel tidak memiliki isi terukur dan dipertahankan pada metadata dengan panjang kata NULL. Pemetaan rubrik menghasilkan 1.446 label tidak terpetakan. Lihat [profile_processed.json](profile_processed.json) dan [model_metrics.json](model_metrics.json).

Dashboard live: [indonesian-news-analytics-124.streamlit.app](https://indonesian-news-analytics-124.streamlit.app/).
