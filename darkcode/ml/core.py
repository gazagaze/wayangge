"""Policy learning: contextual bandit + retrieval. Tanpa torch."""
from __future__ import annotations

import json
import math
import os
import pathlib
import random
import sqlite3
import time
import urllib.request

from . import features, playbook, policy
from . import reward as reward_mod
from .prior import PRIOR

K = pathlib.Path.home() / ".wayangge"
DB = K / "kb" / "bandit.db"
OUT = K / "kb" / "outcomes.jsonl"
_HERE = pathlib.Path(__file__).resolve()
ROUTER = _HERE.parents[1] / "tool-router.yaml"
XPD = _HERE.parents[2] / "scripts" / "xp.d"

DECAY_HALF_LIFE_DAYS = 14.0

AUX = {
    "run_command", "shell", "sh", "bx", "done", "python", "python_exec",
    "external_status", "model_info", "wiring_status", "wy_toolcheck",
    "tool_search", "todo_write", "read_file", "write_file", "edit_file",
    "header_audit", "cors_check", "xss_probe", "http_methods", "tls_info",
    "robots", "whatweb", "httpx_probe", "subfinder_enum", "list_dir", "git_log",
}
ALIAS = {"sh": "run_command", "shell": "run_command", "python_exec": "run_command"}


def normalize_tool(t: str) -> str:
    return ALIAS.get(t, t)


def _discover() -> list[str]:
    found = set(features._FALLBACK)
    if XPD.is_dir():
        found.update(p.stem for p in XPD.glob("*.sh"))
    for d in PRIOR.values():
        found.update(d)
    return sorted(found)


TOOLS = _discover()
TECHNIQUES = [t for t in TOOLS if t not in AUX
              and (not XPD.is_dir() or (XPD / f"{t}.sh").is_file())]


TIER_MASS = 30.0


def _dbpath() -> pathlib.Path:
    return pathlib.Path(os.getenv("WY_BANDIT_DB") or DB)
TECHNIQUES = sorted(set(TOOLS))


def db():
    p = _dbpath()
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p, timeout=5.0)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA busy_timeout=5000")
    c.execute("PRAGMA synchronous=NORMAL")
    c.execute("CREATE TABLE IF NOT EXISTS arm(tool TEXT,bucket TEXT,a REAL,b REAL,n INTEGER,"
              "PRIMARY KEY(tool,bucket))")
    have = {r[1] for r in c.execute("PRAGMA table_info(arm)")}
    for col, decl in (("last_seen", "TEXT"), ("updated_at", "REAL"), ("kind", "TEXT")):
        if col not in have:
            c.execute(f"ALTER TABLE arm ADD COLUMN {col} {decl}")
    c.execute("CREATE INDEX IF NOT EXISTS arm_bucket ON arm(bucket)")
    c.execute("CREATE TABLE IF NOT EXISTS vec(k TEXT PRIMARY KEY,txt TEXT,v TEXT)")
    return c


def _decay(updated_at, now: float) -> float:
    if not updated_at:
        return 1.0
    age = max(0.0, now - float(updated_at)) / 86400.0
    return 0.5 ** (age / DECAY_HALF_LIFE_DAYS)


def base_bucket(tech: str, ctx: dict | None = None) -> str:
    """Bucket tanpa sufiks — kunci PRIOR."""
    return bucket(tech, ctx).split(":")[0]


def bucket(tech: str, ctx: dict | None = None) -> str:
    return features.bucket(tech, ctx)


def record(tool: str, tech: str, exit_code: int, yield_: int, target: str = "",
           ctx: dict | None = None, verified: bool | None = None,
           duplicate: bool = False, state_changed: bool = False) -> dict:
    tool = normalize_tool(tool)
    kind = "aux" if tool in AUX else "tech"
    bk = bucket(tech, ctx)
    r = reward_mod.reward(exit_code, yield_, verified, duplicate, state_changed)
    ts = time.strftime("%FT%T")
    now = time.time()
    if kind == "tech":
        c = db()
        try:
            c.execute("INSERT INTO arm(tool,bucket,a,b,n,last_seen,updated_at,kind) "
                      "VALUES(?,?,1,1,0,?,?,'tech') ON CONFLICT(tool,bucket) DO NOTHING",
                      (tool, bk, ts, now))
            for tier in {features.global_bucket(), features.coarse(tech, ctx), bk}:
                c.execute("INSERT INTO arm(tool,bucket,a,b,n,last_seen,updated_at,kind) "
                          "VALUES(?,?,1,1,0,?,?,'tech') ON CONFLICT(tool,bucket) DO NOTHING",
                          (tool, tier, ts, now))
                c.execute("UPDATE arm SET a=a+?,b=b+?,n=n+1,last_seen=?,updated_at=?,kind='tech' "
                          "WHERE tool=? AND bucket=?", (r, 1 - r, ts, now, tool, tier))
            c.commit()
        finally:
            c.close()
    rec = {"ts": ts, "tool": tool, "kind": kind, "tech": tech, "bucket": bk,
           "exit": exit_code, "yield": yield_, "target": target, "ctx": ctx or {},
           "win": 1 if r >= 0.5 else 0, "reward": r}
    if not os.getenv("WY_NO_OUT") and kind == "tech":
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with OUT.open("a") as f:
            f.write(json.dumps(rec) + "\n")
    return rec


def _static_priors(cb: str, bk: str, ctx: dict | None = None) -> list[tuple[dict, float]]:
    """Versi tanpa damping untuk mode murni prior."""
    return [(src, w) for src, w, _ in _priors(cb, bk, ctx)]


def _priors(cb: str, bk: str, ctx: dict | None) -> list[tuple[dict, float, bool]]:
    """(sumber, bobot, prior_konteks). Konteks tidak ikut diredam saat bucket matang."""
    out: list[tuple[dict, float, bool]] = [(PRIOR.get(cb, {}), 1.0, False)]
    ctx = ctx or {}
    if ctx.get("waf"):
        out.append((PRIOR.get("wafed", {}), 2.6, True))
    if ctx.get("param_kind") == "numeric":
        out.append((PRIOR.get("paramnum", {}), 2.2, True))
    out.append((PRIOR.get(bk, {}), 2.0, True))
    return out


def _rows(bk: str, cb: str, c, ctx: dict | None = None) -> dict:
    rows = {t: [policy.UNSUPPORTED[0], policy.UNSUPPORTED[1], 0.0] for t in TECHNIQUES}
    now = time.time()
    have_bk = c.execute("SELECT 1 FROM arm WHERE bucket=? LIMIT 1", (bk,)).fetchone()
    have_cb = c.execute("SELECT 1 FROM arm WHERE bucket=? LIMIT 1", (cb,)).fetchone()
    damp = 0.2 if have_bk else 1.0
    for src, wgt, is_ctx in _priors(cb, bk, ctx):
        ww = wgt if is_ctx else wgt * damp
        for t, (pa, pb) in src.items():
            cur = rows.setdefault(t, [policy.UNSUPPORTED[0], policy.UNSUPPORTED[1], 0.0])
            cur[0], cur[1] = policy.blend(
                cur[0], cur[1], cur[2], 1 + (pa - 1) * ww, 1 + (pb - 1) * ww)
    tiers = [(bk, 1.0)]
    if have_cb:
        tiers.append((cb, 1.0))
    if have_bk or have_cb:
        tiers.append((features.global_bucket(), 0.35))
    for b, tw in tiers:
        batch = []
        tot = 0.0
        for tool, a, b_, cnt, upd in c.execute(
                "SELECT tool,a,b,n,updated_at FROM arm WHERE bucket=?", (b,)):
            if tool in AUX:
                continue
            w = _decay(upd, now) * tw * max(cnt, 1.0)
            if w < 1e-4:
                continue
            batch.append((tool, a, b_, cnt, w))
            tot += w
        if not tot:
            continue
        for tool, a, b_, cnt, w in batch:
            mean = a / (a + b_)
            m2 = TIER_MASS * w / tot
            cur = rows.setdefault(tool, [policy.UNSUPPORTED[0], policy.UNSUPPORTED[1], 0.0])
            cur[0] += mean * m2
            cur[1] += (1 - mean) * m2
            cur[2] += cnt
    return {t: tuple(v) for t, v in rows.items()}


def rank(tech: str, n: int = 5, ctx: dict | None = None,
         seed: int | None = None) -> list[str]:
    rng = random.Random(seed if seed is not None else random.randrange(1 << 32))
    bk, cb = bucket(tech, ctx), features.coarse(tech, ctx)
    c = db()
    try:
        rows = _rows(bk, cb, c, ctx)
        have = c.execute("SELECT 1 FROM arm WHERE bucket=? LIMIT 1", (bk,)).fetchone()
    finally:
        c.close()
    total_n = sum(v[2] for v in rows.values())
    pref = set() if have else set().union(*(src for src, _, _ in _priors(cb, bk, ctx)))
    return policy.rank(rows, n, rng, total_n, pref)


def rank_prior(tech: str, n: int = 5, ctx: dict | None = None) -> list[str]:
    cb, bk = features.coarse(tech, ctx), bucket(tech, ctx)
    merged: dict[str, list[float]] = {}
    for src, wgt in _static_priors(cb, bk, ctx):
        for t, (pa, pb) in src.items():
            m = merged.setdefault(t, [1.0, 1.0])
            m[0] += (pa - 1) * wgt
            m[1] += (pb - 1) * wgt
    sc = {t: merged.get(t, [1.0, 1.0])[0] / sum(merged.get(t, [1.0, 1.0])) for t in TECHNIQUES}
    return [t for t, _ in sorted(sc.items(), key=lambda kv: (-kv[1], kv[0]))][:n]


def _embed(text: str):
    base = (os.getenv("DARKCODE_BASE_URL") or "").rstrip("/")
    key = os.getenv("DARKCODE_API_KEY") or os.getenv("OPENROUTER_API_KEY") or ""
    if not base or not key:
        return None
    body = json.dumps({"model": os.getenv("WY_EMBED_MODEL", "text-embedding-3-small"),
                       "input": text[:2000]}).encode()
    rq = urllib.request.Request(base + "/embeddings", body,
        {"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(rq, timeout=60) as r:
        return json.loads(r.read())["data"][0]["embedding"]


def cos(a, b):
    d = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(y * y for y in b))
    return d / (na * nb) if na and nb else 0.0


def index() -> int:
    if not OUT.exists():
        return 0
    c = db(); n = 0
    try:
        for line in OUT.read_text().splitlines()[-400:]:
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("win") != 1 or r.get("kind") == "aux":
                continue
            k = f'{r["tool"]}|{r.get("target", "")}'
            if c.execute("SELECT 1 FROM vec WHERE k=?", (k,)).fetchone():
                continue
            v = _embed(f'{r["tool"]} {r.get("tech", "")} {r.get("target", "")}')
            if not v:
                continue
            c.execute("INSERT INTO vec VALUES(?,?,?)",
                      (k, f'{r["tool"]} @ {r.get("target", "")}', json.dumps(v)))
            n += 1
        c.commit()
    finally:
        c.close()
    return n


def retrieve(tech: str, target: str = "", k: int = 3,
             ctx: dict | None = None) -> list[str]:
    _extra = " ".join(f"{k}={v}" for k, v in (ctx or {}).items())
    q = _embed(f"{tech} {target} {_extra}".strip())
    if not q:
        return []
    c = db()
    try:
        out = [(cos(q, json.loads(v)), txt) for txt, v in c.execute("SELECT txt,v FROM vec")]
    finally:
        c.close()
    out.sort(reverse=True)
    return [t for s, t in out[:k] if s > 0.2]


def migrate() -> int:
    """Bangun ulang arm dari outcomes.jsonl: bucket baru + decay."""
    ev = set()
    d = _HERE.parents[1] / "evalset"
    if d.is_dir():
        for p in (d / "holdout").rglob("*.json"):
            try:
                ev.add(json.loads(p.read_text()).get("target", ""))
            except Exception:
                pass
    c = db()
    try:
        c.execute("DELETE FROM arm")
        n = 0
        if not OUT.exists():
            c.commit()
            return 0
        for line in OUT.read_text().splitlines():
            try:
                r = json.loads(line)
            except Exception:
                continue
            t = normalize_tool(r.get("tool", ""))
            if not t or t in AUX or r.get("target") in ev:
                continue
            tech = r.get("tech", "")
            ctx = r.get("ctx") or {}
            bk = bucket(tech, ctx)
            w = 1.0
            if r.get("ts"):
                try:
                    w = _decay(time.mktime(time.strptime(r["ts"], "%Y-%m-%dT%H:%M:%S")), time.time())
                except Exception:
                    w = 1.0
            if w < 1e-4:
                continue
            from darkcode.ml import reward as reward_mod
            rew = reward_mod.reward(int(r.get("exit", 0)), int(r.get("yield", 0)),
                                    r.get("verified"), bool(r.get("duplicate", False))) * w
            for tier in {features.global_bucket(), features.coarse(tech, ctx), bk}:
                c.execute("INSERT INTO arm(tool,bucket,a,b,n,updated_at,kind) VALUES(?,?,?,?,1,?,'tech') "
                          "ON CONFLICT(tool,bucket) DO UPDATE SET a=a+?,b=b+?,n=n+1,updated_at=?",
                          (t, tier, 1 + rew, 1 + (1 - rew), time.time(), rew, 1 - rew, time.time()))
            n += 1
        c.commit()
    finally:
        c.close()
    return n
