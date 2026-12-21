"""Membuat data contoh: katalog produk (fiktif) dan basis kasus awal (sintetis).
Jalankan:  python make_data.py
PENTING: ganti/tambah kasus dengan data kuesioner asli kelompok agar evaluasi bermakna."""
import json, os, random

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(D, exist_ok=True)
ALL = ["kering", "normal", "berminyak"]
NB, KN, N = ["normal", "berminyak"], ["kering", "normal"], ["normal"]
ANY = ["semua"]
UT = {"cn": ["cool", "neutral"], "nw": ["neutral", "warm"], "all": ["cool", "neutral", "warm"]}
# (nama, merek, harga, kulit, coverage, finish, undertone)  -> urut: hemat, menengah, premium
SPEC = {
 "Primer": [("Pore Blur Primer","Kirana",45000,NB,None,"matte",ANY),("Smooth Base Primer","Velvet Co",95000,ALL,None,"satin",ANY),("Hydra Glow Primer","Aurelle",185000,KN,None,"dewy",ANY)],
 "Foundation": [("Matte Liquid Foundation","Kirana",65000,NB,7,"matte",UT["nw"]),("Skin Fit Foundation","Velvet Co",150000,ALL,6,"satin",UT["all"]),("Luminous Serum Foundation","Aurelle",320000,KN,5,"dewy",UT["cn"])],
 "BB/CC/Cushion": [("BB Cream Oil Control","Kirana",40000,NB,4,"matte",UT["nw"]),("CC Cushion Natural","Velvet Co",110000,ALL,5,"satin",UT["all"]),("Dewy Cushion SPF","Aurelle",245000,KN,4,"dewy",UT["all"])],
 "Concealer": [("Spot Cover Concealer","Kirana",35000,NB,8,"matte",UT["nw"]),("Creamy Concealer","Velvet Co",90000,ALL,7,"satin",UT["all"]),("Brightening Concealer","Aurelle",175000,KN,5,"dewy",UT["cn"])],
 "Bedak": [("Oil Control Loose Powder","Kirana",40000,NB,None,"matte",ANY),("Compact Powder Soft","Velvet Co",85000,ALL,None,"satin",ANY),("Translucent Setting Powder","Aurelle",195000,ALL,None,"matte",ANY)],
 "Setting Spray": [("Fix Mist Matte","Kirana",50000,NB,None,"matte",ANY),("Long Wear Setting Spray","Velvet Co",120000,ALL,None,"satin",ANY),("Dewy Fix Spray","Aurelle",210000,KN,None,"dewy",ANY)],
 "Blush On": [("Pop Blush Powder","Kirana",30000,ALL,None,"matte",UT["nw"]),("Cheek Cream Blush","Velvet Co",85000,KN,None,"dewy",UT["all"]),("Silk Blush Duo","Aurelle",165000,ALL,None,"satin",UT["cn"])],
 "Contour": [("Contour Stick","Kirana",35000,NB,None,"matte",UT["nw"]),("Sculpt Palette Duo","Velvet Co",95000,ALL,None,"matte",UT["all"]),("Cream Contour Wand","Aurelle",170000,KN,None,"dewy",UT["cn"])],
 "Bronzer": [("Sun Kiss Bronzer","Kirana",45000,ALL,None,"matte",UT["nw"]),("Warm Glow Bronzer","Velvet Co",110000,ALL,None,"satin",UT["all"]),("Liquid Bronzer Drops","Aurelle",190000,KN,None,"dewy",UT["nw"])],
 "Highlighter": [("Shimmer Highlighter","Kirana",40000,KN,None,"dewy",ANY),("Glow Powder Highlighter","Velvet Co",100000,ALL,None,"satin",ANY),("Liquid Illuminator","Aurelle",180000,KN,None,"dewy",ANY)],
 "Alis": [("Brow Pencil Slim","Kirana",25000,ALL,None,"matte",ANY),("Brow Gel Tint","Velvet Co",70000,ALL,None,"satin",ANY),("Brow Duo Pencil & Gel","Aurelle",140000,ALL,None,"matte",ANY)],
 "Eyeshadow": [("Nude Palette 9","Kirana",55000,ALL,None,"matte",ANY),("Soft Glam Palette 12","Velvet Co",130000,ALL,None,"satin",ANY),("Shimmer Quad Premium","Aurelle",230000,ALL,None,"dewy",ANY)],
 "Eyeliner": [("Waterproof Pencil Liner","Kirana",25000,ALL,None,"matte",ANY),("Liquid Liner Fine Tip","Velvet Co",65000,ALL,None,"matte",ANY),("Gel Liner Smudgeproof","Aurelle",120000,ALL,None,"matte",ANY)],
 "Maskara": [("Curl Up Mascara","Kirana",35000,ALL,None,"matte",ANY),("Volume Lash Mascara","Velvet Co",85000,ALL,None,"matte",ANY),("Lash Primer + Mascara Set","Aurelle",165000,ALL,None,"matte",ANY)],
 "Lip Balm": [("Care Lip Balm","Kirana",20000,ALL,None,"dewy",ANY),("Tinted Lip Balm","Velvet Co",55000,ALL,None,"dewy",ANY),("Lip Primer Treatment","Aurelle",110000,ALL,None,"satin",ANY)],
 "Lip Liner": [("Lip Liner Nude","Kirana",25000,ALL,None,"matte",ANY),("Lip Liner Rose","Velvet Co",60000,ALL,None,"matte",ANY),("Lip Liner Duo","Aurelle",120000,ALL,None,"matte",ANY)],
 "Lipstik": [("Matte Lip Cream","Kirana",35000,ALL,None,"matte",UT["nw"]),("Satin Lipstick","Velvet Co",90000,ALL,None,"satin",UT["all"]),("Velvet Lip Color Premium","Aurelle",175000,ALL,None,"matte",UT["cn"])],
 "Lip Tint": [("Water Lip Tint","Kirana",30000,ALL,None,"dewy",UT["nw"]),("Velvet Lip Tint","Velvet Co",70000,ALL,None,"matte",UT["all"]),("Glow Lip Tint","Aurelle",140000,ALL,None,"dewy",UT["cn"])],
 "Lip Gloss": [("Clear Gloss","Kirana",30000,ALL,None,"dewy",ANY),("Plump Gloss","Velvet Co",75000,ALL,None,"dewy",ANY),("Mirror Gloss","Aurelle",150000,ALL,None,"dewy",ANY)],
}
HABIS = {"Long Wear Setting Spray", "Skin Fit Foundation", "Sculpt Palette Duo", "Care Lip Balm"}  # contoh stok kosong

rng = random.Random(42)
products, n = [], 0
for kat, items in SPEC.items():
    for tier, (nama, merek, harga, kulit, cov, fin, und) in enumerate(items):
        n += 1
        products.append({"id": f"P-{n:02d}", "nama": nama, "merek": merek, "kategori": kat, "harga": harga,
                         "stok": 0 if nama in HABIS else rng.randint(5, 40), "kulit": kulit, "coverage": cov,
                         "finish": fin, "undertone": und, "tier": tier})
json.dump(products, open(os.path.join(D, "products.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- kasus sintetis: profil acak -> paket disusun aturan pakar + sedikit variasi -> rating
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app import cbr   # noqa: E402

KULIT = [("kering", 2.0, 1.0), ("normal", 5.0, 1.0), ("kombinasi", 6.5, 0.7), ("berminyak", 8.5, 1.0)]
RANGE = {"harian": (80, 400), "kampus": (200, 700), "pesta": (450, 1500)}
cases = []
for i in range(1, 121):
    _, c, sd = rng.choice(KULIT)
    keb = rng.choice(["harian", "kampus", "kampus", "pesta"])
    lo, hi = RANGE[keb]
    profil = {"kulit": round(min(10, max(0, rng.gauss(c, sd))), 1),
              "coverage": round(min(10, max(0, rng.choice([2.5, 5, 5, 8]) + rng.gauss(0, 0.8))), 1),
              "budget": rng.randrange(lo, hi + 1, 10) * 1000,
              "undertone": rng.choice(cbr.UNDERTONES), "kebutuhan": keb}
    profil = cbr.normalize(profil)
    ctx = cbr.make_ctx(profil, "hybrid")
    chosen, _, total = cbr.build_package(cbr.ROUTINES[keb], ctx, profil["budget"], rng=rng)
    avg = sum(v[0][0][0] for v in chosen.values()) / max(1, len(chosen))
    rating = max(1, min(5, round(1 + 4 * avg + rng.gauss(0, 0.5))))
    cases.append({"id": f"K-{i:03d}", "profil": profil, "paket": [v[0][1]["id"] for v in chosen.values()],
                  "rating": rating, "sumber": "sintetis"})
json.dump(cases, open(os.path.join(D, "cases.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(products), "produk,", len(cases), "kasus")
