# GlowMatch — Rekomendasi Makeup (CBR + Fuzzy Logic)
UAS Kecerdasan Artifisial 2026 • Topik 04 Intelligent Retail Recommendation

## Cara menjalankan (lokal)
1. Pastikan Python 3.10+ terpasang.
2. Buka terminal di folder ini, lalu:
   ```
   python -m venv .venv
   .venv\Scripts\activate        (Windows)   |   source .venv/bin/activate   (Mac/Linux)
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```
3. Buka http://127.0.0.1:8000 di browser.

Data contoh sudah disertakan: **77 produk sintetis** (`data/products.json`) dan **120 kasus sintetis** (`data/cases.json`). Metadata asal data tersedia di `data/data_sources.json`; aplikasi saat ini memakai JSON lokal, bukan database server.
Untuk deploy, set `DATABASE_URL` (PostgreSQL/Neon) lalu jalankan `python seed_db.py`; tanpa variabel itu aplikasi tetap memakai JSON lokal.
Untuk membuat ulang data contoh: `python make_data.py`.

## Struktur
- `app/fuzzy.py`  fuzzifikasi + inferensi Sugeno
- `app/cbr.py`    Retrieve, Reuse, Revise, Retain + penyusun paket rutinitas
- `app/parser.py` ekstraksi atribut dari teks chat
- `app/main.py`   API FastAPI (juga melayani halaman web)
- `static/index.html` antarmuka web (Beranda, Rekomendasi, Bandingkan, Favorit, Metodologi, Katalog)
- `data/`         katalog produk dan basis kasus
- `eval/evaluate.py` evaluasi 80/20 baseline CBR vs hybrid (menghasilkan CSV/JSON/PNG)
- `RESPONSIBLE_AI.md` analisis Responsible AI dan cheat sheet sidang

## API singkat
- `POST /api/chat` {message, profil}  • `POST /api/recommend` {profil, mode: "hybrid"|"cbr"}
- `GET /api/catalog` • `POST /api/feedback` (Retain, butuh consent) • `GET /api/method`
- `mode: "cbr"` = baseline tanpa fuzzy, untuk perbandingan di Tugas 04.

## Catatan penting
- Produk, merek, dan harga di katalog adalah **data contoh (fiktif)**.
- 120 kasus awal bersifat **sintetis**. Ganti/tambahkan dengan data kuesioner asli kelompok
  (format sama seperti `data/cases.json`) agar evaluasi di Tugas 04 bermakna.
- Verifikasi cepat: `.venv\Scripts\python eval\evaluate.py`, lalu `uvicorn app.main:app --reload` dan buka `/api/health`.
