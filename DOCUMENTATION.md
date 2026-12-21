# Dokumentasi GlowMatch

GlowMatch adalah aplikasi rekomendasi paket makeup berbasis web. Sistem memadukan **Case-Based Reasoning (CBR)** dan **Fuzzy Logic Sugeno orde-nol** untuk memilih produk berdasarkan jenis kulit, tingkat coverage, budget, undertone, dan kebutuhan penggunaan.

> Seluruh produk, merek, harga, serta kasus pada proyek ini adalah data contoh/sintetis.

## Fitur

- Percakapan berbahasa Indonesia untuk mengumpulkan profil pengguna.
- Form *Pilih cepat* untuk memasukkan profil secara langsung.
- Rekomendasi tiga jenis rutinitas: harian, kampus/kerja, dan pesta.
- Mode **hybrid** (CBR + fuzzy) dan **cbr** (baseline dengan kategori tegas) untuk perbandingan.
- Penjelasan skor produk, kasus serupa, revisi paket, dan status kesesuaian budget.
- Katalog produk yang dapat dicari dan difilter.
- Umpan balik rating; kasus hanya disimpan bila pengguna memberi persetujuan dan rating minimal 4.
- Antarmuka responsif dengan pilihan tema gelap.

## Kebutuhan sistem

- Python 3.10 atau lebih baru
- Dependensi pada `requirements.txt`: FastAPI dan Uvicorn

## Teknologi dan penyimpanan data

| Komponen | Teknologi yang digunakan | Fungsi |
| --- | --- | --- |
| Backend | Python | Menjalankan logika rekomendasi, parser, fuzzy logic, dan CBR. |
| Web framework / API | FastAPI | Menyediakan endpoint REST dan melayani halaman utama. |
| Server aplikasi | Uvicorn | Menjalankan aplikasi FastAPI secara lokal. |
| Frontend | HTML, CSS, JavaScript vanilla | Menampilkan halaman rekomendasi, katalog, chat, dan formulir. |
| Metode AI | Case-Based Reasoning dan Fuzzy Logic Sugeno orde-nol | Menghitung kemiripan kasus serta kecocokan produk. |
| Penyimpanan data | JSON | Menyimpan katalog produk dan basis kasus tanpa DBMS. |

### Database / basis data

Secara lokal proyek memakai JSON. Untuk deployment, proyek mendukung PostgreSQL eksternal (misalnya Neon) bila variabel lingkungan `DATABASE_URL` disetel. Tanpa variabel tersebut, aplikasi otomatis tetap memakai berkas JSON.

| Berkas | Isi |
| --- | --- |
| `data/products.json` | Katalog produk: ID, nama, merek, kategori, harga, stok, jenis kulit, finish, coverage, undertone, dan tier harga. |
| `data/cases.json` | Basis kasus CBR: ID kasus, profil pengguna, ID produk dalam paket, rating, dan sumber kasus. |
| `data/data_sources.json` | Metadata terpisah untuk sumber sintetis, survei anonim, dan feedback dengan consent. |

Saat server berjalan, berkas dibaca ke memori. Ketika pengguna memberi rating 4 atau 5 dan menyetujui penyimpanan data, endpoint `POST /api/feedback` menambahkan kasus baru ke `data/cases.json` melalui penulisan atomik. Jika aplikasi di-hosting pada media baca-saja, API dan UI memberi peringatan jelas; kasus tidak disimpan diam-diam di memori.

Saat PostgreSQL aktif, tabel `products`, `cases`, `case_items`, dan `data_sources` dipakai. `case_items` menyimpan urutan produk pada suatu kasus. Feedback yang disetujui disimpan dalam transaksi PostgreSQL dan langsung terlihat di permintaan rekomendasi berikutnya.

## Setup PostgreSQL Neon dan Vercel

1. Buat project database PostgreSQL di Neon, lalu salin **pooled connection string**. Jangan masukkan URL tersebut ke Git atau berkas `.env` yang di-commit.
2. Di komputer lokal, set `DATABASE_URL` pada shell atau berkas `.env` privat, lalu pasang dependensi dan seed data:

   ```powershell
   $env:DATABASE_URL="postgresql://USER:PASSWORD@HOST-pooler/DB?sslmode=require"
   pip install -r requirements.txt
   python seed_db.py
   ```

3. Di Vercel, buka **Project > Settings > Environment Variables**, tambahkan `DATABASE_URL` dengan pooled connection string Neon, untuk environment Production (dan Preview bila diperlukan), lalu redeploy.
4. Verifikasi melalui `GET /api/health`. Respons harus memuat `"penyimpanan": "postgres"` dan `"writable": true`.

`seed_db.py` aman dijalankan ulang: impor memakai `ON CONFLICT DO NOTHING`. Jangan seed ulang bila ingin mengganti data produksi; gunakan migrasi/administrasi database secara terkontrol.

## Menjalankan aplikasi

Di terminal pada direktori proyek, jalankan:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Kemudian buka `http://127.0.0.1:8000`.

Apabila PowerShell menolak aktivasi virtual environment, jalankan perintah berikut untuk sesi terminal saat ini, lalu ulangi perintah aktivasi:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Untuk membuat ulang data contoh:

```powershell
python make_data.py
```

## Struktur proyek

```text
glowmatch/
├── app/
│   ├── main.py       # Endpoint FastAPI dan penyajian halaman web
│   ├── parser.py     # Ekstraksi profil dari teks percakapan
│   ├── fuzzy.py      # Fuzzifikasi dan inferensi Sugeno
│   └── cbr.py        # Siklus CBR dan penyusunan paket produk
├── data/
│   ├── products.json # Katalog 77 produk sintetis
│   ├── cases.json    # Basis 120 kasus awal sintetis
│   └── data_sources.json # Metadata asal data
├── static/
│   └── index.html    # Antarmuka aplikasi satu halaman
├── make_data.py      # Generator data contoh
├── seed_db.py         # Seed PostgreSQL/Neon dari data JSON
├── requirements.txt  # Dependensi Python
├── eval/              # Evaluasi baseline vs hybrid (CSV/JSON/PNG)
├── RESPONSIBLE_AI.md  # Catatan Responsible AI dan cheat sheet
└── README.md         # Panduan ringkas
```

## Alur rekomendasi

1. Pengguna memasukkan profil lewat chat atau formulir: `kulit`, `coverage`, `budget`, `undertone`, dan `kebutuhan`.
2. Sistem menormalkan nilai: kulit dan coverage pada skala 0–10; budget berada pada rentang Rp30.000–Rp5.000.000.
3. Nilai kulit, coverage, dan budget difuzzifikasi menjadi himpunan linguistik.
4. Modul CBR mengambil tiga kasus paling mirip, dengan ambang pemakaian kemiripan `0,6`.
5. Produk dari kasus relevan dipakai sebagai preferensi, kemudian dievaluasi ulang terhadap profil saat ini.
6. Sistem menyusun produk per kategori rutinitas, menukar produk atau menghapus kategori opsional jika total melebihi budget.
7. Pengguna dapat memberi rating; kasus berkualitas dapat ditambahkan ke basis kasus melalui tahap *retain*.

## Fuzzy Logic

| Variabel | Himpunan fuzzy |
| --- | --- |
| Jenis kulit | kering, normal, berminyak |
| Coverage | ringan, sedang, tinggi |
| Budget | hemat, menengah, premium |

Inferensi Sugeno menghasilkan dua nilai pada rentang 0–1:

- `matte`: kecenderungan finish matte menurut kondisi kulit.
- `tier`: kecenderungan kelas harga menurut budget.

Pada mode `hybrid`, derajat keanggotaan fuzzy digunakan apa adanya. Mode `cbr` mengubahnya menjadi label dominan (*crisp*) agar dapat menjadi baseline pembanding.

## CBR: Retrieve, Reuse, Revise, Retain

| Tahap | Implementasi |
| --- | --- |
| Retrieve | Menghitung kemiripan fuzzy dan kemiripan atribut kategorikal terhadap seluruh kasus. |
| Reuse | Memilih produk per kategori berdasarkan suara dari kasus mirip. |
| Revise | Menilai kecocokan produk, menyesuaikan stok, kebutuhan, dan budget. |
| Retain | Menyimpan kasus baru jika ada consent, rating 4–5, dan belum duplikat. |

Bobot kemiripan kasus: kulit 0,30; coverage 0,20; budget 0,20; undertone 0,15; kebutuhan 0,15.

## API

| Endpoint | Keterangan |
| --- | --- |
| `GET /api/health` | Status layanan serta jumlah produk dan kasus. |
| `GET /api/catalog` | Katalog; mendukung query `kategori`, `q`, dan `maks`. |
| `POST /api/chat` | Memproses teks chat lalu menghasilkan rekomendasi jika profil sudah lengkap. |
| `POST /api/recommend` | Membuat rekomendasi dari profil terstruktur. |
| `POST /api/feedback` | Menerima rating dan menjalankan tahap retain bila diizinkan. |
| `GET /api/method` | Mengembalikan parameter fuzzy, aturan, bobot, dan metadata metode. |

Contoh permintaan rekomendasi:

```json
{
  "profil": {
    "kulit": 8.5,
    "coverage": 5,
    "budget": 300000,
    "undertone": "warm",
    "kebutuhan": "kampus"
  },
  "mode": "hybrid"
}
```

Kirim ke `POST /api/recommend`. Nilai `mode` yang tersedia adalah `hybrid` dan `cbr`.

## Format data

Setiap produk di `data/products.json` mencakup identitas produk, kategori, harga, stok, jenis kulit yang sesuai, finish, coverage, undertone, dan tier harga. Setiap kasus di `data/cases.json` menyimpan profil, daftar ID produk pada paket, rating, dan sumber data.

Untuk evaluasi yang bermakna, ganti atau tambahkan kasus sintetis dengan hasil kuesioner atau data pengguna yang telah memperoleh persetujuan, menggunakan struktur JSON yang sama.

## Verifikasi cepat sebelum demo

```powershell
.venv\Scripts\python -m compileall app
.venv\Scripts\python eval\evaluate.py
uvicorn app.main:app --reload
```

Saat server aktif, buka `http://127.0.0.1:8000`, lalu cek `http://127.0.0.1:8000/api/health`. Untuk materi Tugas 05 dan cheat sheet sidang, baca `RESPONSIBLE_AI.md`.
