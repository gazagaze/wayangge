from __future__ import annotations
import sqlite3, time
from contextlib import contextmanager
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "var" / "core.db"
DB.parent.mkdir(parents=True, exist_ok=True)

SCHEMA = """
CREATE TABLE IF NOT EXISTS episodes(id INTEGER PRIMARY KEY, ts REAL, task TEXT,
  result TEXT, score REAL, model TEXT);
CREATE TABLE IF NOT EXISTS skills(id INTEGER PRIMARY KEY, name TEXT UNIQUE,
  body TEXT, score REAL, uses INTEGER DEFAULT 0, ts REAL);
CREATE TABLE IF NOT EXISTS facts(id INTEGER PRIMARY KEY, key TEXT UNIQUE,
  value TEXT, confidence REAL, source TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS peers(name TEXT PRIMARY KEY, url TEXT, token TEXT,
  score REAL DEFAULT 0.5, tags TEXT, last_seen REAL);
CREATE TABLE IF NOT EXISTS health(model TEXT PRIMARY KEY, score REAL DEFAULT 0.5);
"""

@contextmanager
def _db():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()

def init():
    with _db() as c:
        c.executescript(SCHEMA)

def episode_add(task: str, result: str, model: str) -> int:
    with _db() as c:
        return c.execute("INSERT INTO episodes(ts,task,result,score,model) VALUES(?,?,?,0,?)",
                         (time.time(), task, result, model)).lastrowid

def episode_score(eid: int, score: float):
    with _db() as c:
        c.execute("UPDATE episodes SET score=? WHERE id=?", (score, eid))

def skill_upsert(name: str, body: str, score: float):
    with _db() as c:
        row = c.execute("SELECT id,score FROM skills WHERE name=?", (name,)).fetchone()
        if row:
            c.execute("UPDATE skills SET score=?, body=?, ts=? WHERE id=?",
                      (max(row["score"], score) * 0.5 + score * 0.5, body, time.time(), row["id"]))
        else:
            c.execute("INSERT INTO skills(name,body,score,ts) VALUES(?,?,?,?)",
                      (name, body, score, time.time()))

def skills_top(n: int = 12) -> list[dict]:
    with _db() as c:
        return [dict(r) for r in c.execute(
            "SELECT name,body,score FROM skills ORDER BY score DESC LIMIT ?", (n,))]

def skill_touch(name: str, delta: float):
    with _db() as c:
        c.execute("UPDATE skills SET uses=uses+1, score=MAX(0, score+?) WHERE name=?",
                  (delta, name))

def fact_upsert(key: str, value: str, confidence: float, source: str):
    with _db() as c:
        c.execute("""INSERT INTO facts(key,value,confidence,source,ts) VALUES(?,?,?,?,?)
                     ON CONFLICT(key) DO UPDATE SET
                       value=CASE WHEN excluded.confidence >= facts.confidence
                                  THEN excluded.value ELSE facts.value END,
                       confidence=MAX(facts.confidence, excluded.confidence),
                       ts=excluded.ts""",
                  (key, value, confidence, source, time.time()))

def facts_like(needle: str, limit: int = 8) -> list[dict]:
    with _db() as c:
        return [dict(r) for r in c.execute(
            "SELECT key,value,confidence FROM facts WHERE key LIKE ? "
            "OR value LIKE ? ORDER BY confidence DESC LIMIT ?",
            (f"%{needle}%", f"%{needle}%", limit))]

def model_health(model: str) -> float:
    with _db() as c:
        r = c.execute("SELECT score FROM health WHERE model=?", (model,)).fetchone()
        return r["score"] if r else 0.5

def model_health_bump(model: str, delta: float):
    with _db() as c:
        c.execute("INSERT INTO health(model,score) VALUES(?,?) ON CONFLICT(model) DO "
                  "UPDATE SET score=MIN(1,MAX(0,score+?))", (model, 0.5 + delta, delta))

def peer_add(name: str, url: str, token: str, tags: str = ""):
    with _db() as c:
        c.execute("INSERT INTO peers(name,url,token,tags,last_seen) VALUES(?,?,?,?,?) "
                  "ON CONFLICT(name) DO UPDATE SET url=excluded.url, token=excluded.token, "
                  "tags=excluded.tags", (name, url, token, tags, time.time()))

def peers() -> list[dict]:
    with _db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM peers ORDER BY score DESC")]

def peer_score(name: str, delta: float):
    with _db() as c:
        c.execute("UPDATE peers SET score=MIN(1,MAX(0,score+?)), last_seen=? WHERE name=?",
                  (delta, time.time(), name))