import base64
import hashlib
import hmac
import io
import os
import secrets
import sqlite3
import psycopg
from contextlib import contextmanager
from pathlib import Path

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
CATEGORIES = ["Comida", "Ropa", "Joyería / oro", "Celulares y tecnología", "Varios", "Tutorías", "Trabajos universitarios"]
VERSION = "1.1"
COLUMNS = """l.id,l.seller,l.title,l.description,l.price,l.category,l.subject,l.mode,l.unit,
             l.stock,l.paused,l.hidden,l.created,u.name AS shop,u.university,v.name AS campus,u.demo"""
JOIN = " FROM listings l JOIN users u ON u.id=l.seller JOIN universities v ON v.id=u.university "
IntegrityError = (sqlite3.IntegrityError, psycopg.IntegrityError)


@contextmanager
def db():
    url = os.getenv("DATABASE_URL")
    if url:
        from .postgres import Connection
        conn = Connection(url)
        try:
            with conn.raw:
                yield conn
        finally:
            conn.raw.close()
        return
    if os.getenv("RENDER"):
        raise RuntimeError("Configura DATABASE_URL: el disco gratuito de Render no conserva SQLite.")
    path = Path(os.getenv("EU_DATABASE") or ROOT / "data/emprende.sqlite3")
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def initialize():
    with db() as c:
        schema = "schema.postgres.sql" if os.getenv("DATABASE_URL") else "schema.sql"
        c.executescript((ROOT / "server" / schema).read_text())
        # Existing installations predate profile photos; add the column once.
        if os.getenv("DATABASE_URL"):
            exists = c.execute("""SELECT 1 FROM information_schema.columns
                WHERE table_schema=current_schema() AND table_name='users' AND column_name='avatar'""").fetchone()
            if not exists:
                c.execute("ALTER TABLE users ADD COLUMN avatar BYTEA")
        elif "avatar" not in [row[1] for row in c.execute("PRAGMA table_info(users)")]:
            c.execute("ALTER TABLE users ADD COLUMN avatar BLOB")
        for name in ["Universidad de los Llanos", "Universidad Cooperativa", "Universidad Santo Tomás"]:
            c.execute("INSERT OR IGNORE INTO universities(name,city) VALUES(?,?)", (name, "Villavicencio"))


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=3, maxmem=96*1024**2)
    return salt + "." + digest.hex()


def matches(password, stored):
    return "." in stored and hmac.compare_digest(password_hash(password, stored.split(".")[0]), stored)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def session(c, request, roles=(), required=True):
    user = c.execute("""SELECT u.id,u.name,u.role,u.email,u.university,u.phone,
        CASE WHEN u.avatar IS NULL THEN 0 ELSE 1 END AS avatar FROM sessions s
        JOIN users u ON u.id=s.user WHERE s.token=? AND s.expires>unixepoch()""",
        (digest(request.cookies.get("eu_session", "")),)).fetchone()
    if required and not user:
        raise HTTPException(401, "Inicia sesión para continuar.")
    if roles and user["role"] not in roles:
        raise HTTPException(403, "Tu cuenta no tiene permiso para esta acción.")
    return dict(user) if user else None


def listing(c, item, user=None, owner=False):
    row = c.execute("SELECT " + COLUMNS + JOIN + "WHERE l.id=?", (item,)).fetchone()
    mine = row and user and user["id"] == row["seller"]
    moderator = user and user["role"] == "admin"
    if not row or ((row["paused"] or row["hidden"]) and not (mine or moderator)):
        raise HTTPException(404, "Publicación no disponible.")
    if owner and not mine:
        raise HTTPException(403, "Solo el vendedor puede modificar esta publicación.")
    return dict(row)


def photo(value, size=1400, square=False):
    if not value or len(value) > 2800000:
        raise HTTPException(422, "Selecciona una imagen de hasta 2 MB.")
    try:
        raw = base64.b64decode(value, validate=True)
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in ("JPEG", "PNG", "WEBP") or image.width*image.height > 16000000:
                raise ValueError()
            image = ImageOps.exif_transpose(image).convert("RGB")
            if square:
                image = ImageOps.fit(image, (size, size), method=Image.Resampling.LANCZOS)
            else:
                image.thumbnail((size, size))
            output = io.BytesIO()
            image.save(output, "WEBP", quality=85)
            return output.getvalue()
    except (ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError):
        raise HTTPException(422, "Usa una foto JPG, PNG o WebP válida.")
