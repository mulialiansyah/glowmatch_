"""Seed PostgreSQL/Neon dari berkas JSON lokal secara idempoten."""
import json
from pathlib import Path

from app import db

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def main():
    if not db.enabled():
        raise SystemExit("DATABASE_URL belum disetel.")
    products, cases, sources = read("products.json"), read("cases.json"), read("data_sources.json")
    db.ensure_schema()
    with db.connection() as conn, conn.cursor() as cur:
        for source_id, meta in sources.items():
            cur.execute("""INSERT INTO data_sources (id,label,kind,allowed_use,note,metadata)
                VALUES (%s,%s,%s,%s,%s,%s::jsonb) ON CONFLICT (id) DO NOTHING""",
                (source_id, meta.get("label", source_id), meta.get("jenis"), meta.get("dapat_dipakai_untuk"),
                 meta.get("catatan"), json.dumps(meta, ensure_ascii=False)))
        for p in products:
            cur.execute("""INSERT INTO products
                (id,nama,merek,kategori,harga,stok,kulit,coverage,finish,undertone,tier)
                VALUES (%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s::jsonb,%s) ON CONFLICT (id) DO NOTHING""",
                (p["id"], p["nama"], p["merek"], p["kategori"], p["harga"], p["stok"],
                 json.dumps(p["kulit"]), p["coverage"], p["finish"], json.dumps(p["undertone"]), p["tier"]))
        for case in cases:
            cur.execute("""INSERT INTO cases (id,profile,rating,source_id) VALUES (%s,%s::jsonb,%s,%s)
                ON CONFLICT (id) DO NOTHING RETURNING id""",
                (case["id"], json.dumps(case["profil"]), case["rating"], case.get("sumber", "sintetis")))
            if cur.fetchone():
                cur.executemany("INSERT INTO case_items (case_id,product_id,position) VALUES (%s,%s,%s)",
                                [(case["id"], pid, pos) for pos, pid in enumerate(case["paket"])])
        cur.execute("SELECT setval('case_id_seq', GREATEST((SELECT COALESCE(MAX(NULLIF(substring(id FROM 3), '')::bigint), 0) FROM cases), 1), true)")
    print(f"Seed selesai: {len(products)} produk, {len(cases)} kasus, {len(sources)} sumber.")


if __name__ == "__main__":
    main()
