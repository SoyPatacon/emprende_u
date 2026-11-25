"""PostgreSQL connection adapter for the directory's parameterized SQL."""
import re

import psycopg
from psycopg.rows import dict_row


class Row(dict):
    def __getitem__(self, key):
        return list(self.values())[key] if isinstance(key, int) else super().__getitem__(key)


class Result:
    def __init__(self, cursor, inserted=False):
        self.rowcount = cursor.rowcount
        self.rows = [Row(row) for row in cursor.fetchall()] if cursor.description else []
        self.lastrowid = self.rows[0][0] if inserted and self.rows else None

    def fetchone(self):
        return self.rows.pop(0) if self.rows else None

    def fetchall(self):
        rows, self.rows = self.rows, []
        return rows

    def __iter__(self):
        return iter(self.rows)


class Connection:
    def __init__(self, url):
        self.raw = psycopg.connect(url, row_factory=dict_row, connect_timeout=10)

    def execute(self, sql, params=()):
        if sql == 'BEGIN IMMEDIATE':
            sql = 'LOCK TABLE listings, reports IN SHARE ROW EXCLUSIVE MODE'
        ignore = 'INSERT OR IGNORE' in sql
        sql = sql.replace('INSERT OR IGNORE', 'INSERT').replace('unixepoch()', 'CAST(EXTRACT(EPOCH FROM CURRENT_TIMESTAMP) AS BIGINT)')
        sql = sql.replace('count=count+1', 'count=attempts.count+1')
        sql = sql.replace('r.rowid', 'r.created')
        sql = sql.replace("instr(lower(l.title || ' ' || l.description || ' ' || l.subject || ' ' || u.name),lower(?))", "strpos(lower(l.title || ' ' || l.description || ' ' || l.subject || ' ' || u.name),lower(?))")
        sql = re.sub(r'\buser\b', '"user"', sql)
        sql = sql.replace('?', '%s')
        if ignore:
            sql += ' ON CONFLICT DO NOTHING'
        inserted = bool(re.match(r'INSERT INTO (users|listings|universities|reports|notices)\b', sql))
        if inserted:
            sql += ' RETURNING id'
        return Result(self.raw.execute(sql, tuple(int(v) if isinstance(v, bool) else v for v in params)), inserted)

    def executescript(self, sql):
        for statement in sql.split(';'):
            if statement.strip():
                self.raw.execute(statement)
