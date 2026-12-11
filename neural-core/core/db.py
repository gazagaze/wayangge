from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "var" / "core.db"
DB.parent.mkdir(parents=True, exist_ok=True)

MIGRATIONS = [
 (1, """
CREATE TABLE IF NOT EXISTS schema_version(v INTEGER);
CREATE TABLE IF NOT EXISTS episodes(id INTEGER PRIMARY KEY, ts REAL, task TEXT, result TEXT, score REAL, model TEXT);
CREATE TABLE IF NOT EXISTS skills(id INTEGER PRIMARY KEY, name TEXT UNIQUE, body TEXT, score REAL, uses INTEGER DEFAULT 0, ts REAL);
CREATE TABLE IF NOT EXISTS facts(id INTEGER PRIMARY KEY, key TEXT UNIQUE, value TEXT, confidence REAL, source TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS health(model TEXT PRIMARY KEY, score REAL DEFAULT 0.5);
CREATE TABLE IF NOT EXISTS nodes(name TEXT PRIMARY KEY, url TEXT, token TEXT, caps TEXT, kind TEXT, score REAL DEFAULT 0.5, last_seen REAL);
CREATE TABLE IF NOT EXISTS knowledge(id INTEGER PRIMARY KEY, key TEXT, body TEXT, url TEXT, source_kind TEXT, hash TEXT UNIQUE, confidence REAL DEFAULT 0.5, uses INTEGER DEFAULT 0, ts REAL);
CREATE TABLE IF NOT EXISTS failures(id INTEGER PRIMARY KEY, sig TEXT UNIQUE, sample TEXT, tool TEXT, fix TEXT, resolved INTEGER DEFAULT 0, hits INTEGER DEFAULT 1, ts REAL);
CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY, sig TEXT, lesson TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS growth(id INTEGER PRIMARY KEY, kind TEXT, detail TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS capabilities(name TEXT PRIMARY KEY, granted INTEGER DEFAULT 0, note TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS features(name TEXT PRIMARY KEY, ok INTEGER);
"""),
]

def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB, timeout=20)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA busy_timeout=8000")
    return c

@contextmanager
def tx():
    c = _conn()
    try:
        yield c
        c.commit()
    finally:
        c.close()

_fts_cache: bool | None = None

def has_fts() -> bool:
    global _fts_cache
    if _fts_cache is not None:
        return _fts_cache
    try:
        with tx() as c:
            r = c.execute("SELECT ok FROM features WHERE name='fts'").fetchone()
            if r:
                _fts_cache = bool(r["ok"])
                return _fts_cache
            c.execute("CREATE VIRTUAL TABLE knowledge_fts USING fts5(key, body)")
            c.execute("INSERT INTO features(name,ok) VALUES('fts',1)")
            _fts_cache = True
    except sqlite3.OperationalError:
        with tx() as c:
            c.execute("INSERT OR REPLACE INTO features(name,ok) VALUES('fts',0)")
        _fts_cache = False
    return _fts_cache

def init():
    with tx() as c:
        cur = 0
        try:
            row = c.execute("SELECT MAX(v) m FROM schema_version").fetchone()
            cur = row["m"] or 0
        except sqlite3.OperationalError:
            pass
        for v, sql in MIGRATIONS:
            if v > cur:
                c.executescript(sql)
                c.execute("INSERT INTO schema_version(v) VALUES(?)", (v,))
    has_fts()
