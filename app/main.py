"""API GlowMatch (FastAPI). Jalankan: uvicorn app.main:app --reload"""
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import cbr, fuzzy
from .parser import parse

app = FastAPI(title="GlowMatch API", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"

LABEL_KULIT = [(3.5, "kering"), (5.8, "normal"), (7.2, "kombinasi"), (11, "berminyak")]


class Profile(BaseModel):
    kulit: float
    coverage: float = 5
    budget: int
    undertone: str = "neutral"
    kebutuhan: str = "harian"


class RecommendReq(BaseModel):
    profil: Profile
    mode: str = "hybrid"          # "hybrid" = CBR + Fuzzy, "cbr" = baseline


class ChatReq(BaseModel):
    message: str
    profil: dict = {}
    mode: str = "hybrid"


class FeedbackReq(BaseModel):
    profil: Profile
    paket: list[str]
    rating: int
    consent: bool = False


def rupiah(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


def label_kulit(v):
    return next(name for lim, name in LABEL_KULIT if v < lim)


@app.get("/api/health")
def health():
    storage = cbr.storage_status()
    return {"status": "ok" if storage["writable"] else "degraded", "produk": len(cbr.PRODUCTS), "kasus": len(cbr.CASES),
            "penyimpanan": storage["backend"], "writable": storage["writable"],
            "sumber_kasus": cbr.source_summary(), **({"storage_error": storage["error"]} if "error" in storage else {})}


@app.get("/api/catalog")
def catalog(kategori: Optional[str] = None, q: Optional[str] = None, maks: Optional[int] = None):
    if cbr.db.enabled():
        cbr.refresh_from_storage()
    items = cbr.PRODUCTS
    if kategori:
        items = [p for p in items if p["kategori"] == kategori]
    if q:
        items = [p for p in items if q.lower() in (p["nama"] + p["merek"] + p["kategori"]).lower()]
    if maks is not None:
        items = [p for p in items if p["harga"] <= maks]
    return {"kategori": [{"nama": k, "grup": g} for k, g in cbr.GRUP.items()],
            "produk": sorted(items, key=lambda p: (cbr.ORDER.index(p["kategori"]), p["harga"]))}


@app.post("/api/recommend")
def recommend(req: RecommendReq):
    if req.mode not in ("hybrid", "cbr"):
        raise HTTPException(400, "mode harus 'hybrid' atau 'cbr'")
    return cbr.recommend(req.profil.model_dump(), req.mode)


@app.post("/api/chat")
def chat(req: ChatReq):
    profil = dict(req.profil)
    profil.update(parse(req.message))
    missing = [k for k in ("kulit", "budget") if k not in profil]
    if missing:
        if "kulit" in missing:
            reply = "Oke! Biar rekomendasinya pas, jenis kulitmu apa? (kering / normal / berminyak / kombinasi)"
        else:
            reply = "Siap. Kira-kira budget totalnya berapa? (misalnya 300 ribu)"
        return {"reply": reply, "profil": profil, "hasil": None}
    asumsi = []
    for k, default, txt in (("coverage", 5, "coverage sedang"), ("undertone", "neutral", "undertone netral"),
                            ("kebutuhan", "harian", "kebutuhan harian")):
        if k not in profil:
            profil[k] = default
            asumsi.append(txt)
    hasil = cbr.recommend(profil, req.mode)
    p = hasil["profil"]
    reply = (f"Ini paket makeup {p['kebutuhan']} untuk kulit {label_kulit(p['kulit'])} dengan budget {rupiah(p['budget'])}. "
             f"Totalnya {rupiah(hasil['total'])} untuk {len(hasil['paket'])} produk.")
    if asumsi:
        reply += " (Aku asumsikan: " + ", ".join(asumsi) + ". Bisa kamu ubah lewat Pilih cepat.)"
    return {"reply": reply, "profil": hasil["profil"], "hasil": hasil}


@app.post("/api/feedback")
def feedback(req: FeedbackReq):
    if not 1 <= req.rating <= 5:
        raise HTTPException(400, "rating 1-5")
    if not req.consent:
        return {"tersimpan": False, "pesan": "Terima kasih atas penilaiannya. Kasus tidak disimpan karena tanpa persetujuan."}
    if req.rating < 4:
        return {"tersimpan": False, "pesan": "Terima kasih! Hanya kasus berating 4 ke atas yang disimpan ke basis kasus."}
    result = cbr.retain(req.profil.model_dump(), req.paket, req.rating)
    if not result["tersimpan"]:
        if result["alasan"] == "duplikat":
            return {"tersimpan": False, "persisten": True, "pesan": "Kasus serupa sudah ada di basis kasus."}
        if result["alasan"] in ("storage_read_only", "storage_unavailable"):
            return {"tersimpan": False, "persisten": False,
                    "pesan": "Rating diterima, tetapi kasus tidak disimpan: backend penyimpanan tidak dapat ditulis."}
        raise HTTPException(400, "paket harus berisi ID produk katalog yang valid")
    return {"tersimpan": True, "persisten": True, "id": result["id"],
            "pesan": f"Kasus {result['id']} tersimpan secara aman. Terima kasih sudah membantu sistem belajar!"}


@app.get("/api/method")
def method():
    storage = cbr.storage_status()
    return {"himpunan_fuzzy": fuzzy.set_params(), "aturan_matte": fuzzy.RULES_MATTE, "aturan_tier": fuzzy.RULES_TIER,
            "bobot": cbr.WEIGHTS, "k": cbr.K, "min_sim": cbr.MIN_SIM, "rutinitas": cbr.ROUTINES,
            "jumlah_kasus": len(cbr.CASES), "jumlah_produk": len(cbr.PRODUCTS),
            "sumber_kasus": cbr.source_summary(), "penyimpanan": storage["backend"], "writable": storage["writable"]}


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")
