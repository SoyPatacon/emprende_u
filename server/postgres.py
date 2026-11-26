"""Adapta a PostgreSQL las consultas parametrizadas utilizadas por el directorio."""
# re identifica patrones concretos de las consultas escritas en este proyecto.
import re

import psycopg
from psycopg.rows import dict_row  # Devuelve columnas por nombre en lugar de tuplas simples.
from psycopg_pool import ConnectionPool

pool = None  # Se crea al iniciar FastAPI y se cierra al terminar el servicio.


def open_pool(url):
    # Un pool pequeño reutiliza conexiones sin agotar las disponibles en Supabase.
    global pool
    # Desactivar prepared statements permite trabajar también con poolers transaccionales.
    pool = ConnectionPool(url, min_size=1, max_size=5, timeout=10,
                          kwargs={"row_factory":dict_row,"connect_timeout":10,"prepare_threshold":None})


def close_pool():
    # Libera conexiones y trabajadores del pool durante el apagado del servidor.
    global pool
    if pool is not None:
        pool.close()
        pool = None


class Row(dict):
    """Conserva acceso por nombre y por posición, como sqlite3.Row."""
    def __getitem__(self, key):
        return list(self.values())[key] if isinstance(key, int) else super().__getitem__(key)


class Result:
    """Normaliza el cursor para que las rutas usen fetchone, fetchall y lastrowid."""
    def __init__(self, cursor, inserted=False):
        self.rowcount = cursor.rowcount
        # UPDATE sin RETURNING no tiene columnas que leer: description es None.
        self.rows = [Row(row) for row in cursor.fetchall()] if cursor.description else []
        self.lastrowid = self.rows[0][0] if inserted and self.rows else None

    def fetchone(self):
        # Consumir la primera fila conserva la semántica de un cursor tradicional.
        return self.rows.pop(0) if self.rows else None

    def fetchall(self):
        # Se vacía el buffer para no devolver de nuevo filas que ya fueron consumidas.
        rows, self.rows = self.rows, []
        return rows

    def __iter__(self):
        return iter(self.rows)


class Connection:
    """Envuelve una conexión propia o prestada por el pool; db() gestiona su duración."""
    def __init__(self, url, raw=None):
        self.raw = raw if raw is not None else psycopg.connect(url, row_factory=dict_row, connect_timeout=10)

    def execute(self, sql, params=()):
        # Solo se traducen las construcciones conocidas, no SQL arbitrario.
        if sql == 'BEGIN IMMEDIATE':
            # Serializa las modificaciones que comparan estado previo y generan avisos.
            sql = 'LOCK TABLE listings, reports IN SHARE ROW EXCLUSIVE MODE'
        ignore = 'INSERT OR IGNORE' in sql
        # Equivalencias de funciones, parámetros y nombres reservados de ambos motores.
        sql = sql.replace('INSERT OR IGNORE', 'INSERT').replace('unixepoch()', 'CAST(EXTRACT(EPOCH FROM CURRENT_TIMESTAMP) AS BIGINT)')
        sql = sql.replace('count=count+1', 'count=attempts.count+1')
        sql = sql.replace('r.rowid', 'r.created')
        sql = sql.replace("instr(lower(l.title || ' ' || l.description || ' ' || l.subject || ' ' || u.name),lower(?))", "strpos(lower(l.title || ' ' || l.description || ' ' || l.subject || ' ' || u.name),lower(?))")
        sql = re.sub(r'\buser\b', '"user"', sql)
        # Los valores se pasan por separado: no se interpolan dentro del texto SQL.
        sql = sql.replace('?', '%s')
        if ignore:
            sql += ' ON CONFLICT DO NOTHING'
        inserted = bool(re.match(r'INSERT INTO (users|listings|universities|reports|notices)\b', sql))
        if inserted:
            # PostgreSQL devuelve el id generado con RETURNING, en lugar de lastrowid.
            sql += ' RETURNING id'
        return Result(self.raw.execute(sql, tuple(int(v) if isinstance(v, bool) else v for v in params)), inserted)

    def executescript(self, sql):
        # Los esquemas del proyecto contienen sentencias simples separadas por punto y coma.
        for statement in sql.split(';'):
            if statement.strip():
                self.raw.execute(statement)
