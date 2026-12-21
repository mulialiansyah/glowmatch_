# Responsible AI untuk GlowMatch

## Ruang lingkup dan keputusan manusia

GlowMatch adalah alat bantu memilih paket makeup untuk demo akademik, bukan penilai kecantikan, diagnosis kulit, atau pengganti konsultasi profesional. Pengguna tetap menentukan produk akhir dan perlu memeriksa kecocokan bahan, alergi, harga, serta ketersediaan aktual. Rekomendasi menampilkan alasan, skor, kasus mirip, dan penyesuaian budget agar keputusan dapat ditinjau manusia (*human-in-the-loop*).

## Data sintetis dan risiko bias

Basis data berisi 120 kasus sintetis dari `make_data.py`, serta 77 produk fiktif/sintetis. Data ini berguna untuk menguji alur sistem, namun pola preferensinya berasal dari aturan generator dan katalog yang terbatas. Hasil evaluasi baseline vs hybrid hanya menunjukkan perilaku teknis pada data tersebut; hasilnya tidak boleh digeneralisasi sebagai representasi semua warna kulit, kondisi kulit, kemampuan ekonomi, atau preferensi pengguna Indonesia.

Mitigasi: gunakan survei yang beragam dan anonim setelah memperoleh consent, beri label `survey_anonim` pada kasus tersebut, lakukan audit distribusi atribut/rating, dan laporkan proporsi setiap sumber data. Metadata sumber dipisahkan di `data/data_sources.json`.

## Privasi dan retain

Tahap retain hanya dapat berjalan bila pengguna mencentang consent dan memberi rating minimal 4. Yang disimpan adalah profil terstruktur, ID produk, rating, dan label sumber `feedback_consent`; percakapan bebas serta identitas pengguna tidak disimpan. Jangan memasukkan nama, nomor telepon, alamat, atau data sensitif ke `cases.json` maupun ke database PostgreSQL.

Tanpa `DATABASE_URL`, penyimpanan lokal menggunakan berkas JSON dan *atomic replace* untuk mencegah berkas setengah tertulis. Pada deployment, `DATABASE_URL` mengaktifkan PostgreSQL (misalnya Neon); data feedback disimpan dalam transaksi dengan relasi kasus-produk. URL koneksi adalah rahasia: simpan hanya sebagai environment variable Vercel, jangan di kode, dokumentasi publik, atau repository. Health endpoint melaporkan backend aktif dan apakah penyimpanan dapat ditulis.

## Keterbatasan rekomendasi

- Katalog belum mencakup seluruh merek, shade, bahan, alergi, lokasi, maupun harga real-time.
- Undertone hanya tiga kelas (`cool`, `neutral`, `warm`) dan jenis kulit disederhanakan sebagai angka 0-10.
- Produk stok kosong dikecualikan, tetapi stok tetap berupa data contoh.
- Budget dapat menyebabkan kategori opsional dihapus; sistem menjelaskan revisi tersebut pada hasil.

## Grup katalog dan rutinitas

| Grup katalog | Peran | Contoh kategori |
| --- | --- | --- |
| Dasar dan Complexion | Menyiapkan serta meratakan tampilan wajah | Primer, Foundation, BB/CC/Cushion, Concealer, Bedak, Setting Spray |
| Rona dan Dimensi | Memberi warna, kontur, dan kilau | Blush On, Contour, Bronzer, Highlighter |
| Mata dan Alis | Membentuk alis dan riasan mata | Alis, Eyeshadow, Eyeliner, Maskara |
| Bibir | Menyiapkan dan memberi warna bibir | Lip Balm, Lip Liner, Lipstik, Lip Tint, Lip Gloss |

| Rutinitas | Isi utama | Tujuan |
| --- | --- | --- |
| Harian | BB/CC/Cushion, Bedak, Alis, Lip Tint | Paket ringkas untuk penggunaan santai. |
| Kampus atau kerja | Primer, BB/CC/Cushion, Concealer, Bedak, Alis, Maskara, Lip Tint | Tampilan lebih rapi untuk aktivitas rutin. |
| Pesta | Primer, Foundation, Concealer, Bedak, Setting Spray, produk rona/dimensi, mata/alis, dan bibir | Paket paling lengkap untuk acara khusus. |

Kategori dapat berkurang bila tidak tersedia atau total paket melampaui budget. Ini adalah keputusan transparan dari tahap revise, bukan kegagalan yang disembunyikan.

## Checklist demo

1. Nyatakan bahwa produk, harga, dan basis awal adalah fiktif/sintetis.
2. Tunjukkan perbedaan mode baseline `cbr` dan `hybrid` pada profil yang sama.
3. Tunjukkan alasan rekomendasi, kasus mirip, serta perubahan paket saat budget terbatas.
4. Tunjukkan consent sebelum feedback dan pesan read-only bila penyimpanan tidak tersedia.
5. Jelaskan rencana penggantian/penambahan data survei anonim sebelum sistem dipakai di luar demo.
