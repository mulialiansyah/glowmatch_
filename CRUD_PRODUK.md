# CRUD Produk Katalog GlowMatch

Dokumen ini menjelaskan pengelolaan produk langsung dari halaman **Katalog** (`#katalog`). Fitur ini menambah, mengubah, mengatur stok, dan menghapus produk tanpa mengubah alur rekomendasi CBR maupun Fuzzy Logic.

## Antarmuka katalog

Toolbar katalog menyediakan pencarian, filter kategori/harga, dan dua kontrol pengelolaan:

- **+ Tambah Produk** membuka form produk baru.
- **Pilih** mengaktifkan pemilihan banyak produk. Ketika aktif, setiap kartu memiliki checkbox dan kartu dapat diklik untuk memilih atau membatalkan pilihan.

Dalam mode pilih, bar aksi menampilkan jumlah produk yang dipilih dan tombol berikut:

| Aksi | Ketentuan | Perilaku |
| --- | --- | --- |
| Edit | Tepat satu produk dipilih | Membuka form dengan nilai produk yang ada. |
| Ubah Stok | Minimal satu produk dipilih | Menandai semua pilihan tersedia (stok minimal 1) atau habis (stok 0). |
| Hapus Terpilih | Minimal satu produk dipilih | Meminta konfirmasi lalu menghapus produk yang aman dihapus. |
| Batal | Selalu tersedia | Keluar dari mode pilih dan mengosongkan pilihan. |

Form tambah dan edit mencakup seluruh atribut katalog: nama, merek, kategori, harga contoh, stok (0 berarti habis), jenis kulit, finish, coverage, undertone, dan tier harga.

## API

| Method dan endpoint | Fungsi |
| --- | --- |
| `POST /api/products` | Membuat produk dan ID `P-XX` baru. |
| `PUT /api/products/{product_id}` | Memperbarui seluruh atribut produk selain ID. |
| `DELETE /api/products/{product_id}` | Menghapus satu produk jika tidak dipakai kasus. |
| `POST /api/products/bulk-delete` | Menghapus beberapa produk dengan body `{ "ids": ["P-01"] }`. |

Semua endpoint tulis memvalidasi kategori, tier (0--2), finish, harga/stok, jenis kulit, undertone, dan coverage. Coverage hanya diisi untuk `Foundation`, `BB/CC/Cushion`, atau `Concealer` dan harus berada pada rentang 0--10.

Setelah operasi berhasil, cache `PRODUCTS` dan `BY_ID` di backend disegarkan supaya Katalog dan Rekomendasi langsung menggunakan katalog terbaru.

## Aturan penghapusan

Produk yang masih tercantum pada paket kasus tidak boleh dihapus karena dapat merusak referensi CBR. API memeriksa `cases.json` pada mode JSON atau `case_items` pada PostgreSQL sebelum menghapus.

Respons penghapusan memuat dua bagian:

```json
{
  "deleted": ["P-78"],
  "blocked": [
    {
      "id": "P-01",
      "case_count": 31,
      "reason": "Masih dipakai di 31 kasus; ubah stok menjadi habis."
    }
  ]
}
```

Produk yang diblokir tetap ada di katalog. Gunakan **Ubah Stok** untuk menandainya habis apabila produk tersebut tidak lagi ingin direkomendasikan.

## Penyimpanan

- Jika `DATABASE_URL` disetel, CRUD memakai tabel PostgreSQL `products`.
- Jika `DATABASE_URL` kosong dan direktori data dapat ditulis, CRUD menyimpan perubahan ke `data/products.json` secara atomik.
- Jika database tidak tersedia atau katalog tidak dapat ditulis, endpoint mengembalikan HTTP `503` dengan pesan bahwa penyimpanan read-only.

CRUD tidak menjalankan `make_data.py` dan tidak mengubah `data/cases.json`.

## Perlindungan admin

Proteksi bersifat opsional untuk pengujian lokal. Bila `ADMIN_KEY` belum disetel, operasi CRUD diizinkan. Bila disetel, semua operasi `POST`, `PUT`, dan `DELETE` harus menyertakan header berikut:

```http
X-Admin-Key: PIN-anda
```

Contoh PowerShell sebelum menjalankan server:

```powershell
$env:ADMIN_KEY = "PIN-rahasia-anda"
uvicorn app.main:app --reload
```

Apabila halaman menerima HTTP 401 atau 403, browser meminta PIN sekali untuk sesi tersebut dan mengirimkannya sebagai header `X-Admin-Key`.

## Verifikasi

Pemeriksaan yang dijalankan setelah implementasi:

```powershell
.\.venv\Scripts\python -m compileall app seed_db.py
```

Uji lokal menambahkan produk sementara, mengeditnya, lalu menghapusnya kembali. Katalog dipulihkan ke 77 produk. Penghapusan `P-01` juga diuji dan diblokir karena produk tersebut masih dipakai oleh 31 kasus.
