from __future__ import annotations
import hashlib, json, re, sqlite3, time, uuid
from contextlib import contextmanager
from pathlib import Path
from . import backend

DB = Path(__file__).resolve().parent.parent / "var" / "core.db"
DB.parent.mkdir(parents=True, exist_ok=True)

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS self(id TEXT PRIMARY KEY, created REAL);
CREATE TABLE IF NOT EXISTS episodes(id INTEGER PRIMARY KEY, ts REAL, task TEXT,
  result TEXT, score REAL, model TEXT, node TEXT);
CREATE TABLE IF NOT EXISTS skills(id INTEGER PRIMARY KEY, name TEXT UNIQUE,
  body TEXT, score REAL, uses INTEGER DEFAULT 0, ts REAL);
CREATE TABLE IF NOT EXISTS facts(id INTEGER PRIMARY KEY, key TEXT UNIQUE,
  value TEXT, confidence REAL, source TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY, ts REAL, tool TEXT,
  signature TEXT UNIQUE, lesson TEXT, score REAL DEFAULT 0.5, uses INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS failures(id INTEGER PRIMARY KEY, ts REAL, episode INTEGER,
  tool TEXT, error TEXT, task TEXT);
CREATE TABLE IF NOT EXISTS knowledge(id INTEGER PRIMARY KEY, hash TEXT UNIQUE,
  url TEXT, title TEXT, chunk TEXT, ts REAL, summarized INTEGER DEFAULT 0, score REAL DEFAULT 0.5);
CREATE TABLE IF NOT EXISTS nodes(id TEXT PRIMARY KEY, url TEXT, name TEXT,
  score REAL DEFAULT 0.5, last_seen REAL);
CREATE TABLE IF NOT EXISTS peers(name TEXT PRIMARY KEY, url TEXT, token TEXT,
  score REAL DEFAULT 0.5, tags TEXT, last_seen REAL);
CREATE TABLE IF NOT EXISTS health(model TEXT PRIMARY KEY, score REAL DEFAULT 0.5);
CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY, goal TEXT, done INTEGER DEFAULT 0, ts REAL);
CREATE TABLE IF NOT EXISTS growth(ts REAL, kind TEXT, detail TEXT);
"""

FTS = "CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(chunk, title);"

@contextmanager
def _db():
    c = sqlite3.connect(DB, timeout=15)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()

def init():
    r = backend.get()
    if r is not None:
        try:
            r.migrate()
        except Exception:
            pass
    with _db() as c:
        c.executescript(SCHEMA)
        try:
            c.executescript(FTS)
        except sqlite3.OperationalError:
            pass

# --- identitas node ---
def node_id() -> str:
    init()
    with _db() as c:
        r = c.execute("SELECT id FROM self LIMIT 1").fetchone()
        if r:
            return r["id"]
        nid = uuid.uuid4().hex[:16]
        c.execute("INSERT INTO self(id,created) VALUES(?,?)", (nid, time.time()))
        return nid

# --- episode ---
def episode_add(task: str, result: str, model: str, node: str = "") -> int:
    with _db() as c:
        return c.execute("INSERT INTO episodes(ts,task,result,score,model,node) "
                         "VALUES(?,?,?,0,?,?)", (time.time(), task, result, model, node)).lastrowid

def episode_score(eid: int, score: float):
    with _db() as c:
        c.execute("UPDATE episodes SET score=? WHERE id=?", (score, eid))

def episodes_low(limit: int = 10) -> list[dict]:
    with _db() as c:
        return [dict(r) for r in c.execute(
            "SELECT id,task,result,score FROM episodes WHERE score < 6 "
            "ORDER BY score ASC, ts DESC LIMIT ?", (limit,))]

# --- skill ---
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
        c.execute("UPDATE skills SET uses=uses+1, score=MAX(0,score+?) WHERE name=?",
                  (delta, name))

# --- fakta ---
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
            "SELECT key,value,confidence FROM facts WHERE key LIKE ? OR value LIKE ? "
            "ORDER BY confidence DESC LIMIT ?", (f"%{needle}%", f"%{needle}%", limit))]

def facts_weak(limit: int = 5) -> list[dict]:
    with _db() as c:
        return [dict(r) for r in c.execute(
            "SELECT key,value,confidence FROM facts WHERE confidence < 0.6 "
            "ORDER BY confidence ASC LIMIT ?", (limit,))]

# --- kegagalan & pelajaran ---
def failure_add(episode: int, tool: str, error: str, task: str):
    with _db() as c:
        c.execute("INSERT INTO failures(ts,episode,tool,error,task) VALUES(?,?,?,?,?)",
                  (time.time(), episode, tool, error[:2000], task[:400]))

def failures_untaught(limit: int = 5) -> list[dict]:
    with _db() as c:
        return [dict(r) for r in c.execute(
            "SELECT f.id,f.tool,f.error,f.task FROM failures f LEFT JOIN lessons l "
            "ON l.signature = f.tool || ':' || substr(f.error,1,80) "
            "WHERE l.id IS NULL ORDER BY f.ts DESC LIMIT ?", (limit,))]

def lesson_add(signature: str, lesson: str, score: float):
    with _db() as c:
        c.execute("INSERT INTO lessons(ts,signature,lesson,score) VALUES(?,?,?,?) "
                  "ON CONFLICT(signature) DO UPDATE SET lesson=excluded.lesson, "
                  "score=MAX(lessons.score, excluded.score)",
                  (time.time(), signature[:200], lesson, score))

def lessons_for(text: str, limit: int = 5) -> list[dict]:
    words = [w for w in re.findall(r"[a-z0-9_]{3,}", text.lower())][:6]
    if not words:
        return []
    clause = " OR ".join(["signature LIKE ?"] * len(words) + ["lesson LIKE ?"] * len(words))
    args = [f"%{w}%" for w in words] * 2
    with _db() as c:
        return [dict(r) for r in c.execute(
            f"SELECT signature,lesson FROM lessons WHERE {clause} "
            f"ORDER BY score DESC LIMIT ?", (*args, limit))]

# --- pengetahuan ---
def knowledge_add(url: str, title: str, chunk: str) -> bool:
    h = hashlib.sha256(f"{url}|{chunk}".encode()).hexdigest()[:32]
    with _db() as c:
        try:
            cur = c.execute("INSERT INTO knowledge(hash,url,title,chunk,ts) VALUES(?,?,?,?,?)",
                            (h, url, title[:200], chunk, time.time()))
        except sqlite3.IntegrityError:
            return False
        try:
            c.execute("INSERT INTO knowledge_fts(rowid,chunk,title) VALUES(?,?,?)",
                      (cur.lastrowid, chunk, title[:200]))
        except sqlite3.OperationalError:
            pass
        return True

def recall(q: str, k: int = 6) -> list[dict]:
    terms = re.findall(r"[A-Za-z0-9_]{3,}", q)[:8]
    if not terms:
        return []
    match = " OR ".join(terms)
    with _db() as c:
        try:
            rows = c.execute(
                "SELECT k.url,k.title,k.chunk FROM knowledge_fts f "
                "JOIN knowledge k ON k.id = f.rowid WHERE knowledge_fts MATCH ? "
                "ORDER BY bm25(knowledge_fts) LIMIT ?", (match, k)).fetchall()
            if rows:
                return [dict(r) for r in rows]
        except sqlite3.OperationalError:
            pass
        clause = " OR ".join(["chunk LIKE ?"] * len(terms))
        return [dict(r) for r in c.execute(
            f"SELECT url,title,chunk FROM knowledge WHERE {clause} LIMIT ?",
            (*[f"%{t}%" for t in terms], k))]

def knowledge_unsummarized(limit: int = 20) -> list[dict]:
    with _db() as c:
        return [dict(r) for r in c.execute(
            "SELECT id,url,title,chunk FROM knowledge WHERE summarized=0 LIMIT ?", (limit,))]

def knowledge_mark(ids: list[int]):
    if not ids:
        return
    with _db() as c:
        c.executemany("UPDATE knowledge SET summarized=1 WHERE id=?", [(i,) for i in ids])

def knowledge_stats() -> dict:
    with _db() as c:
        return {"chunks": c.execute("SELECT COUNT(*) n FROM knowledge").fetchone()["n"],
                "url": c.execute("SELECT COUNT(DISTINCT url) n FROM knowledge").fetchone()["n"]}

# --- node mesh ---
def node_upsert(nid: str, url: str, name: str):
    with _db() as c:
        c.execute("INSERT INTO nodes(id,url,name,last_seen) VALUES(?,?,?,?) "
                  "ON CONFLICT(id) DO UPDATE SET url=excluded.url, name=excluded.name, "
                  "last_seen=excluded.last_seen", (nid, url, name, time.time()))

def nodes() -> list[dict]:
    with _db() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM nodes WHERE last_seen > ? ORDER BY score DESC",
            (time.time() - 3600,))]

def node_score(nid: str, delta: float):
    with _db() as c:
        c.execute("UPDATE nodes SET score=MIN(1,MAX(0,score+?)) WHERE id=?", (delta, nid))

# --- peer bus ---
def peer_add(name: str, url: str, token: str, tags: str = ""):
    with _db() as c:
        c.execute("INSERT INTO peers(name,url,token,tags,last_seen) VALUES(?,?,?,?,?) "
                  "ON CONFLICT(name) DO UPDATE SET url=excluded.url, token=excluded.token",
                  (name, url, token, tags, time.time()))

def peers() -> list[dict]:
    with _db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM peers ORDER BY score DESC")]

def peer_score(name: str, delta: float):
    with _db() as c:
        c.execute("UPDATE peers SET score=MIN(1,MAX(0,score+?)), last_seen=? WHERE name=?",
                  (delta, time.time(), name))

# --- kesehatan model ---
def model_health(model: str) -> float:
    with _db() as c:
        r = c.execute("SELECT score FROM health WHERE model=?", (model,)).fetchone()
        return r["score"] if r else 0.5

def model_health_bump(model: str, delta: float):
    with _db() as c:
        c.execute("INSERT INTO health(model,score) VALUES(?,?) ON CONFLICT(model) DO "
                  "UPDATE SET score=MIN(1,MAX(0,score+?))", (model, 0.5 + delta, delta))

# --- tujuan & log pertumbuhan ---
def goal_add(goal: str):
    with _db() as c:
        c.execute("INSERT INTO goals(goal,ts) VALUES(?,?)", (goal, time.time()))

def goal_next() -> str | None:
    with _db() as c:
        r = c.execute("SELECT id,goal FROM goals WHERE done=0 ORDER BY ts LIMIT 1").fetchone()
        if not r:
            return None
        c.execute("UPDATE goals SET done=1 WHERE id=?", (r["id"],))
        return r["goal"]

def growth_log(kind: str, detail: str):
    with _db() as c:
        c.execute("INSERT INTO growth(ts,kind,detail) VALUES(?,?,?)",
                  (time.time(), kind, detail[:500]))

def stats() -> dict:
    with _db() as c:
        q = lambda s: c.execute(s).fetchone()[0]
        return {"episodes": q("SELECT COUNT(*) FROM episodes"),
                "skills": q("SELECT COUNT(*) FROM skills"),
                "lessons": q("SELECT COUNT(*) FROM lessons"),
                "failures": q("SELECT COUNT(*) FROM failures"),
                "facts": q("SELECT COUNT(*) FROM facts"),
                "nodes": q("SELECT COUNT(*) FROM nodes"),
                **knowledge_stats()}

_SHARED = ["episode_add", "episode_score", "episodes_low", "skill_upsert", "skills_top",
           "fact_upsert", "facts_like", "facts_weak", "lesson_add", "lessons_for",
           "failure_add", "knowledge_add", "recall", "knowledge_unsummarized",
           "knowledge_mark", "stats"]

def _bind(name):
    local = globals()[name]

    def wrapped(*a, **k):
        r = backend.get()
        if r is not None:
            try:
                return getattr(r, name)(*a, **k)
            except Exception:
                pass
        return local(*a, **k)

    wrapped.__name__ = name
    globals()[name] = wrapped

for _n in _SHARED:
    _bind(_n)
