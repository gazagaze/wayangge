"""Backend penyimpanan bersama. sqlite tetap lokal; postgres/mysql/hub untuk otak terpusat."""
from __future__ import annotations

import hashlib, json, os, re
from urllib.parse import urlsplit
import httpx

BACKEND = os.environ.get("DB_BACKEND", "sqlite").strip().lower()
DSN = os.environ.get("DB_DSN", "")
HUB = os.environ.get("CF_HUB_URL", "").rstrip("/")
HUB_TOKEN = os.environ.get("CF_HUB_TOKEN", "")

_TERMS = re.compile(r"[A-Za-z0-9_]{3,}")

def _terms(q: str, n: int = 8) -> list[str]:
    return _TERMS.findall(q)[:n]

class Remote:
    dialect = "pg"

    def __init__(self):
        self._conn = None

    # --- koneksi ---
    def conn(self):
        if self._conn is not None:
            return self._conn
        if self.dialect == "pg":
            import psycopg
            self._conn = psycopg.connect(DSN, autocommit=True, connect_timeout=15)
        else:
            import pymysql
            u = urlsplit(DSN)
            self._conn = pymysql.connect(host=u.hostname, port=u.port or 3306,
                                         user=u.username, password=u.password,
                                         database=u.path.lstrip("/"), autocommit=True,
                                         connect_timeout=15)
        return self._conn

    def reset(self):
        try:
            if self._conn:
                self._conn.close()
        except Exception:
            pass
        self._conn = None

    def _q(self, sql: str, params: tuple = ()):
        try:
            c = self.conn()
            with c.cursor() as cur:
                cur.execute(sql, params)
                try:
                    return cur.fetchall()
                except Exception:
                    return []
        except Exception:
            self.reset()
            c = self.conn()
            with c.cursor() as cur:
                cur.execute(sql, params)
                try:
                    return cur.fetchall()
                except Exception:
                    return []

    def _x(self, sql: str, params: tuple = ()):
        return self._q(sql, params)

    # --- migrasi ---
    def migrate(self):
        base = os.path.dirname(os.path.dirname(__file__))
        f = "schema_pg.sql" if self.dialect == "pg" else "schema_mysql.sql"
        sql = open(os.path.join(base, "config", f)).read()
        for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
            try:
                self._x(stmt)
            except Exception:
                pass

    def ping(self) -> bool:
        try:
            self._q("SELECT 1")
            return True
        except Exception:
            return False

    # --- episode ---
    def episode_add(self, task, result, model, node=""):
        rows = self._q("INSERT INTO episodes(ts,task,result,score,model,node) "
                       "VALUES(EXTRACT(EPOCH FROM NOW())::float8,%s,%s,0,%s,%s) RETURNING id"
                       if self.dialect == "pg" else
                       "INSERT INTO episodes(ts,task,result,score,model,node) "
                       "VALUES(UNIX_TIMESTAMP(),%s,%s,0,%s,%s)",
                       (task, result, model, node))
        return rows[0][0] if rows else 0

    def episode_score(self, eid, score):
        self._x("UPDATE episodes SET score=%s WHERE id=%s", (score, eid))

    def episodes_low(self, limit=10):
        return [{"task": r[0], "result": r[1], "score": r[2]} for r in self._q(
            "SELECT task,result,score FROM episodes WHERE score<6 ORDER BY score LIMIT %s",
            (limit,))]

    # --- skill ---
    def skill_upsert(self, name, body, score):
        if self.dialect == "pg":
            self._x("""INSERT INTO skills(name,body,score,ts)
                       VALUES(%s,%s,%s,EXTRACT(EPOCH FROM NOW()))
                       ON CONFLICT(name) DO UPDATE SET body=EXCLUDED.body,
                         score=GREATEST(skills.score, EXCLUDED.score), ts=EXCLUDED.ts""",
                    (name, body, score))
        else:
            self._x("""INSERT INTO skills(name,body,score,ts) VALUES(%s,%s,%s,UNIX_TIMESTAMP())
                       ON DUPLICATE KEY UPDATE body=VALUES(body),
                         score=GREATEST(score,VALUES(score)), ts=VALUES(ts)""",
                    (name, body, score))

    def skills_top(self, n=12):
        return [{"name": r[0], "body": r[1], "score": r[2]} for r in self._q(
            "SELECT name,body,score FROM skills ORDER BY score DESC LIMIT %s", (n,))]

    # --- fakta ---
    def fact_upsert(self, key, value, confidence, source):
        if self.dialect == "pg":
            self._x("""INSERT INTO facts(key,value,confidence,source,ts)
                       VALUES(%s,%s,%s,%s,EXTRACT(EPOCH FROM NOW()))
                       ON CONFLICT(key) DO UPDATE SET
                         value=CASE WHEN EXCLUDED.confidence>=facts.confidence
                                    THEN EXCLUDED.value ELSE facts.value END,
                         confidence=GREATEST(facts.confidence,EXCLUDED.confidence),
                         ts=EXCLUDED.ts""", (key, value, confidence, source))
        else:
            kh = hashlib.sha256(key.encode()).hexdigest()[:32]
            self._x("""INSERT INTO facts(key_hash,`key`,value,confidence,source,ts)
                       VALUES(%s,%s,%s,%s,%s,UNIX_TIMESTAMP())
                       ON DUPLICATE KEY UPDATE value=IF(VALUES(confidence)>=confidence,
                         VALUES(value),value),
                         confidence=GREATEST(confidence,VALUES(confidence)), ts=VALUES(ts)""",
                    (kh, key, value, confidence, source))

    def facts_like(self, needle, limit=8):
        pat = f"%{needle}%"
        col = "key" if self.dialect == "pg" else "`key`"
        return [{"key": r[0], "value": r[1], "confidence": r[2]} for r in self._q(
            f"SELECT {col},value,confidence FROM facts WHERE {col} LIKE %s OR value LIKE %s "
            f"ORDER BY confidence DESC LIMIT %s", (pat, pat, limit))]

    def facts_weak(self, limit=5):
        col = "key" if self.dialect == "pg" else "`key`"
        return [{"key": r[0], "value": r[1], "confidence": r[2]} for r in self._q(
            f"SELECT {col},value,confidence FROM facts WHERE confidence<0.6 "
            f"ORDER BY confidence LIMIT %s", (limit,))]

    # --- pelajaran ---
    def lesson_add(self, signature, lesson, score):
        if self.dialect == "pg":
            self._x("""INSERT INTO lessons(ts,signature,lesson,score)
                       VALUES(EXTRACT(EPOCH FROM NOW()),%s,%s,%s)
                       ON CONFLICT(signature) DO UPDATE SET lesson=EXCLUDED.lesson,
                         score=GREATEST(lessons.score,EXCLUDED.score)""",
                    (signature, lesson, score))
        else:
            self._x("""INSERT INTO lessons(ts,signature,lesson,score)
                       VALUES(UNIX_TIMESTAMP(),%s,%s,%s)
                       ON DUPLICATE KEY UPDATE lesson=VALUES(lesson),
                         score=GREATEST(score,VALUES(score))""", (signature, lesson, score))

    def lessons_for(self, text, limit=5):
        words = _terms(text.lower(), 6)
        if not words:
            return []
        clause = " OR ".join(["signature LIKE %s"] * len(words) + ["lesson LIKE %s"] * len(words))
        args = tuple([f"%{w}%"] * (len(words) * 2)) + (limit,)
        return [{"signature": r[0], "lesson": r[1]} for r in self._q(
            f"SELECT signature,lesson FROM lessons WHERE {clause} "
            f"ORDER BY score DESC LIMIT %s", args)]

    def failure_add(self, episode, tool, error, task):
        self._x("INSERT INTO failures(ts,episode,tool,error,task) VALUES("
                + ("EXTRACT(EPOCH FROM NOW())" if self.dialect == "pg" else "UNIX_TIMESTAMP()")
                + ",%s,%s,%s,%s)", (episode, tool, error[:2000], task[:400]))

    # --- pengetahuan ---
    def knowledge_add(self, url, title, chunk):
        h = hashlib.sha256(f"{url}|{chunk}".encode()).hexdigest()[:32]
        ts = "EXTRACT(EPOCH FROM NOW())" if self.dialect == "pg" else "UNIX_TIMESTAMP()"
        before = self._q("SELECT COUNT(*) FROM knowledge WHERE hash=%s", (h,))[0][0]
        if before:
            return False
        self._x(f"INSERT INTO knowledge(hash,url,title,chunk,ts) VALUES(%s,%s,%s,%s,{ts})",
                (h, url, title[:200], chunk))
        return True

    def recall(self, q, k=6):
        words = _terms(q)
        if not words:
            return []
        clause = " OR ".join(["chunk LIKE %s"] * len(words))
        args = tuple([f"%{w}%" for w in words]) + (k,)
        return [{"url": r[0], "title": r[1], "chunk": r[2]} for r in self._q(
            f"SELECT url,title,chunk FROM knowledge WHERE {clause} LIMIT %s", args)]

    def knowledge_unsummarized(self, limit=20):
        return [{"id": r[0], "url": r[1], "title": r[2], "chunk": r[3]} for r in self._q(
            "SELECT id,url,title,chunk FROM knowledge WHERE summarized=0 LIMIT %s", (limit,))]

    def knowledge_mark(self, ids):
        for i in ids:
            self._x("UPDATE knowledge SET summarized=1 WHERE id=%s", (i,))

    def stats(self):
        out = {}
        for t in ("episodes", "skills", "lessons", "failures", "facts"):
            out[t] = self._q(f"SELECT COUNT(*) FROM {t}")[0][0]
        out["chunks"] = self._q("SELECT COUNT(*) FROM knowledge")[0][0]
        return out

class Pg(Remote):
    dialect = "pg"

class My(Remote):
    dialect = "my"

class Hub:
    """Lewat Worker Cloudflare ber-binding Hyperdrive. Bisa dipakai dari mana saja."""
    dialect = "hub"

    def _post(self, op, args):
        r = httpx.post(f"{HUB}/rpc", json={"op": op, "args": args},
                       headers={"x-core-token": HUB_TOKEN}, timeout=30)
        r.raise_for_status()
        data = r.json()
        return data["result"] if isinstance(data, dict) and "result" in data else data

    def migrate(self): return self._post("migrate", [])
    def ping(self):
        try:
            return bool(self._post("ping", []))
        except Exception:
            return False
    def episode_add(self, task, result, model, node=""): return self._post("episode_add", [task, result, model, node]) or 0
    def episode_score(self, eid, score): return self._post("episode_score", [eid, score])
    def episodes_low(self, limit=10): return self._post("episodes_low", [limit])
    def skill_upsert(self, n, b, s): return self._post("skill_upsert", [n, b, s])
    def skills_top(self, n=12): return self._post("skills_top", [n])
    def fact_upsert(self, k, v, c, s): return self._post("fact_upsert", [k, v, c, s])
    def facts_like(self, q, l=8): return self._post("facts_like", [q, l])
    def facts_weak(self, l=5): return self._post("facts_weak", [l])
    def lesson_add(self, s, l, sc): return self._post("lesson_add", [s, l, sc])
    def lessons_for(self, t, l=5): return self._post("lessons_for", [t, l])
    def failure_add(self, e, t, er, ta): return self._post("failure_add", [e, t, er, ta])
    def knowledge_add(self, u, t, c): return self._post("knowledge_add", [u, t, c])
    def recall(self, q, k=6): return self._post("recall", [q, k])
    def knowledge_unsummarized(self, l=20): return self._post("knowledge_unsummarized", [l])
    def knowledge_mark(self, ids): return self._post("knowledge_mark", [ids])
    def stats(self): return self._post("stats", [])

_INSTANCE = None

def get():
    global _INSTANCE
    if BACKEND == "sqlite":
        return None
    if _INSTANCE is None:
        if BACKEND == "postgres":
            _INSTANCE = Pg()
        elif BACKEND == "mysql":
            _INSTANCE = My()
        elif BACKEND == "cf":
            _INSTANCE = Hub()
        else:
            return None
    return _INSTANCE
