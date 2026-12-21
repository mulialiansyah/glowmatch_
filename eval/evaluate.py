"""Evaluasi terulang: baseline CBR tegas dibanding CBR + Fuzzy.

Jalankan dari root proyek:
    .venv/Scripts/python eval/evaluate.py
"""
import csv
import json
import random
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import cbr  # noqa: E402

SEED = 2026
TEST_RATIO = 0.20
AT_K = 3
OUT = Path(__file__).resolve().parent


def write_bar_png(path, rows):
    """PNG diagram batang minimal tanpa library pihak ketiga."""
    width, height = 720, 360
    pixels = bytearray([255, 255, 255, 255] * width * height)

    def rect(x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(height, y1)):
            for x in range(max(0, x0), min(width, x1)):
                i = (y * width + x) * 4
                pixels[i:i + 4] = bytes(color)

    rect(55, 300, 680, 302, (80, 80, 80, 255))
    colors = [(173, 20, 87, 255), (126, 87, 194, 255), (0, 121, 107, 255)]
    metrics = ["precision_at_3", "budget_compliance", "avg_product_score"]
    group_w, bar_w = 190, 48
    for group, metric in enumerate(metrics):
        for j, row in enumerate(rows):
            val = max(0.0, min(1.0, float(row[metric])))
            x = 100 + group * group_w + j * (bar_w + 12)
            bar_h = round(val * 240)
            rect(x, 300 - bar_h, x + bar_w, 300, colors[j])

    raw = b"".join(b"\x00" + pixels[y * width * 4:(y + 1) * width * 4] for y in range(height))
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    path.write_bytes(png + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def evaluate(mode, test_cases):
    hits = compliant = 0
    score_sum = sim_sum = 0.0
    for case in test_cases:
        result = cbr.recommend(case["profil"], mode)
        predicted = {item["id"] for item in result["paket"][:AT_K]}
        expected = set(case["paket"])
        hits += len(predicted & expected) / AT_K
        compliant += int(result["sesuai_budget"])
        score_sum += sum(item["skor"] for item in result["paket"]) / max(1, len(result["paket"]))
        sim_sum += result["kasus_mirip"][0]["sim"] if result["kasus_mirip"] else 0.0
    n = len(test_cases)
    return {
        "mode": mode,
        "test_cases": n,
        "precision_at_3": round(hits / n, 4),
        "budget_compliance": round(compliant / n, 4),
        "avg_product_score": round(score_sum / n, 4),
        "avg_top_case_similarity": round(sim_sum / n, 4),
    }


def main():
    all_cases = list(cbr.CASES)
    rng = random.Random(SEED)
    rng.shuffle(all_cases)
    cut = max(1, int(len(all_cases) * (1 - TEST_RATIO)))
    train, test = all_cases[:cut], all_cases[cut:]
    if not test:
        raise RuntimeError("Jumlah kasus tidak cukup untuk test split.")
    original_cases = cbr.CASES
    try:
        cbr.CASES = train
        rows = [evaluate("cbr", test), evaluate("hybrid", test)]
    finally:
        cbr.CASES = original_cases

    with (OUT / "results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "results.json").write_text(json.dumps({
        "seed": SEED, "split": {"train": len(train), "test": len(test), "ratio_test": TEST_RATIO},
        "definition": {
            "precision_at_3": "irisan tiga produk rekomendasi pertama dengan paket kasus uji / 3",
            "budget_compliance": "proporsi paket dengan total <= budget profil",
            "avg_product_score": "rata-rata skor kecocokan produk dalam paket",
            "avg_top_case_similarity": "rata-rata kemiripan kasus teratas",
        }, "results": rows
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    write_bar_png(OUT / "comparison.png", rows)
    print(f"Split: {len(train)} train / {len(test)} test (seed {SEED})")
    for row in rows:
        print("{mode:7} P@3={precision_at_3:.3f} budget={budget_compliance:.3f} "
              "score={avg_product_score:.3f} sim={avg_top_case_similarity:.3f}".format(**row))


if __name__ == "__main__":
    main()
