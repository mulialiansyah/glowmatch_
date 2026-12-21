"""Modul CBR (Retrieve, Reuse, Revise, Retain) + penyusunan paket rutinitas makeup."""
import json, os, tempfile, threading
from . import db, fuzzy

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
PRODUCTS_FILE = os.path.join(DATA, "products.json")
CASES_FILE = os.path.join(DATA, "cases.json")
SOURCES_FILE = os.path.join(DATA, "data_sources.json")

K = 3
MIN_SIM = 0.6
WEIGHTS = {"kulit": 0.30, "coverage": 0.20, "budget": 0.20, "undertone": 0.15, "kebutuhan": 0.15}
UNDERTONES = ("cool", "neutral", "warm")
KEBUTUHAN = ("harian", "kampus", "pesta")

GRUP = {
    "Primer": "Dasar & Complexion", "Foundation": "Dasar & Complexion", "BB/CC/Cushion": "Dasar & Complexion",
    "Concealer": "Dasar & Complexion", "Bedak": "Dasar & Complexion", "Setting Spray": "Dasar & Complexion",
    "Blush On": "Rona & Dimensi", "Contour": "Rona & Dimensi", "Bronzer": "Rona & Dimensi", "Highlighter": "Rona & Dimensi",
    "Alis": "Mata & Alis", "Eyeshadow": "Mata & Alis", "Eyeliner": "Mata & Alis", "Maskara": "Mata & Alis",
    "Lip Balm": "Bibir", "Lip Liner": "Bibir", "Lipstik": "Bibir", "Lip Tint": "Bibir", "Lip Gloss": "Bibir",
}
ORDER = list(GRUP.keys())  # urutan pemakaian

ROUTINES = {
    "harian": ["BB/CC/Cushion", "Bedak", "Alis", "Lip Tint"],
    "kampus": ["Primer", "BB/CC/Cushion", "Concealer", "Bedak", "Alis", "Maskara", "Lip Tint"],
    "pesta": ["Primer", "Foundation", "Concealer", "Bedak", "Setting Spray", "Blush On", "Contour", "Highlighter",
              "Alis", "Eyeshadow", "Eyeliner", "Maskara", "Lip Liner", "Lipstik"],
}
# Urutan kategori yang dibuang lebih dulu bila total melebihi budget
DROP_ORDER = ["Contour", "Highlighter", "Eyeshadow", "Setting Spray", "Eyeliner", "Lip Liner", "Blush On",
              "Primer", "Concealer", "Maskara", "Alis"]

_lock = threading.Lock()


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


PRODUCTS = _load(PRODUCTS_FILE, [])
BY_ID = {p["id"]: p for p in PRODUCTS}


def _prep_case(c):
    c["_fz"] = fuzzy.fuzzify(c["profil"])
    return c


CASES = [_prep_case(c) for c in _load(CASES_FILE, [])]
DATA_SOURCES = _load(SOURCES_FILE, {})


def refresh_from_storage():
    """Muat ulang data PostgreSQL agar retain langsung terlihat di request berikutnya."""
    global PRODUCTS, BY_ID, CASES, DATA_SOURCES
    if not db.enabled():
        return
    db.ensure_schema()
    PRODUCTS = db.load_products()
    BY_ID = {p["id"]: p for p in PRODUCTS}
    CASES = [_prep_case(c) for c in db.load_cases()]
    DATA_SOURCES = db.load_sources()


def storage_status():
    status = db.status()
    if status["backend"] == "postgres" and status["writable"]:
        refresh_from_storage()
    return status


def _write_products(records):
    """Ganti katalog JSON secara atomik; pemanggil wajib memegang _lock."""
    fd, tmp_path = tempfile.mkstemp(prefix=".products-", suffix=".json", dir=DATA, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, PRODUCTS_FILE)
    except OSError:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def refresh_products_from_json():
    global PRODUCTS, BY_ID
    PRODUCTS = _load(PRODUCTS_FILE, [])
    BY_ID = {p["id"]: p for p in PRODUCTS}


def create_product(product):
    with _lock:
        if db.enabled():
            product = db.create_product(product)
            refresh_from_storage()
            return product
        used = {p["id"] for p in PRODUCTS}
        next_id = max((int(pid[2:]) for pid in used if pid.startswith("P-") and pid[2:].isdigit()), default=0) + 1
        product = {"id": f"P-{next_id:02d}", **product}
        try:
            _write_products(PRODUCTS + [product])
        except OSError as exc:
            raise RuntimeError("storage_read_only") from exc
        refresh_products_from_json()
        return product


def update_product(product_id, product):
    with _lock:
        if db.enabled():
            saved = db.update_product(product_id, product)
            if saved:
                refresh_from_storage()
            return saved
        if product_id not in BY_ID:
            return None
        records = [{"id": p["id"], **product} if p["id"] == product_id else p for p in PRODUCTS]
        try:
            _write_products(records)
        except OSError as exc:
            raise RuntimeError("storage_read_only") from exc
        refresh_products_from_json()
        return BY_ID[product_id]


def delete_products(ids):
    """Jangan hapus produk yang masih dipakai kasus agar CBR tetap konsisten."""
    ids = list(dict.fromkeys(ids))
    with _lock:
        if db.enabled():
            result = db.delete_products(ids)
            refresh_from_storage()
        else:
            refs = {pid: sum(pid in case["paket"] for case in CASES) for pid in ids}
            blocked = {pid: count for pid, count in refs.items() if count}
            allowed = [pid for pid in ids if pid in BY_ID and pid not in blocked]
            try:
                _write_products([p for p in PRODUCTS if p["id"] not in allowed])
            except OSError as exc:
                raise RuntimeError("storage_read_only") from exc
            refresh_products_from_json()
            result = {"deleted": allowed, "blocked": blocked}
        return {"deleted": result["deleted"],
                "blocked": [{"id": pid, "case_count": count,
                             "reason": f"Masih dipakai di {count} kasus; ubah stok menjadi habis."}
                            for pid, count in result["blocked"].items()]}


def source_summary():
    """Ringkasan asal kasus tanpa mengekspos identitas responden."""
    if db.enabled():
        try:
            refresh_from_storage()
        except Exception:
            pass  # /api/health tetap dapat melaporkan backend PostgreSQL sedang tidak tersedia.
    counts = {}
    for case in CASES:
        source = case.get("sumber", "tidak_diketahui")
        counts[source] = counts.get(source, 0) + 1
    return {key: {"jumlah": counts.get(key, 0), **meta}
            for key, meta in DATA_SOURCES.items()} | {
                key: {"jumlah": count, "label": key}
                for key, count in counts.items() if key not in DATA_SOURCES
            }


# ---------------------------------------------------------------- profil & konteks
def normalize(p):
    kulit = min(10.0, max(0.0, float(p.get("kulit", 5))))
    cov = min(10.0, max(0.0, float(p.get("coverage", 5))))
    budget = int(min(5_000_000, max(30_000, float(p.get("budget", 300_000)))))
    und = p.get("undertone", "neutral")
    keb = p.get("kebutuhan", "harian")
    return {"kulit": kulit, "coverage": cov, "budget": budget,
            "undertone": und if und in UNDERTONES else "neutral",
            "kebutuhan": keb if keb in KEBUTUHAN else "harian"}


def make_ctx(profile, mode):
    fz = fuzzy.fuzzify(profile)
    if mode == "cbr":      # baseline: tanpa fuzzy (label tegas)
        use = fuzzy.crisp(fz)
        cov = fuzzy.CENTER["coverage"][fuzzy.dominant(use["coverage"])]
    else:
        use = fz
        cov = profile["coverage"]
    inf = fuzzy.infer(use)
    return {"fz": fz, "use": use, "matte": inf["matte"], "tier": inf["tier"], "coverage": cov,
            "undertone": profile["undertone"], "label": fuzzy.dominant(fz["kulit"]), "mode": mode}


# ---------------------------------------------------------------- skor produk (dipakai Revise)
SKIN_GRUP = ("Dasar & Complexion", "Rona & Dimensi")


def score_product(p, ctx):
    parts, why = [], []
    if GRUP[p["kategori"]] in SKIN_GRUP:     # jenis kulit & finish hanya relevan untuk produk wajah
        skin_fit = min(1.0, sum(ctx["use"]["kulit"].get(k, 0) for k in p["kulit"]))
        parts.append((0.35, skin_fit))
        if skin_fit >= 0.8:
            why.append(f"cocok untuk kulit {ctx['label']}")
        fin = p["finish"]
        fin_fit = ctx["matte"] if fin == "matte" else (1 - ctx["matte"] if fin == "dewy" else 0.7)
        parts.append((0.15, fin_fit))
        if fin_fit >= 0.8 and fin in ("matte", "dewy"):
            why.append(f"finish {fin} sesuai kondisi kulitmu")
    if p["coverage"] is not None:
        cov_fit = 1 - abs(p["coverage"] - ctx["coverage"]) / 10
        parts.append((0.20, cov_fit))
        if cov_fit >= 0.8:
            why.append(f"coverage {p['coverage']}/10 dekat kebutuhanmu")
    if p["undertone"] != ["semua"]:
        und_fit = 1.0 if ctx["undertone"] in p["undertone"] else 0.4
        parts.append((0.15, und_fit))
        if und_fit == 1.0:
            why.append(f"undertone {ctx['undertone']} cocok")
    tier_fit = 1 - abs(p["tier"] / 2 - ctx["tier"])
    parts.append((0.15, tier_fit))
    if tier_fit >= 0.8:
        why.append("kelas harga sesuai budget")
    score = sum(w * s for w, s in parts) / sum(w for w, _ in parts)
    return round(score, 4), why[:3]


# ---------------------------------------------------------------- RETRIEVE
def _fuzzy_sim(a, b):
    num = sum(min(a[k], b[k]) for k in a)
    den = sum(max(a[k], b[k]) for k in a)
    return num / den if den else 0.0


def retrieve(profile, mode="hybrid"):
    if db.enabled():
        refresh_from_storage()
    fz = fuzzy.fuzzify(profile)
    q = fuzzy.crisp(fz) if mode == "cbr" else fz
    out = []
    for c in CASES:
        cf = fuzzy.crisp(c["_fz"]) if mode == "cbr" else c["_fz"]
        detail = {
            "kulit": _fuzzy_sim(q["kulit"], cf["kulit"]),
            "coverage": _fuzzy_sim(q["coverage"], cf["coverage"]),
            "budget": _fuzzy_sim(q["budget"], cf["budget"]),
            "undertone": 1.0 if profile["undertone"] == c["profil"]["undertone"] else 0.0,
            "kebutuhan": 1.0 if profile["kebutuhan"] == c["profil"]["kebutuhan"] else 0.0,
        }
        sim = sum(WEIGHTS[k] * v for k, v in detail.items()) / sum(WEIGHTS.values())
        out.append({"id": c["id"], "sim": round(sim, 4), "rating": c["rating"], "profil": c["profil"],
                    "paket": c["paket"], "detail": {k: round(v, 3) for k, v in detail.items()}})
    out.sort(key=lambda r: -r["sim"])
    return out[:K]


# ---------------------------------------------------------------- REUSE
def reuse(cases):
    votes = {}
    for c in cases:
        for pid in c["paket"]:
            p = BY_ID.get(pid)
            if p:
                votes.setdefault(p["kategori"], {}).setdefault(pid, 0.0)
                votes[p["kategori"]][pid] += c["sim"]
    return {cat: max(v, key=v.get) for cat, v in votes.items()}


# ---------------------------------------------------------------- REVISE
def build_package(slots, ctx, budget, preferred=None, rng=None):
    preferred = preferred or {}
    log, chosen, ranked = [], {}, {}
    for cat in slots:
        cands = [p for p in PRODUCTS if p["kategori"] == cat and p["stok"] > 0]
        if not cands:
            log.append(f"{cat}: tidak ada produk tersedia (stok kosong).")
            continue
        sc = sorted(((score_product(p, ctx), p) for p in cands), key=lambda t: -t[0][0])
        ranked[cat] = sc
        pick, src = sc[0], "katalog"
        pref = preferred.get(cat)
        if pref:
            hit = next((t for t in sc if t[1]["id"] == pref), None)
            if hit and hit[0][0] >= 0.55:
                pick, src = hit, "kasus"
            elif hit is None:
                old = BY_ID.get(pref)
                log.append(f"{cat}: {old['nama']} dari kasus lama tidak tersedia, diganti {sc[0][1]['nama']}.")
            else:
                log.append(f"{cat}: {hit[1]['nama']} kurang cocok untuk profilmu, diganti {sc[0][1]['nama']}.")
        elif rng is not None and len(sc) > 1 and rng.random() < 0.3:
            pick = sc[1]
        chosen[cat] = [pick, src]

    def total():
        return sum(v[0][1]["harga"] for v in chosen.values())

    while total() > budget:   # tukar ke produk lebih murah (kehilangan skor sekecil mungkin)
        best = None
        for cat, (cur, _) in chosen.items():
            for s2, p2 in ranked[cat]:
                if p2["harga"] < cur[1]["harga"] and s2[0] >= 0.4:
                    saving = cur[1]["harga"] - p2["harga"]
                    loss = max(cur[0][0] - s2[0], 0)
                    key = saving / (loss + 0.05)
                    if best is None or key > best[0]:
                        best = (key, cat, (s2, p2), cur)
        if not best:
            break
        _, cat, new, cur = best
        chosen[cat] = [new, "katalog"]
        log.append(f"{cat}: {cur[1]['nama']} diganti {new[1]['nama']} agar sesuai budget.")
    while total() > budget:   # buang kategori opsional
        drop = next((c for c in DROP_ORDER if c in chosen), None)
        if not drop:
            break
        log.append(f"{drop}: dilewati karena melebihi budget.")
        del chosen[drop]
    return chosen, log, total()


# ---------------------------------------------------------------- pipeline utama
def recommend(profile, mode="hybrid", rng=None):
    profile = normalize(profile)
    ctx = make_ctx(profile, mode)
    slots = ROUTINES[profile["kebutuhan"]]
    top = retrieve(profile, mode)
    used = [c for c in top if c["sim"] >= MIN_SIM]
    preferred = reuse(used) if used else {}
    chosen, log, tot = build_package(slots, ctx, profile["budget"], preferred, rng)
    items = []
    for cat in sorted(chosen, key=ORDER.index):
        (sc_why, p), src = chosen[cat]
        score, why = sc_why
        items.append({"kategori": cat, "grup": GRUP[cat], "id": p["id"], "nama": p["nama"], "merek": p["merek"],
                      "harga": p["harga"], "finish": p["finish"], "coverage": p["coverage"], "skor": score,
                      "alasan": why, "sumber": src})
    catatan = []
    if not used:
        catatan.append("Belum ada kasus yang cukup mirip (minimal 0,6), jadi paket disusun dari penilaian katalog saja.")
    if tot > profile["budget"]:
        catatan.append("Budget terlalu kecil untuk rutinitas ini, kategori inti tetap dipertahankan sehingga total sedikit melebihi budget.")
    return {
        "mode": mode, "profil": profile, "fuzzy": {"keanggotaan": ctx["fz"], "matte": ctx["matte"], "tier": ctx["tier"]},
        "paket": items, "total": tot, "budget": profile["budget"], "sesuai_budget": tot <= profile["budget"],
        "kasus_mirip": [{**c, "dipakai": c["sim"] >= MIN_SIM} for c in top], "revisi": log, "catatan": catatan,
    }


# ---------------------------------------------------------------- RETAIN
def retain(profile, paket_ids, rating, source="feedback_consent"):
    """Simpan kasus dengan replace atomik; tidak mengubah memori jika disk gagal ditulis."""
    profile = normalize(profile)
    with _lock:
        if db.enabled():
            try:
                refresh_from_storage()
            except Exception as exc:
                return {"tersimpan": False, "alasan": "storage_unavailable", "persisten": False,
                        "detail": type(exc).__name__}
        for c in CASES:
            if sorted(c["paket"]) == sorted(paket_ids) and c["profil"] == profile:
                return {"tersimpan": False, "alasan": "duplikat", "persisten": True}
        if not paket_ids or any(pid not in BY_ID for pid in paket_ids):
            return {"tersimpan": False, "alasan": "produk_tidak_valid", "persisten": True}
        if db.enabled():
            result = db.retain_case(profile, paket_ids, rating, source)
            if result["tersimpan"]:
                refresh_from_storage()
            return result
        case = {"id": f"K-{len(CASES) + 1:03d}", "profil": profile, "paket": list(paket_ids), "rating": int(rating),
                "sumber": source}
        try:
            # Tulis ke file sementara di direktori yang sama, lalu ganti file lama sekali jalan.
            # Dengan ini cases.json tidak akan berada pada kondisi JSON setengah tertulis.
            records = [{k: v for k, v in c.items() if not k.startswith("_")} for c in CASES] + [case]
            fd, tmp_path = tempfile.mkstemp(prefix=".cases-", suffix=".json", dir=DATA, text=True)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(records, f, ensure_ascii=False, indent=1)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp_path, CASES_FILE)
            except OSError:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                raise
        except OSError as exc:
            return {"tersimpan": False, "alasan": "storage_read_only", "persisten": False,
                    "detail": str(exc)}
        CASES.append(_prep_case(dict(case)))
        return {"tersimpan": True, "id": case["id"], "persisten": True}
