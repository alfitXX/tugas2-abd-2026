---
license: cc-by-nc-4.0
language:
- id
tags:
- news
- indonesia
- analytics
- academic
configs:
- config_name: articles
  data_files:
  - split: train
    path: data/berita.parquet
  default: true
- config_name: keywords
  data_files:
  - split: train
    path: data/kata_kunci.parquet
---

# Indonesian News Analytics — Olahan Tugas 2 Analisis Big Data

Dataset metadata dan fitur turunan untuk **Dashboard Analitik Berita Online Indonesia**, proyek akademik oleh Rizqullah Zuhayr Alfito Khan (@alfitXX).

## Sumber, atribusi, dan perubahan

- Dataset asli: [iqballx/indonesian_news_datasets](https://huggingface.co/datasets/iqballx/indonesian_news_datasets).
- File sumber: [data.csv](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/blob/main/data.csv) (737.915.204 byte).
- DOI sumber: [10.57967/hf/9024](https://doi.org/10.57967/hf/9024).
- SHA-256 sumber: `cdde95f6de7c2f6a2af5d52df532f934f5ddb7381a59b3d1f99e7a475deadcbb`.
- Implementasi dan dokumentasi: [alfitXX/tugas2-abd-2026](https://github.com/alfitXX/tugas2-abd-2026).
- Perubahan: penyaringan kolom, validasi metadata, konversi cap waktu ke UTC, pemetaan rubrik dari URL, penghitungan panjang artikel, ekstraksi kosakata tematik offline, dan konversi Parquet ZSTD menggunakan DuckDB/Polars.

Lisensi yang dicantumkan dataset sumber adalah CC BY-NC 4.0. Olahan dibuat untuk tujuan akademik/nonkomersial dengan atribusi sumber. Hak cipta artikel tetap pada pemegang hak masing-masing. Tidak ada teks lengkap, judul artikel, ringkasan, embedding, model, atau vocabulary model yang dipublikasikan.

## Konfigurasi

| Konfigurasi | File | Baris | Ukuran |
|-------------|------|------:|-------:|
| articles | `data/berita.parquet` | 32.735 | 1.487.226 byte |
| keywords | `data/kata_kunci.parquet` | 67.152 | 167.733 byte |

Dua konfigurasi memiliki skema berbeda. Split bernama `train` adalah nama split penyimpanan dataset viewer, **bukan** pemisahan data latih/uji eksperimen klasifikasi. Pemisahan eksperimen dikerjakan offline dengan laporan evaluasi terpisah.

### articles

- `id`: pengenal unik asli.
- `sumber`: portal berita.
- `tanggal`: waktu publikasi yang dikonversi menjadi UTC; cap waktu disimpan tanpa offset.
- `kategori`: rubric/kanal berdasarkan aturan URL, merupakan label lemah.
- `url`: tautan publik sumber asli untuk atribusi.
- `panjang_kata`: jumlah token huruf/angka pada isi artikel; NULL apabila isi kosong.
- `memiliki_isi`: indikator tersedia/tidaknya isi teks.

### keywords

- `id`: pengenal artikel untuk join dengan konfigurasi articles.
- `kata_kunci`: anggota kosakata tematik yang ditetapkan sebelum pemrosesan.
- Pasangan ID–kata kunci unik; angka hitungan adalah jumlah dokumen yang memuat kata, bukan total pengulangan token.

## Cakupan dan keterbatasan

- Tujuh portal: Kumparan, Okezone, CNBC Indonesia, Suara, CNN Indonesia, Tempo, JawaPos.
- Waktu publikasi 10 Agustus 2018–11 April 2023 (41 tanggal UTC teramati; tidak kontinu).
- 441 artikel tidak memiliki isi; metadata dipertahankan dan panjang kata NULL.
- Rubrik yang tidak dapat dipetakan diberi label `tidak_terpetakan` (1.446 artikel); kategori bukan anotasi manual isi berita.
- Dataset bukan sensus pemberitaan Indonesia, tidak boleh dianggap representatif semua media atau digunakan untuk profiling individu.
- URL sumber memungkinkan akses ke halaman asli dan dapat memuat pengenal yang sudah publik; jangan digunakan untuk mengumpulkan data pribadi tambahan. Tidak mempublikasikan teks artikel atau embedding.

Ukuran dataset olahan lebih kecil dari raw karena embedding dan teks lengkap tidak dipublikasikan; file tidak digandakan atau ditambah baris untuk memenuhi ukuran.
