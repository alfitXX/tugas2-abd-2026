# Panduan video presentasi — Dashboard Analitik Berita Online Indonesia

**Target durasi: 3 menit 40 detik (3–4 menit).**  
Penyaji tunggal: Rizqullah Zuhayr Alfito Khan — 202310370311124, memegang tiga peran. Gunakan screen recording dan overlay kamera agar wajah terlihat dan suara sendiri terdengar. Demo wajib dari Streamlit Cloud, bukan localhost.

## Siapkan sebelum rekam

- Website: https://indonesian-news-analytics-124.streamlit.app/
- GitHub: https://github.com/alfitXX/tugas2-abd-2026
- Dataset mentah: https://huggingface.co/datasets/iqballx/indonesian_news_datasets
- Dataset olahan: https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124
- Pipeline: https://github.com/alfitXX/tugas2-abd-2026/blob/main/src/download_data.py
- Query: https://github.com/alfitXX/tugas2-abd-2026/blob/main/src/queries.py
- Evaluasi: https://github.com/alfitXX/tugas2-abd-2026/blob/main/data/model_metrics.json
- PR #5 & CI: https://github.com/alfitXX/tugas2-abd-2026/pull/5
- Keep-alive: https://github.com/alfitXX/tugas2-abd-2026/actions/runs/52720240919
- Branch protection: buka Settings → Branches (jangan menampilkan token/secrets).
- Rilis: siapkan draft v1.0 sebelum merekam. Sebut sebagai draft selama belum dipublikasikan; rilis dipublikasikan setelah tautan video dimasukkan dan final PR merged.

## 0:00–0:20 | Pembuka

**Tampilan:** judul dashboard Cloud, wajah dan identitas jelas.

> Assalamualaikum, saya Rizqullah Zuhayr Alfito Khan, NIM 202310370311124. Pada Tugas 2 Analisis Big Data saya membuat Dashboard Analitik Berita Online Indonesia untuk membandingkan pola pemberitaan tujuh portal. Dataset sumber berisi 32.735 artikel dengan ukuran CSV sekitar 738 megabyte.

## 0:20–1:00 | Data Backend — pipeline dan model

**Tampilan:** buka diagram arsitektur, dataset HF, tunjukkan bagian query berparameter dan hasil evaluasi.

> CSV asli saya validasi menggunakan SHA-256, kemudian DuckDB membaca kolom diperlukan dan membersihkan metadata dengan staging di disk. Embedding yang tidak diperlukan dibuang. Polars mengaudit hasil Parquet. Saya mempublikasikan metadata dan indeks kata kunci ke Hugging Face, bukan teks lengkapnya. Dashboard membaca Parquet melalui URI hf dan kueri berparameter. Untuk analitik lanjutan, saya memakai TF-IDF dan Logistic Regression untuk dua rubrik berita. Dari 28.302 judul layak, data latih 22.641 dan uji 5.661. Accuracy mencapai 86,89 persen dan macro-F1 85,36 persen, dibandingkan baseline mayoritas 40,69 persen.

## 1:00–2:30 | Aplikasi Frontend — demo interaktif

**Tampilan:** selalu gunakan URL *.streamlit.app.

1. Halaman pertama tanpa filter → tunjukkan empat KPI.
2. Buka Portal & rubrik → tunjukkan bar portal dan donut kategori.
3. Pilih hanya Tempo → KPI menjadi 3.642 artikel dan 1 portal. Kosongkan kembali pilihan Tempo.
4. Pilih kata kunci atau rubrik, lalu hapus filter kembali.
5. Buka tab Kata kunci & model → tampilkan grafik kata kunci dan confusion matrix.
6. Buka Eksplorasi → tunjukkan metadata, tautan sumber, dan unduhan agregat.

> Ini dashboard yang sudah live di Streamlit Community Cloud. Pada kondisi awal, terdapat 32.735 artikel, tujuh portal, 41 tanggal teramati, dan rata-rata panjang artikel 328,2 kata. Grafik waktu menunjukkan bahwa data tidak tersedia secara kontinu; sebagian besar terkumpul pada Maret hingga April 2023. Pada grafik portal, Kumparan menyumbang 8.579 artikel atau sekitar 26 persen korpus, sedangkan JawaPos hanya 1.015 artikel. Artinya komposisi sampel tidak merata, bukan berarti portal terbesar paling populer. Pada komposisi rubrik, nasional dan umum mendominasi sebanyak 19.540 artikel atau sekitar 60 persen. Rubrik ini berdasarkan URL sumber, bukan penilaian manual isi berita. Saya bisa menyaring satu portal, contohnya Tempo; jumlah artikel langsung berubah menjadi 3.642 dan grafik ikut menyesuaikan. Filter lainnya adalah rubrik, tanggal serta kata kunci. Pada bagian kata kunci, hitungan menunjukkan banyaknya dokumen yang mengandung istilah. Evaluasi model tetap karena dilatih offline. Tab eksplorasi menyediakan metadata dan tautan ke berita asli tanpa memuat isi penuh artikel.

## 2:30–3:10 | Repo & Deploy Maintainer

**Tampilan:** PR #5 dan CI hijau, rule main, Actions keep-alive, draft release v1.0.

> Untuk pengelolaan repositori, saya membuat branch fitur dan lima pull request yang sudah di-merge secara bertahap. Setiap perubahan diuji GitHub Actions; sebanyak 23 pengujian lokal lulus dan CI terakhir hijau. Branch main diproteksi dengan status check validate wajib. Setelah merge, Streamlit Cloud mengambil perubahan dari main. Saya juga menguji Docker dan workflow keep-alive setiap enam jam; pengujian manual berhasil. Rilis v1.0 saya siapkan sebagai draft dan akan dipublikasikan setelah tautan video tercatat di README.

## 3:10–3:40 | Etika, keterbatasan, penutup

**Tampilan:** bagian Etika Data dan UU PDP di README, lalu kembali dashboard Cloud dan wajah.

> Dataset berita publik dapat mengandung data pribadi, sehingga mengacu pada tujuan perlindungan UU PDP, saya tidak mempublikasikan ulang isi, judul lengkap, atau embedding dan mengutamakan agregasi serta metadata minimum. Data ini bersifat historis, tidak mewakili seluruh media Indonesia, dan kategori berdasarkan rubrik URL. Kesimpulannya, dashboard memudahkan eksplorasi data secara efisien. Terima kasih. Wassalamualaikum.

## Setelah rekam

- Pastikan durasi 3–4 menit, audio jelas, seluruh lima segmen ditampilkan, wajah dan suara sendiri terlihat/terdengar.
- Upload ke YouTube (unlisted boleh) atau Drive dengan akses siapa saja melalui tautan. Uji di incognito.
- Masukkan link aktual di README lalu commit, push, PR, tunggu CI, merge.
- Publikasikan draft release v1.0 menargetkan main final (termasuk tautan video).
- Jangan menampilkan token, data mentah, file model/vocabulary, atau akun rahasia.
- Tidak mengarang review anggota lain: pengerjaan ini individu dengan proteksi CI serta PR wajib.
