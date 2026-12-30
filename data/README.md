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

Syarat ukuran data mentah >500 MB terpenuhi oleh file tersebut. Namun, nilai string embedding mengandung sekitar 635,51 MB payload (86,12% dari byte CSV), sehingga ukuran output Parquet yang benar-benar dipakai dashboard akan dilaporkan tersendiri pada Phase 2. Jika penilaian mensyaratkan ukuran olahan >500 MB, perlu konfirmasi dosen. Tidak menggelembungkan data atau menggandakan baris untuk memenuhi ukuran.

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

Fitur turunan yang direncanakan: `kategori` (rubrik portal berdasarkan domain/segmen URL yang terverifikasi), `panjang_kata` (token teks; null jika isi tidak tersedia), serta hasil pengolahan kata kunci dan klasifikasi offline. Kategori yang tidak dapat dipetakan diberi label tidak terpetakan, bukan diisi secara acak.

## 5. Output Phase 2 dan batas publikasi

- Raw CSV tetap lokal; output olahan Parquet ditargetkan pada `data/processed/berita.parquet` beserta tabel agregasi kata kunci dan hasil evaluasi.
- Pipeline DuckDB/Polars, ukuran Parquet, jumlah baris bersih, cakupan kategori, aturan null/duplikat, dan link Hugging Face olahan akan dicatat setelah benar-benar dihasilkan.
- Dataset publik meminimalkan kolom: metadata yang diperlukan, fitur turunan, tautan sumber, serta agregat; tidak menyertakan teks lengkap atau embedding. Periksa risiko data pribadi dan hak cipta sebelum publikasi.
- Jangan commit CSV/ZIP/Parquet atau file token. `data/profile_raw.json` hanya berisi statistik agregat dan hash, sehingga dapat dikomit.

**Status Phase 1:** sumber dan data mentah sudah diverifikasi. Konversi Parquet, klasifikasi, dan publikasi olahan belum dilaksanakan; semuanya merupakan deliverable Phase 2.
