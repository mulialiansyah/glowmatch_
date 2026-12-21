"""Pemroses input: ekstraksi atribut dari teks bebas (pencocokan kata kunci)."""
import re

NUM = r"(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)"


def parse_budget(t):
    m = re.search(NUM + r"\s*(juta|jt|ribu|rb|k)\b", t)
    if m:
        val = float(m.group(1).replace(",", "."))
        return int(val * (1_000_000 if m.group(2) in ("juta", "jt") else 1_000))
    m = re.search(r"rp\.?\s*" + NUM, t) or re.search(r"\b(\d{1,3}(?:[.,]\d{3})+)\b", t) or re.search(r"\b(\d{5,8})\b", t)
    if m:
        return int(re.sub(r"[.,]", "", m.group(1)))
    return None


def parse(text):
    t = text.lower()
    out = {}
    if re.search(r"agak berminyak|kombinasi|t-zone|tzone", t):
        out["kulit"] = 6.5
    elif re.search(r"berminyak|oily|minyakan|mudah berminyak", t):
        out["kulit"] = 8.5
    elif re.search(r"kering|dry|mengelupas", t):
        out["kulit"] = 2.0
    elif re.search(r"\bnormal\b", t):
        out["kulit"] = 5.0

    if re.search(r"tipis|ringan|natural|light|no makeup|sehari-hari tipis", t):
        out["coverage"] = 2.5
    elif re.search(r"tebal|full coverage|tinggi|nutup|menutup|tutupi|tutup jerawat|bekas jerawat", t):
        out["coverage"] = 8.0
    elif re.search(r"sedang|medium", t):
        out["coverage"] = 5.0

    if re.search(r"\bcool\b|dingin|kemerahan|pink undertone", t):
        out["undertone"] = "cool"
    elif re.search(r"\bwarm\b|hangat|kekuningan|kuning", t):
        out["undertone"] = "warm"
    elif re.search(r"netral|neutral", t):
        out["undertone"] = "neutral"

    if re.search(r"pesta|kondangan|wisuda|prom|wedding|nikahan|acara|foto|photoshoot", t):
        out["kebutuhan"] = "pesta"
    elif re.search(r"kuliah|kampus|kerja|kantor|sekolah|presentasi", t):
        out["kebutuhan"] = "kampus"
    elif re.search(r"harian|sehari|santai|jalan|nongkrong", t):
        out["kebutuhan"] = "harian"

    b = parse_budget(t)
    if b:
        out["budget"] = b
    return out
