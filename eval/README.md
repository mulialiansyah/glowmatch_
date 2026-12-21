# Evaluasi Tugas 04

Jalankan evaluasi dari folder utama proyek:

```powershell
.venv\Scripts\python eval\evaluate.py
```

Script membagi basis kasus secara acak-terulang dengan seed `2026`: 80% data latih sebagai basis CBR dan 20% data uji. Pada setiap profil uji, evaluasi membandingkan mode `cbr` (baseline, keanggotaan tegas) dengan `hybrid` (CBR + Fuzzy Sugeno).

Artefak yang dihasilkan:

- `results.csv`: tabel ringkas yang siap dimasukkan ke laporan.
- `results.json`: hasil, konfigurasi split, dan definisi metrik.
- `comparison.png`: grafik batang tiga metrik utama.

Metrik: precision@3 (irisan tiga rekomendasi pertama terhadap paket kasus uji), budget compliance rate, rata-rata skor produk, dan rata-rata kemiripan kasus teratas. Karena basis kasus awal sintetis, hasilnya adalah validasi teknis/prototipe; jangan mengklaimnya sebagai validasi preferensi pengguna nyata.
