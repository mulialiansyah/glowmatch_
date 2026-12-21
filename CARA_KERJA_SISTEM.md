# Cara Kerja Sistem GlowMatch

GlowMatch adalah sistem rekomendasi paket makeup berbasis web. Sistem membantu pengguna memilih produk berdasarkan kondisi kulit, kebutuhan penggunaan, dan budget.

## Input pengguna

Pengguna dapat menulis kebutuhan melalui chat atau memakai formulir **Pilih Cepat**. Informasi yang digunakan sistem adalah:

- Jenis kulit: kering, normal, kombinasi, atau berminyak.
- Coverage: ringan, sedang, atau tinggi.
- Budget total.
- Undertone: cool, neutral, atau warm.
- Kebutuhan: harian, kampus/kerja, atau pesta.

Contoh input: *"Kulit berminyak buat kuliah, budget 300 ribu."*

## Alur kerja

1. **Ekstraksi input**

   Modul parser membaca teks pengguna dan mengambil atribut penting. Pada contoh di atas, sistem mengenali kulit berminyak, kebutuhan kampus, dan budget Rp300.000.

2. **Fuzzy Logic**

   Nilai kulit, coverage, dan budget diubah menjadi derajat keanggotaan fuzzy. Dengan cara ini, nilai seperti kulit kombinasi dapat memiliki kedekatan terhadap kulit normal dan berminyak. Sistem menghitung preferensi finish, misalnya matte untuk kulit lebih berminyak atau dewy untuk kulit lebih kering, serta kelas harga yang sesuai budget.

3. **Case Based Reasoning (CBR)**

   Sistem mencari maksimal tiga kasus lama yang paling mirip. Kemiripan dihitung menggunakan bobot berikut:

   | Atribut | Bobot |
   | --- | ---: |
   | Jenis kulit | 30% |
   | Coverage | 20% |
   | Budget | 20% |
   | Undertone | 15% |
   | Kebutuhan | 15% |

4. **Reuse dan revise produk**

   Produk pada kasus yang mirip menjadi referensi. Kemudian setiap produk diperiksa kembali berdasarkan kecocokan kulit, finish, coverage, undertone, tier harga, dan stok. Produk yang tidak tersedia atau kurang sesuai diganti.

5. **Penyusunan rutinitas**

   Sistem memilih kategori produk menurut kebutuhan pengguna.

   | Rutinitas | Produk utama |
   | --- | --- |
   | Harian | BB/CC/Cushion, Bedak, Alis, Lip Tint |
   | Kampus/kerja | Primer, BB/CC/Cushion, Concealer, Bedak, Alis, Maskara, Lip Tint |
   | Pesta | Paket lengkap: complexion, rona/dimensi, mata/alis, dan bibir |

6. **Penyesuaian budget**

   Jika total paket melebihi budget, sistem terlebih dahulu mencoba memilih alternatif lebih murah dengan skor kecocokan yang tetap memadai. Bila total masih berlebih, kategori opsional seperti contour, highlighter, atau eyeshadow dapat dihapus terlebih dahulu.

7. **Hasil dan feedback**

   Hasil memuat daftar produk, harga, alasan rekomendasi, skor kecocokan, total harga, kasus mirip, serta catatan revisi. Pengguna dapat memberikan rating. Kasus baru hanya disimpan jika pengguna memberi consent dan rating minimal 4.

## Mode rekomendasi

- **Hybrid**: Case Based Reasoning digabung dengan Fuzzy Logic. Ini adalah mode utama.
- **CBR**: Baseline tanpa derajat fuzzy bertingkat; kategori fuzzy dibuat tegas. Mode ini digunakan untuk evaluasi dan perbandingan Tugas 04.

## Penyimpanan data

- Tanpa `DATABASE_URL`, katalog produk dan basis kasus memakai file JSON lokal.
- Dengan `DATABASE_URL`, aplikasi memakai PostgreSQL, misalnya Neon untuk deployment Vercel.
- Data feedback yang disimpan hanya profil terstruktur, ID produk, rating, dan sumber data. Isi chat serta identitas pengguna tidak disimpan.

## Ringkasan singkat untuk presentasi

"GlowMatch menerima profil pengguna, mengubah kondisi yang tidak tegas menggunakan Fuzzy Logic, mencari pengalaman pengguna yang paling mirip dengan CBR, lalu menyusun dan menyesuaikan paket makeup berdasarkan kecocokan, stok, serta budget. Pengguna dapat melihat alasan rekomendasi dan memberi feedback agar basis kasus bertambah dengan persetujuan."
