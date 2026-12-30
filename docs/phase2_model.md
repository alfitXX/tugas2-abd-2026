# Phase 2B — Klasifikasi Rubrik Berita dan Publikasi Dataset

## Tujuan dan ruang lingkup

Mengklasifikasikan judul berita ke dua rubrik yang memiliki sinyal URL paling jelas: `ekonomi_bisnis` dan `nasional_umum`. Target merupakan label lemah rubrik sumber, bukan penilaian manual mengenai topik, kebenaran berita atau sentimen.

## Tahapan eksperimen

1. Baca hanya ID, portal, kategori, dan judul dari Parquet teks **lokal** yang dihasilkan Phase 2A. ID, portal, dan kategori digunakan untuk audit/split atau target, bukan sebagai fitur teks.
2. Pilih dua kelas target. Judul dinormalisasi ke Unicode NFKC dan huruf kecil, URL serta penanda outlet eksplisit dihapus, digit diseragamkan, dan tanda baca/spasi dikanonisasi.
3. Judul kanonis dengan kelas sama dideduplikasi secara deterministik. Jika judul kanonis yang sama memiliki label berbeda, seluruh grup dikeluarkan dari eksperimen karena labelnya ambigu. Judul kosong juga dikeluarkan. Tidak menggunakan SMOTE atau menambah baris tiruan.
4. Split stratified 80% latih / 20% uji (seed 42) sesudah deduplikasi. Periksa overlap judul kanonis = 0.
5. TF-IDF sparse unigram dan bigram (`max_features=20000`, `min_df=2`, `sublinear_tf=True`), di-fit hanya pada data latih. Logistic Regression (`solver=liblinear`, `C=1.0`, `class_weight=balanced`, `max_iter=1000`).
6. Evaluasi model dan DummyClassifier kelas mayoritas pada test yang sama: accuracy, precision, recall, F1 tiap kelas, macro-F1, confusion matrix. Tidak ada pemilihan hyperparameter berdasarkan test.
7. Evaluasi tambahan: latih model terpisah memakai portal selain CNN Indonesia; uji dengan judul CNN Indonesia yang tersisa setelah deduplikasi, jika kedua kelas tersedia. Model ini tidak menggunakan portal sebagai fitur. Hasilnya menguji generalisasi pada satu portal yang ditahan, bukan keseluruhan portal baru.

Model berbasis judul dipilih agar teks lengkap tidak diperlukan saat melatih TF-IDF dan agar artikel dengan isi kosong tidak otomatis dikeluarkan jika judul masih tersedia. Deduplikasi tidak menjamin seluruh paraphrase atau kemiripan isi sudah hilang. Tidak ada evaluasi dengan anotasi manusia, sehingga interpretasi model terbatas pada kesesuaian dengan rubrik URL.

## Menjalankan

Pastikan Phase 2A sudah menghasilkan `data/processed/berita_teks_lokal.parquet` dan `data/profile_processed.json`.

```powershell
python -m pytest -q
python src/train_model.py
Get-Content data/model_metrics.json
```

Output:

- `data/model_metrics.json`: ringkasan agregat persiapan data, split, baseline, model, matriks kebingungan, holdout portal, versi library, dan keterbatasan. **Boleh di-commit setelah berhasil dijalankan.**
- `data/processed/model_rubrik_lokal.joblib`: model TF-IDF/LogReg yang dilatih pada split utama. **Hanya disimpan lokal**, tidak diunggah karena vocabulary berasal dari judul artikel.

## Pemeriksaan referensi independen

Eksperimen pembanding telah dilakukan dari proyeksi ID, portal, judul, dan dua kategori yang dibangun langsung dari CSV asli, menggunakan metode di atas dan scikit-learn 1.8.0. Proyeksi ini hanya untuk memeriksa reproduksibilitas; eksperimen resmi project harus dijalankan lagi dari Parquet lokal yang dihasilkan Phase 2A.

| Metrik pembanding | Nilai |
|-------------------|------:|
| Baris dua kategori sebelum deduplikasi | 28.494 |
| Baris dibuang karena konflik label pada judul kanonis | 57 |
| Baris duplikat dengan label sama yang dibuang | 135 |
| Baris layak eksperimen | 28.302 |
| Data latih | 22.641 |
| Data uji | 5.661 |
| Accuracy model | 86,93% |
| Macro-F1 model | 85,39% |
| Accuracy baseline mayoritas | 68,59% |
| Macro-F1 baseline mayoritas | 40,69% |
| Accuracy holdout CNN Indonesia terpisah | 90,96% |
| Macro-F1 holdout CNN Indonesia terpisah | 88,36% |

Hasil aktual project dapat sedikit berbeda karena versi library, dan harus dibaca dari `data/model_metrics.json` hasil eksekusi pengguna. Tidak mengkomit nilai pembanding sebagai hasil resmi pipeline.

## Hasil aktual dari eksperimen project

| Metrik | Hasil |
|---|---:|
| Baris layak setelah deduplikasi | 28.302 |
| Train | 22.641 |
| Test | 5.661 |
| Accuracy | 86,89% |
| Macro-F1 | 85,36% |
| Macro-F1 baseline mayoritas | 40,69% |
| Accuracy holdout CNN Indonesia | 91,07% |
| Macro-F1 holdout CNN Indonesia | 88,51% |

Hasil resmi di [data/model_metrics.json](../data/model_metrics.json), bukan angka eksperimen referensi. Dua Parquet publik berhasil dibaca menggunakan DuckDB: 32.735 artikel dan 67.152 pasangan kata kunci. Model disimpan lokal dan tidak dilatih ulang pada dashboard.

## Publikasi Hugging Face Datasets

Hanya dua file publik dari Phase 2A yang diunggah. Teks lokal dan model tetap privat. Jalankan:

```powershell
python src/prepare_hf_dataset.py
Get-ChildItem data/processed/hf_publish -Recurse -File
```

Folder staging wajib hanya memuat `README.md`, `data/berita.parquet`, dan `data/kata_kunci.parquet`. Dataset card memakai dua konfigurasi karena skema file berbeda. Jangan unggah folder processed utuh.

Setelah membuat akun dan verifikasi email di Hugging Face, instal CLI di virtual environment dan login dengan token akses tulis yang disimpan lokal. Token tidak boleh diketik ke file kode, commit, atau dikirim ke chat.

```powershell
python -m pip install --upgrade huggingface_hub
hf auth login
hf auth whoami
```

Setelah mengetahui username sendiri, gunakan ID dataset `fitokhan/indonesian-news-analytics-124` (ID repo milik project). Unggah hanya folder staging:

```powershell
hf upload fitokhan/indonesian-news-analytics-124 data/processed/hf_publish . --repo-type dataset --commit-message "Publish derived news metadata and keyword index"
```

CLI dapat membuat repo jika belum ada; pastikan dataset dimaksudkan untuk akses publik penilaian dan periksa halaman serta skema file setelah upload. Dataset card memuat sumber, lisensi, perubahan, batasan, dan konfigurasi viewer. URL publik yang telah terverifikasi: [fitokhan/indonesian-news-analytics-124](https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124).

## Checklist akhir Phase 2

- [x] Train dan test model pada data olahan lokal; tidak ada overlap judul kanonis.
- [x] Catat hasil aktual beserta versi dan baseline.
- [x] Semua test lokal dan CI lulus.
- [x] Dataset olahan di Hugging Face dapat diakses dan dua file publik sesuai whitelist.
- [x] Link dataset olahan di README dan data/README.md.
- [x] Commit agregat evaluasi, dokumentasi, skrip dan test; tanpa raw/Parquet/model/token.
- [x] Push branch dan merge Pull Request Phase 2B.
