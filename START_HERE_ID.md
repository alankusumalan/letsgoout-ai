# MULAI DI SINI — LetsGoOut AI 1.0 (dari v0.4 langsung)

**Tidak perlu instal v0.5–v0.9.** ZIP ini sudah mencakup semua file v1.0.

## A. Update GitHub satu kali

1. Cadangkan repository dan database sebelumnya jika ada (khususnya `letsgoout_demo.db`).
2. Ekstrak `letsgoout-ai-v10-direct-upgrade.zip`.
3. Buka folder kerja repository GitHub `letsgoout-ai` di komputermu.
4. Salin **SEMUA ISI** folder hasil ekstraksi ke **folder utama** `letsgoout-ai`; izinkan **Replace existing files**. Jangan membuat folder bersarang `letsgoout-ai/letsgoout-ai`.
5. Gunakan Git Bash / terminal dari direktori repository:

```bash
git add -A
git commit -m "Release LetsGoOut AI v1.0 - portfolio edition"
git push origin main
```

Alternatif GitHub web: update file lama memakai ikon pensil dengan menimpa seluruh isi file, lalu tambahkan file baru dengan **Add file → Create new file** memakai nama/path yang sama persis seperti isi ZIP.

## B. File penting yang **ditimpa** dari v0.4

- `streamlit_app.py`
- `backend/app.py`
- `backend/db.py`
- `Dockerfile.api`
- `compose.yaml`
- `README.md`
- `API_REFERENCE.md`
- `PORTFOLIO_CASE_STUDY.md`
- `DEMO_SCRIPT_EN.md`
- `.github/workflows/ci.yml`
- `.env.example`
- `requirements-api.txt` dan semua file dependensi lain yang ada di ZIP
- `tests/test_backend_api.py`, `tests/test_postgres_integration.py`

## C. File penting yang **baru** dibanding v0.4

- `knowledge_base.py`
- `knowledge/guides.json`
- `backend/telemetry.py`
- `migrations/env.py`
- `migrations/versions/0001_inventory_audit.py`
- `migrations/versions/0002_stock_requests.py`
- `alembic.ini`
- `tests/test_api_v10.py`
- `tests/test_knowledge_base.py`
- `tests/test_knowledge_evaluation.py`
- `tests/test_migrations.py`
- `scripts/evaluate_knowledge.py`
- `ARCHITECTURE.md`, `SECURITY.md`, `EVALUATION_NOTES.md`

File lama yang tidak berubah tetap ada di paket. **Saran: unggah seluruh paket sekaligus** agar tidak ada file yang tertinggal. Jangan menyalin `.env` milikmu ke GitHub.

## D. Jalankan aplikasi tanpa backend dulu (paling mudah)

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Ini membuka **offline catalog demo** berbahasa Inggris. Tidak perlu API key jika hanya ingin melihat katalog, outfit dan rekomendasi Python. Rahasia Groq tidak perlu dimasukkan untuk demo offline.

## E. Uji FastAPI dan database (tahap berikutnya)

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m alembic upgrade head
```

Sebelum menjalankan API, atur tiga environment variable kunci **berbeda**:

- `LETSGOOUT_API_KEY` (pelanggan)
- `LETSGOOUT_OPERATOR_API_KEY` (petugas)
- `LETSGOOUT_ADMIN_API_KEY` (admin)

Jangan masukkan operator/admin key ke Streamlit Secrets. Kemudian:

```bash
python -m uvicorn backend.app:app --reload
```

Buka `http://127.0.0.1:8000/docs` untuk menguji API. **Jika menggunakan database v0.4, backup dahulu, lalu jalankan Alembic menggunakan DATABASE_URL yang sama seperti server API.**

## F. Uji GitHub Actions

Buka tab Actions setelah push. Pastikan **workflow hijau** dan unduh laporan evaluasi. Tes PostgreSQL baru bisa dinilai setelah workflow ini berjalan di GitHub.

## G. Batasan penting

Proyek ini **portfolio-ready demonstration**, bukan layanan komersial produksi. Produk/stock/harga fiktif, login berbasis shared API key demo, metode pengetahuan TF-IDF leksikal, bukan model semantic embedding, dan tidak ada transaksi. Tidak ada jaminan mendapat pekerjaan dari versi angka saja.
