"""Modul Fuzzy Logic GlowMatch: fuzzifikasi + inferensi (Sugeno orde-nol)."""

def trap(x, a, b, c, d):
    """Fungsi keanggotaan trapesium (a,b,c,d). Segitiga: b == c."""
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if x < b:
        return (x - a) / (b - a)
    return (d - x) / (d - c)

# Himpunan fuzzy (parameter trapesium a,b,c,d)
SKIN = {"kering": (0, 0, 2, 5), "normal": (3, 5, 5, 7), "berminyak": (5, 8, 10, 10)}
COVER = {"ringan": (0, 0, 2, 5), "sedang": (3, 5, 5, 7), "tinggi": (5, 8, 10, 10)}
BUDGET = {
    "hemat": (0, 0, 150_000, 350_000),
    "menengah": (200_000, 400_000, 400_000, 650_000),
    "premium": (450_000, 800_000, 10_000_000, 10_000_000),
}
SETS = {"kulit": SKIN, "coverage": COVER, "budget": BUDGET}

# Pusat nilai tiap himpunan (dipakai mode baseline/crisp)
CENTER = {
    "kulit": {"kering": 2, "normal": 5, "berminyak": 8.5},
    "coverage": {"ringan": 2.5, "sedang": 5, "tinggi": 8},
}

# Aturan Sugeno: nilai keluaran tiap himpunan
RULES_MATTE = {"kering": 0.0, "normal": 0.5, "berminyak": 1.0}   # preferensi finish matte (0..1)
RULES_TIER = {"hemat": 0.0, "menengah": 0.5, "premium": 1.0}      # preferensi kelas harga (0..1)


def fuzzify(profile):
    return {
        var: {label: round(trap(float(profile[var]), *params), 4) for label, params in sets.items()}
        for var, sets in SETS.items()
    }


def crisp(fz):
    """Ubah keanggotaan fuzzy menjadi one-hot (label dominan) untuk baseline."""
    out = {}
    for var, mem in fz.items():
        best = max(mem, key=mem.get)
        out[var] = {k: (1.0 if k == best else 0.0) for k in mem}
    return out


def dominant(mem):
    return max(mem, key=mem.get)


def _sugeno(mem, rules):
    den = sum(mem.values())
    if den == 0:
        return 0.5
    return sum(mem[k] * rules[k] for k in mem) / den


def infer(fz):
    """Inferensi: dari keanggotaan menjadi preferensi finish matte dan kelas harga."""
    return {
        "matte": round(_sugeno(fz["kulit"], RULES_MATTE), 4),
        "tier": round(_sugeno(fz["budget"], RULES_TIER), 4),
    }


def set_params():
    return {var: {k: list(v) for k, v in s.items()} for var, s in SETS.items()}
