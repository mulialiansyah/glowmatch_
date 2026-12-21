"""Adapter PostgreSQL opsional untuk GlowMatch.

DATABASE_URL dapat berupa connection string Neon biasa maupun pooled connection
string. Modul ini tidak membuka koneksi bila variabel tersebut tidak disetel.
"""
import json
import os
from contextlib import contextmanager

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

try:  # Mode JSON tetap bisa berjalan meski psycopg belum diinstal lokal.
    import psycopg
except ImportError:  # pragma: no cover - bergantung konfigurasi deployment
    psycopg = None


def enabled():
    return bool(DATABASE_URL)


@contextmanager
def connection():
    if not enabled():
        raise RuntimeError("DATABASE_URL tidak disetel")
    if psycopg is None:
        raise RuntimeError("psycopg belum diinstal; jalankan pip install -r requirements.txt")
    # Neon pooled URL (mis. hostname -pooler) didukung langsung oleh psycopg.
    with psycopg.connect(DATABASE_URL, connect_timeout=8) as conn:
        yield conn


SCHEMA = """
CREATE SEQUENCE IF NOT EXISTS case_id_seq;
CREATE TABLE IF NOT EXISTS data_sources (
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    kind TEXT,
    allowed_use TEXT,
    note TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    nama TEXT NOT NULL,
    merek TEXT NOT NULL,
    kategori TEXT NOT NULL,
    harga INTEGER NOT NULL CHECK (harga >= 0),
    stok INTEGER NOT NULL DEFAULT 0,
    kulit JSONB NOT NULL DEFAULT '[]'::jsonb,
    coverage REAL,
    finish TEXT,
    undertone JSONB NOT NULL DEFAULT '[]'::jsonb,
    tier INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS cases (
    id TEXT PRIMARY KEY DEFAULT ('K-' || lpad(nextval('case_id_seq')::text, 3, '0')),
    profile JSONB NOT NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    source_id TEXT NOT NULL DEFAULT 'feedback_consent',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT cases_source_fk FOREIGN KEY (source_id) REFERENCES data_sources(id)
);
CREATE TABLE IF NOT EXISTS case_items (
    case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    product_id TEXT NOT NULL REFERENCES products(id),
    position INTEGER NOT NULL,
    PRIMARY KEY (case_id, product_id),
    UNIQUE (case_id, position)
);
INSERT INTO data_sources (id,label,kind,allowed_use,note)
VALUES ('feedback_consent','Feedback dengan persetujuan','feedback','pembelajaran kasus berikutnya',
        'Tidak menyimpan isi percakapan atau identitas pengguna.')
ON CONFLICT (id) DO NOTHING;
CREATE INDEX IF NOT EXISTS cases_profile_idx ON cases USING GIN (profile);
CREATE INDEX IF NOT EXISTS case_items_product_idx ON case_items (product_id);
"""


def ensure_schema():
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA)


def _as_json(value):
    return json.loads(value) if isinstance(value, str) else value


def load_products():
    with connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id,nama,merek,kategori,harga,stok,kulit,coverage,finish,undertone,tier FROM products ORDER BY id")
        cols = [d.name for d in cur.description]
        return [{k: _as_json(v) for k, v in zip(cols, row)} for row in cur.fetchall()]


def load_cases():
    with connection() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT c.id,c.profile,c.rating,c.source_id,
                   COALESCE(array_agg(ci.product_id ORDER BY ci.position)
                            FILTER (WHERE ci.product_id IS NOT NULL), '{}') AS paket
            FROM cases c LEFT JOIN case_items ci ON ci.case_id=c.id
            GROUP BY c.id,c.profile,c.rating,c.source_id ORDER BY c.id
        """)
        return [{"id": row[0], "profil": _as_json(row[1]), "rating": row[2],
                 "sumber": row[3], "paket": list(row[4])} for row in cur.fetchall()]


def load_sources():
    with connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id,label,kind,allowed_use,note,metadata FROM data_sources ORDER BY id")
        return {row[0]: {"label": row[1], "jenis": row[2], "dapat_dipakai_untuk": row[3],
                         "catatan": row[4], **(_as_json(row[5]) or {})} for row in cur.fetchall()}


_PRODUCT_COLUMNS = "id,nama,merek,kategori,harga,stok,kulit,coverage,finish,undertone,tier"


def _product_row(row):
    return {k: _as_json(v) for k, v in zip(_PRODUCT_COLUMNS.split(","), row)}


def create_product(product):
    """Simpan produk baru dan buat ID P-XX berikutnya di transaksi PostgreSQL."""
    with connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext('glowmatch_products'))")
        cur.execute("SELECT COALESCE(MAX(NULLIF(regexp_replace(id, '\\D', '', 'g'), '')::int), 0) + 1 FROM products")
        product_id = f"P-{cur.fetchone()[0]:02d}"
        cur.execute(f"""INSERT INTO products ({_PRODUCT_COLUMNS})
            VALUES (%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s::jsonb,%s) RETURNING {_PRODUCT_COLUMNS}""",
                    (product_id, product["nama"], product["merek"], product["kategori"], product["harga"],
                     product["stok"], json.dumps(product["kulit"]), product["coverage"], product["finish"],
                     json.dumps(product["undertone"]), product["tier"]))
        return _product_row(cur.fetchone())


def update_product(product_id, product):
    with connection() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE products SET nama=%s,merek=%s,kategori=%s,harga=%s,stok=%s,kulit=%s::jsonb,
            coverage=%s,finish=%s,undertone=%s::jsonb,tier=%s WHERE id=%s RETURNING {_PRODUCT_COLUMNS}""",
                    (product["nama"], product["merek"], product["kategori"], product["harga"], product["stok"],
                     json.dumps(product["kulit"]), product["coverage"], product["finish"],
                     json.dumps(product["undertone"]), product["tier"], product_id))
        row = cur.fetchone()
        return _product_row(row) if row else None


def product_case_references(ids):
    if not ids:
        return {}
    with connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT product_id, COUNT(*) FROM case_items WHERE product_id = ANY(%s) GROUP BY product_id", (ids,))
        return dict(cur.fetchall())


def delete_products(ids):
    """Hapus hanya produk yang tidak dipakai case_items; laporkan produk terlindungi."""
    if not ids:
        return {"deleted": [], "blocked": {}}
    with connection() as conn, conn.cursor() as cur:
        refs = product_case_references(ids)
        allowed = [pid for pid in ids if pid not in refs]
        if allowed:
            cur.execute("DELETE FROM products WHERE id = ANY(%s) RETURNING id", (allowed,))
            deleted = [row[0] for row in cur.fetchall()]
        else:
            deleted = []
        return {"deleted": deleted, "blocked": refs}


def status():
    if not enabled():
        return {"backend": "json", "writable": os.access(os.path.join(os.path.dirname(__file__), "..", "data"), os.W_OK)}
    try:
        ensure_schema()
        return {"backend": "postgres", "writable": True}
    except Exception as exc:  # jangan bocorkan connection string
        return {"backend": "postgres", "writable": False, "error": type(exc).__name__}


def retain_case(profile, paket_ids, rating, source="feedback_consent"):
    """Retain PostgreSQL dalam satu transaksi dan lock advisory anti-duplikat."""
    payload = json.dumps(profile, ensure_ascii=False, sort_keys=True)
    expected = sorted(paket_ids)
    try:
        with connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(hashtext('glowmatch_retain'))")
            cur.execute("""
                SELECT c.id, array_agg(ci.product_id ORDER BY ci.product_id)
                FROM cases c JOIN case_items ci ON ci.case_id=c.id
                WHERE c.profile=%s::jsonb GROUP BY c.id
            """, (payload,))
            if any(list(row[1]) == expected for row in cur.fetchall()):
                return {"tersimpan": False, "alasan": "duplikat", "persisten": True}
            cur.execute("INSERT INTO cases (profile,rating,source_id) VALUES (%s::jsonb,%s,%s) RETURNING id",
                        (payload, rating, source))
            case_id = cur.fetchone()[0]
            cur.executemany("INSERT INTO case_items (case_id,product_id,position) VALUES (%s,%s,%s)",
                            [(case_id, pid, pos) for pos, pid in enumerate(paket_ids)])
        return {"tersimpan": True, "id": case_id, "persisten": True}
    except Exception as exc:
        return {"tersimpan": False, "alasan": "storage_unavailable", "persisten": False,
                "detail": type(exc).__name__}
