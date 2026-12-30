# Phase 3B — Deployment dan CI/CD

## Konfigurasi yang dipakai

- GitHub: [alfitXX/tugas2-abd-2026](https://github.com/alfitXX/tugas2-abd-2026), branch `main`, entry point `app.py`.
- Dataset publik: [fitokhan/indonesian-news-analytics-124](https://huggingface.co/datasets/fitokhan/indonesian-news-analytics-124).
- CI dan Dockerfile: Python 3.12. Pilih Python 3.12 pada Streamlit Community Cloud agar konsisten.
- Dependensi di `requirements.txt` dikunci ke delapan versi yang digunakan saat pengujian Phase 3A di Windows; kompatibilitas Linux diverifikasi oleh CI PR Phase 3B.
- Dockerfile template dipertahankan. `.dockerignore` memblokir raw CSV, Parquet lokal, model lokal, virtualenv dan rahasia agar tidak ikut ke build context/image.
- Tidak perlu mengisi `HF_TOKEN` pada Streamlit Secrets: dashboard memakai dua Parquet publik via `hf://`.

## Percobaan lokal sebelum commit

```powershell
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q
```

Stop dan perbaiki jika ada error dependensi atau test gagal.

## Proteksi main

Mengikuti tutorial resmi tugas, aktifkan rule untuk `main` pada Settings → Branches atau Rulesets:

- require pull request sebelum merge;
- require status check `validate` (GitHub Actions: Lint and App Validation);
- require branch up to date;
- jangan izinkan bypass/review palsu.

Pengerjaan individu: tidak mewajibkan approval dari anggota lain karena hanya ada satu anggota. PR sendiri tetap dibuka dan diuji oleh CI sebelum merge. Ketentuan review kelompok dijelaskan secara jujur, tidak membuat reviewer fiktif. Verifikasi proteksi di pengaturan GitHub.

## Deploy publik

1. Pastikan PR Phase 3B telah merged dan CI pada `main` berhasil.
2. Buka [Streamlit Community Cloud](https://share.streamlit.io/); hubungkan akun GitHub.
3. Create app → pilih aplikasi yang sudah ada di GitHub.
4. Repository `alfitXX/tugas2-abd-2026`; branch `main`; main file path `app.py`.
5. Subdomain yang telah dibuat: `indonesian-news-analytics-124`.
6. Advanced settings: Python 3.12, Secrets kosong.
7. Deploy dan tunggu aplikasi siap. Buka URL publik (juga melalui incognito atau perangkat lain).
8. Verifikasi KPI tanpa filter: 32.735 artikel, 7 portal, 41 hari teramati, rata-rata panjang sekitar 328,2 kata. Gunakan filter Tempo, rubrik ekonomi/bisnis, kata kunci, keempat tab, dan unduh agregat.
9. URL publik terverifikasi: [indonesian-news-analytics-124.streamlit.app](https://indonesian-news-analytics-124.streamlit.app/).

## Keep-alive

Workflow dosen `.github/workflows/jaga_app_aktif.yml` tetap memakai jadwal tiap enam jam UTC dan manual dispatch. Skrip `.github/scripts/bangunkan_app.py` disesuaikan untuk menguji judul dan KPI awal 32.735 artikel sebelum menyatakan aplikasi siap. Angka tersebut merujuk snapshot dataset project; bila dataset berganti, perbarui konstanta setelah audit.

Setelah URL live terverifikasi, di GitHub Settings → Secrets and variables → Actions → Variables, buat `STREAMLIT_URL` dengan URL yang sebenarnya (bukan rahasia). Aktifkan workflow terjadwal bila belum aktif. Jalankan manual dan periksa log.

```powershell
gh workflow list
gh workflow enable jaga_app_aktif.yml
gh workflow run jaga_app_aktif.yml --ref main
gh run list --workflow jaga_app_aktif.yml --limit 3
```

Jika gagal, cek log, artifact screenshot, dan log Streamlit. Keep-alive tidak menjamin layanan selalu tersedia; jadwal dapat tertunda dan aplikasi dapat gagal karena masalah jaringan atau resource.

## Docker

Bila Docker Desktop/Engine tersedia dan berjalan:

```powershell
docker build -t dashboard-news-124 .
docker run --rm -p 8501:8501 dashboard-news-124
```

Akses localhost:8501; pastikan aplikasi membaca HF melalui default. Docker dipakai sebagai opsi reprodusibilitas lokal, bukan cara Streamlit Community Cloud membangun aplikasi. Build Docker 11/11 tahap berhasil, build context 189 KB. Container dijalankan dengan port host 8502 dan dashboard berhasil dibuka.

## Checklist dan rilis

- [x] Dependensi terkunci; 23 pengujian lulus pada laptop dan CI PR #5.
- [x] PR Phase 3B merged; branch protection aktif.
- [x] URL dashboard publik bisa diakses (dashboard dan KPI tampil; keep-alive manual berhasil).
- [ ] Filter, KPI, grafik, insight, dan eksplorasi berjalan pada deployment.
- [x] Repository variable dan keep-alive manual berhasil: [run 52720240919](https://github.com/alfitXX/tugas2-abd-2026/actions/runs/52720240919), 42 detik.
- [x] Link dashboard aktual dicatat di README.
- [x] Docker build/run diuji dan aplikasi berhasil dibuka secara lokal.
- [ ] Video presentasi 3–4 menit, README final, dan tag/release v1.0 (Final Release).

Dokumentasi resmi tugas tetap berada di [tutorial deploy](tutorial_deploy.md). Panduan ini mencatat konfigurasi dan bukti aktual; pemeriksaan manual seluruh tab publik serta video/rilis perlu diselesaikan pada finalisasi.
