"""Operaciones compartidas de persistencia, autenticación y procesamiento de imágenes."""

# Biblioteca estándar: codificación, hashes, buffers, entorno y base SQLite local.
import base64
import hashlib
import hmac
import io
import os
import secrets
import sqlite3
import psycopg  # Controlador PostgreSQL usado en producción.
from contextlib import contextmanager
from pathlib import Path

# HTTPException permite devolver errores de negocio con su estado HTTP.
from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError
from dotenv import load_dotenv

# La raíz se calcula desde este módulo, independientemente del directorio de ejecución.
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
CATEGORIES = ["Comida", "Ropa", "Joyería / oro", "Celulares y tecnología", "Varios", "Tutorías", "Trabajos universitarios"]
VERSION = "1.1"  # Versión de los términos que queda registrada al aceptar el registro.
# Solo se seleccionan datos públicos: ni contraseñas, ni teléfonos, ni bytes de fotos.
COLUMNS = """l.id,l.seller,l.title,l.description,l.price,l.category,l.subject,l.mode,l.unit,
             l.stock,l.paused,l.hidden,l.deleted_at,l.created,u.name AS shop,u.university,v.name AS campus,u.demo"""
JOIN = " FROM listings l JOIN users u ON u.id=l.seller JOIN universities v ON v.id=u.university "
# Permite manejar restricciones duplicadas con el mismo bloque except en ambos motores.
IntegrityError = (sqlite3.IntegrityError, psycopg.IntegrityError)


@contextmanager
def db():
    """Entrega una conexión transaccional y la libera incluso si ocurre una excepción."""
    url = os.getenv("DATABASE_URL")
    if url:
        # Se lee el pool actual: su instancia se crea en el ciclo de vida de FastAPI.
        from .postgres import Connection, pool
        if pool is not None:
            # El contexto confirma al salir correctamente y revierte si hay un error.
            with pool.connection() as raw:
                yield Connection(url, raw)
            return
        # Comandos de consola y pruebas pueden usar el adaptador sin arrancar FastAPI.
        conn = Connection(url)
        try:
            with conn.raw:
                yield conn
        finally:
            conn.raw.close()
        return
    if os.getenv("RENDER"):
        # El disco del servicio no es un respaldo persistente para SQLite.
        raise RuntimeError("Configura DATABASE_URL: el disco gratuito de Render no conserva SQLite.")
    path = Path(os.getenv("EU_DATABASE") or ROOT / "data/emprende.sqlite3")
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    # SQLite necesita activar las claves foráneas en cada conexión.
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def initialize():
    """Crea el esquema y aplica ampliaciones pequeñas sin borrar datos existentes."""
    with db() as c:
        schema = "schema.postgres.sql" if os.getenv("DATABASE_URL") else "schema.sql"
        c.executescript((ROOT / "server" / schema).read_text())
        # Las instalaciones antiguas pueden no tener avatar: se agrega una sola vez.
        if os.getenv("DATABASE_URL"):
            exists = c.execute("""SELECT 1 FROM information_schema.columns
                WHERE table_schema=current_schema() AND table_name='users' AND column_name='avatar'""").fetchone()
            if not exists:
                c.execute("ALTER TABLE users ADD COLUMN avatar BYTEA")
        elif "avatar" not in [row[1] for row in c.execute("PRAGMA table_info(users)")]:
            c.execute("ALTER TABLE users ADD COLUMN avatar BLOB")
        if os.getenv("DATABASE_URL"):
            c.execute("ALTER TABLE listings ADD COLUMN IF NOT EXISTS thumb BYTEA")
        elif "thumb" not in [row[1] for row in c.execute("PRAGMA table_info(listings)")]:
            c.execute("ALTER TABLE listings ADD COLUMN thumb BLOB")
        additions = {
            "users": {"email_verified":"INTEGER NOT NULL DEFAULT 0", "mfa_secret":"TEXT NOT NULL DEFAULT ''", "mfa_last":"BIGINT NOT NULL DEFAULT -1"},
            "sessions": {"id":"TEXT NOT NULL DEFAULT ''", "agent":"TEXT NOT NULL DEFAULT ''", "created":"BIGINT NOT NULL DEFAULT 0", "mfa":"INTEGER NOT NULL DEFAULT 0"},
            "listings": {"deleted_at":"BIGINT"},
        }
        for table, columns in additions.items():
            existing = [] if os.getenv("DATABASE_URL") else [r[1] for r in c.execute("PRAGMA table_info("+table+")")]
            for name, definition in columns.items():
                if os.getenv("DATABASE_URL"):
                    c.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {name} {definition}")
                elif name not in existing:
                    c.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
        for row in c.execute("SELECT token FROM sessions WHERE id=''").fetchall():
            c.execute("UPDATE sessions SET id=? WHERE token=?",(secrets.token_urlsafe(18),row[0]))
        # INSERT OR IGNORE hace que repetir la inicialización no duplique universidades.
        for name in ["Universidad de los Llanos", "Universidad Cooperativa", "Universidad Santo Tomás"]:
            c.execute("INSERT OR IGNORE INTO universities(name,city) VALUES(?,?)", (name, "Villavicencio"))


def password_hash(password, salt=None):
    """Genera sal.hash con scrypt; con una sal conocida permite verificar una contraseña."""
    # Una sal aleatoria impide que contraseñas iguales produzcan el mismo valor guardado.
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=3, maxmem=96*1024**2)
    return salt + "." + digest.hex()


def matches(password, stored):
    # compare_digest evita una comparación de texto que termine en el primer carácter distinto.
    return "." in stored and hmac.compare_digest(password_hash(password, stored.split(".")[0]), stored)


def digest(text):
    # Para tokens aleatorios se conserva SHA-256, no el secreto que recibe el cliente.
    return hashlib.sha256(text.encode()).hexdigest()


def session(c, request, roles=(), required=True):
    """Resuelve la cookie, comprueba vencimiento y, si se indica, restringe los roles."""
    # La consulta solo devuelve información del perfil, nunca el hash de la contraseña.
    user = c.execute("""SELECT u.id,u.name,u.role,u.email,u.university,u.phone,u.email_verified,
        CASE WHEN u.mfa_secret='' THEN 0 ELSE 1 END AS mfa_enabled,s.mfa AS mfa_authenticated,
        CASE WHEN u.avatar IS NULL THEN 0 ELSE 1 END AS avatar FROM sessions s
        JOIN users u ON u.id=s.user WHERE s.token=? AND s.expires>unixepoch()""",
        (digest(request.cookies.get("eu_session", "")),)).fetchone()
    if required and not user:
        # 401: falta una sesión válida. 403, más abajo: existe, pero no tiene ese rol.
        raise HTTPException(401, "Inicia sesión para continuar.")
    if roles and user["role"] not in roles:
        raise HTTPException(403, "Tu cuenta no tiene permiso para esta acción.")
    if roles and user["role"] == "admin" and not user["mfa_authenticated"]:
        raise HTTPException(403, "Configura el segundo factor desde Seguridad e inicia sesión de nuevo para administrar.")
    return dict(user) if user else None


def listing(c, item, user=None, owner=False):
    """Obtiene una publicación respetando su visibilidad y la propiedad opcional."""
    row = c.execute("SELECT " + COLUMNS + JOIN + "WHERE l.id=?", (item,)).fetchone()
    mine = row and user and user["id"] == row["seller"]
    # El dueño y administración pueden inspeccionar una publicación no pública.
    moderator = user and user["role"] == "admin"
    if not row or row["deleted_at"] is not None or ((row["paused"] or row["hidden"]) and not (mine or moderator)):
        raise HTTPException(404, "Publicación no disponible.")
    if owner and not mine:
        raise HTTPException(403, "Solo el vendedor puede modificar esta publicación.")
    return dict(row)


def thumbnail(raw):
    """Reduce una foto ya validada para las tarjetas, conservando su proporción."""
    with Image.open(io.BytesIO(raw)) as image:
        image.thumbnail((480,480))
        output = io.BytesIO()  # El resultado se construye en memoria, sin archivo temporal.
        image.save(output, "WEBP", quality=78)
        return output.getvalue()


def photo(value, size=1400, square=False):
    """Valida base64 e imagen, corrige orientación y devuelve bytes WebP normalizados."""
    # El límite de base64 es mayor que el binario porque esa codificación ocupa más espacio.
    if not value or len(value) > 2800000:
        raise HTTPException(422, "Selecciona una imagen de hasta 2 MB.")
    try:
        raw = base64.b64decode(value, validate=True)  # Rechaza caracteres ajenos a base64.
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in ("JPEG", "PNG", "WEBP") or image.width*image.height > 16000000:
                # Se limita tanto el formato como los píxeles que se deben decodificar.
                raise ValueError()
            image = ImageOps.exif_transpose(image).convert("RGB")  # Corrige fotos giradas del móvil.
            if square:
                # Los avatares se recortan a cuadrado; las publicaciones conservan proporción.
                image = ImageOps.fit(image, (size, size), method=Image.Resampling.LANCZOS)
            else:
                image.thumbnail((size, size))
            output = io.BytesIO()
            image.save(output, "WEBP", quality=85)
            return output.getvalue()
    except (ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError):
        # Los detalles del decodificador no se exponen al usuario de la API.
        raise HTTPException(422, "Usa una foto JPG, PNG o WebP válida.")
