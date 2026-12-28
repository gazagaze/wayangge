"""Policy learning: contextual bandit + retrieval. Tanpa torch."""
from __future__ import annotations

import json
import fcntl
import uuid
from contextlib import contextmanager
import math
import os
import pathlib
import random
import sqlite3
import threading
import time
import urllib.request

from . import features, policy
from . import reward as reward_mod
from .prior import PRIOR

K = pathlib.Path.home() / ".wayangge"
DB = K / "kb" / "bandit.db"
OUT = K / "kb" / "outcomes.jsonl"
_HERE = pathlib.Path(__file__).resolve()
ROUTER = _HERE.parents[1] / "tool-router.yaml"
XPD = _HERE.parents[2] / "scripts" / "xp.d"

DECAY_HALF_LIFE_DAYS = 14.0
MAX_OUT_MB = 20


def _rotate(path: pathlib.Path) -> None:
    """Rotasi jurnal tanpa menimpa arsip dan tanpa menyembunyikan kegagalan."""
    if path.exists() and path.stat().st_size > MAX_OUT_MB * 1024 * 1024:
        stamp = time.time_ns()
        destination = path.with_suffix(f".{stamp}.jsonl")
        while destination.exists():
            stamp += 1
            destination = path.with_suffix(f".{stamp}.jsonl")
        path.replace(destination)


def _journal_paths() -> list[pathlib.Path]:
    """Arsip lama lebih dahulu, lalu jurnal aktif."""
    prefix = f"{OUT.stem}."
    archives = [
        p for p in OUT.parent.glob(f"{OUT.stem}.*{OUT.suffix}")
        if p.name.startswith(prefix)
        and p.name[len(prefix):-len(OUT.suffix)].isdigit()
    ]
    return sorted(archives, key=lambda p: p.name) + (
        [OUT] if OUT.is_file() else []
    )

AUX = {
    "run_command", "shell", "sh", "bx", "done", "python", "python_exec",
    "external_status", "model_info", "wiring_status", "wy_toolcheck",
    "tool_search", "todo_write", "read_file", "write_file", "edit_file",
    "header_audit", "cors_check", "xss_probe", "http_methods", "tls_info",
    "robots", "whatweb", "httpx_probe", "subfinder_enum", "list_dir", "git_log",
}
ALIAS = {"sh": "run_command", "shell": "run_command", "python_exec": "run_command",
         "xssinject": "xss"}
from darkcode.ml.enhance import resolve as _rs  # noqa: E402
ALIAS.update({k: v for k, v in _rs.ALIAS.items() if k not in ALIAS})


def normalize_tool(t: str) -> str:
    return ALIAS.get(t, t)


def _discover() -> list[str]:
    found = set(features._FALLBACK)
    if XPD.is_dir():
        found.update(p.stem for p in XPD.glob("*.sh"))
    for d in PRIOR.values():
        found.update(normalize_tool(k) for k in d)
    return sorted(found)


TOOLS = _discover()
if "massassign" not in TOOLS:
    TOOLS = list(TOOLS) + ["massassign"]
AUX |= {"gau", "arjun_params", "swagger", "xp_run"}
TECHNIQUES = sorted({normalize_tool(t) for t in TOOLS if t not in AUX
                     and (not XPD.is_dir() or (XPD / f"{t}.sh").is_file())})


TIER_MASS = 30.0


def _dbpath() -> pathlib.Path:
    return pathlib.Path(os.getenv("WY_BANDIT_DB") or DB)
# TECHNIQUES = sorted(set(TOOLS))  # jangan timpa hasil filter


@contextmanager
def write_lock():
    """Lock eksklusif lintas proses untuk database bandit aktif."""
    path = _dbpath()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = pathlib.Path(str(path) + ".lock")
    flags = (
        os.O_CREAT | os.O_RDWR
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    fd = os.open(lock, flags, 0o600)
    try:
        st = os.fstat(fd)
        if not __import__("stat").S_ISREG(st.st_mode):
            raise RuntimeError("File lock bukan regular file")
        if st.st_uid != os.getuid():
            raise PermissionError("Pemilik file lock tidak sesuai")
        if st.st_nlink != 1:
            raise RuntimeError("File lock memiliki hardlink tambahan")
        os.fchmod(fd, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _journal_has_event(event_id, path=None):
    _p = path or OUT
    if not _p.exists():
        return False
    with _p.open("r", encoding="utf-8") as stream:
        for line in stream:
            try:
                if json.loads(line).get("event_id") == event_id:
                    return True
            except (ValueError, AttributeError):
                continue
    return False


def db():
    """Buka koneksi tanpa mengubah skema database."""
    p = _dbpath()
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p, timeout=5.0)
    c.execute("PRAGMA busy_timeout=5000")
    c.execute("PRAGMA synchronous=NORMAL")
    return c


def _init_db_locked() -> None:
    """Inisialisasi skema. Pemanggil wajib memegang write_lock()."""
    c = db()
    try:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute(
            "CREATE TABLE IF NOT EXISTS arm("
            "tool TEXT,bucket TEXT,a REAL,b REAL,n INTEGER,"
            "PRIMARY KEY(tool,bucket))"
        )
        have = {row[1] for row in c.execute("PRAGMA table_info(arm)")}
        for col, decl in (
            ("last_seen", "TEXT"),
            ("updated_at", "REAL"),
            ("kind", "TEXT"),
        ):
            if col not in have:
                c.execute(f"ALTER TABLE arm ADD COLUMN {col} {decl}")
        c.execute("CREATE INDEX IF NOT EXISTS arm_bucket ON arm(bucket)")
        c.execute("CREATE TABLE IF NOT EXISTS vec(k TEXT PRIMARY KEY,txt TEXT,v TEXT)")
        c.execute(
            "CREATE TABLE IF NOT EXISTS events("
            "event_id TEXT PRIMARY KEY, created_at REAL NOT NULL)"
        )
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


_INIT_GUARD = threading.Lock()
_INITIALIZED_PATHS: set[str] = set()


def init_db() -> None:
    """Inisialisasi database aktif secara eksplisit dan aman lintas proses."""
    with write_lock():
        _init_db_locked()
    _INITIALIZED_PATHS.add(str(_dbpath().expanduser().resolve()))


def _ensure_db_initialized() -> None:
    """Inisialisasi sekali per path database dalam proses ini."""
    key = str(_dbpath().expanduser().resolve())
    if key in _INITIALIZED_PATHS:
        return
    with _INIT_GUARD:
        if key in _INITIALIZED_PATHS:
            return
        with write_lock():
            _init_db_locked()
        _INITIALIZED_PATHS.add(key)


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
           duplicate: bool = False, state_changed: bool = False, rank: int = 0,
           event_id: str | None = None) -> dict:
    tool = normalize_tool(tool)
    kind = "aux" if tool in AUX else "tech"
    bk = bucket(tech, ctx)
    reward = reward_mod.reward(exit_code, yield_, verified, duplicate, state_changed, rank=rank)
    if rank > 0:
        reward = min(1.0, reward * (1.0 / math.log2(2 + rank)) * 1.8)
    ts = time.strftime("%FT%T")
    now = time.time()
    _ctx = dict(ctx or {})
    _trap = bool(_ctx.pop("trap_suspected", False))
    _bug = bool(_ctx.pop("bug_suspected", False))
    rec = {"ts": ts, "tool": tool, "kind": kind, "tech": tech, "bucket": bk,
           "exit": exit_code, "yield": yield_, "target": target, "ctx": _ctx,
           "verified": verified, "duplicate": bool(duplicate),
           "state_changed": bool(state_changed), "rank": rank,
           "trap": _trap, "bug": _bug,
           "win": 1 if reward >= 0.5 else 0, "reward": reward}
    # trap/bug menurunkan reward efektif untuk pembelajaran
    if _trap or _bug:
        rec["reward"] = min(rec["reward"], 0.0) if _trap else rec["reward"] * 0.5
        rec["win"] = 0
    if _trap and _ctx.get("trap_reason"):
        rec["trap_reason"] = _ctx.get("trap_reason")
    # blocking: hanya 403 (forbidden) / 429 (rate limit) / waf → reward turun
    _rc = _ctx.get("resp_code")
    _waf = bool(_ctx.get("waf"))
    _blocked = (_rc in (403, 429)) or _waf
    if _blocked:
        rec["blocked"] = True
        rec["block_reason"] = "waf" if _waf else f"http_{_rc}"
        rec["reward"] = 0.0
        rec["win"] = 0
    if kind != "tech":
        return rec

    eid = str(event_id or uuid.uuid4())
    if not eid or len(eid) > 200:
        raise ValueError("event_id tidak valid")
    rec["event_id"] = eid

    # --- online learning: update LinUCB tiap record ---
    try:
        import json as _json, pathlib as _pl
        from darkcode.ml.linucb import LinUCB, build_features
        _AP = _pl.Path.home()/".wayangge"/"linucb_arms.json"
        _MP = _pl.Path.home()/".wayangge"/"linucb.npz"
        if _AP.exists():
            _ARMS = _json.loads(_AP.read_text())
            if tool in _ARMS:
                try:
                    _m = LinUCB.load(_MP, n_arms=len(_ARMS), alpha=0.5)
                except Exception:
                    _m = LinUCB(n_arms=len(_ARMS), alpha=0.5)
                _xctx = dict(ctx or {})
                _rc = _xctx.get("resp_code")
                if (_rc in (403, 429)) or _xctx.get("waf"):
                    _xctx["blocked"] = True
                _x = build_features(tech or "", _xctx)
                _m.update(_ARMS.index(tool), _x, float(rec.get("reward", reward)))
                _m.save(_MP)
    except Exception:
        pass
    # --- end online learning ---

    with write_lock():
        _init_db_locked()
        _out_path = OUT
        if os.getenv("WY_OUTCOMES_EVAL"):
            _out_path = OUT.parent / "outcomes_eval.jsonl"
        if not os.getenv("WY_NO_OUT") and not _journal_has_event(eid, _out_path):
            _out_path.parent.mkdir(parents=True, exist_ok=True)
            _rotate(_out_path)
            with _out_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(rec, ensure_ascii=False) + "\n")
                stream.flush()
                os.fsync(stream.fileno())

        c = db()
        try:
            c.execute("BEGIN IMMEDIATE")
            exists = c.execute("SELECT 1 FROM events WHERE event_id=?", (eid,)).fetchone()
            if not exists:
                c.execute("INSERT INTO events(event_id,created_at) VALUES(?,?)", (eid, now))
                for tier in {features.global_bucket(), features.coarse(tech, ctx), bk}:
                    c.execute(
                        "INSERT INTO arm(tool,bucket,a,b,n,last_seen,updated_at,kind) "
                        "VALUES(?,?,1,1,0,?,?,'tech') ON CONFLICT(tool,bucket) DO NOTHING",
                        (tool, tier, ts, now),
                    )
                    c.execute(
                        "UPDATE arm SET a=a+?,b=b+?,n=n+1,last_seen=?,updated_at=?,kind='tech' "
                        "WHERE tool=? AND bucket=?",
                        (reward, 1-reward, ts, now, tool, tier),
                    )
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()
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


def _tracked(rows: dict) -> dict:
    """Buang entri yang bukan teknik tertrack (artefak uji, wrapper, tool eksternal)."""
    return {t: v for t, v in rows.items() if t in TECHNIQUES or v[2] >= 3}


def rank(tech: str, n: int = 5, ctx: dict | None = None,
         seed: int | None = None) -> list[str]:
    rng = random.Random(seed if seed is not None else random.randrange(1 << 32))
    bk, cb = bucket(tech, ctx), features.coarse(tech, ctx)
    _ensure_db_initialized()
    c = db()
    try:
        rows = _rows(bk, cb, c, ctx)
        have = c.execute("SELECT 1 FROM arm WHERE bucket=? LIMIT 1", (bk,)).fetchone()
    finally:
        c.close()
    rows = {t: v for t, v in _tracked(rows).items() if t in TECHNIQUES or v[2] >= 3}
    total_n = sum(v[2] for v in rows.values())
    pref = set() if have else set().union(*(src for src, _, _ in _priors(cb, bk, ctx)))
    return policy.rank(rows, n, rng, total_n, pref)


_ROWS_CACHE: dict[tuple[str, str], dict] = {}
_ROWS_CACHE_TS: float = 0.0
_ROWS_CACHE_TTL = 30.0  # detik


def _rows_for(tech: str, ctx: dict | None = None) -> dict:
    """Ambil rows arm dari DB untuk tech tertentu — dipakai rank_linucb/hook/ensemble."""
    global _ROWS_CACHE_TS
    import time as _time
    now = _time.time()
    if now - _ROWS_CACHE_TS > _ROWS_CACHE_TTL:
        _ROWS_CACHE.clear()
        _ROWS_CACHE_TS = now
    bk, cb = bucket(tech, ctx), features.coarse(tech, ctx)
    key = (bk, cb)
    if key in _ROWS_CACHE:
        return _ROWS_CACHE[key]
    _ensure_db_initialized()
    c = db()
    try:
        rows = _rows(bk, cb, c, ctx)
    finally:
        c.close()
    rows = {t: v for t, v in _tracked(rows).items() if t in TECHNIQUES or v[2] >= 3}
    _ROWS_CACHE[key] = rows
    return rows


def rank_prior(tech: str, n: int = 5, ctx: dict | None = None) -> list[str]:
    cb, bk = features.coarse(tech, ctx), bucket(tech, ctx)
    merged: dict[str, list[float]] = {}
    for src, wgt in _static_priors(cb, bk, ctx):
        for t, (pa, pb) in src.items():
            m = merged.setdefault(t, [1.0, 1.0])
            m[0] += (pa - 1) * wgt
            m[1] += (pb - 1) * wgt
    merged = {t: v for t, v in merged.items() if t in TECHNIQUES}
    sc = {t: merged.get(t, [1.0, 1.0])[0] / sum(merged.get(t, [1.0, 1.0])) for t in TECHNIQUES}
    return [t for t, _ in sorted(sc.items(), key=lambda kv: (-kv[1], kv[0]))][:n]


_EMBED_OFF = 0.0
EMBED_TTL = float(os.getenv("WY_EMBED_TTL", "300"))


def _embed(text: str):
    global _EMBED_OFF
    if time.time() < _EMBED_OFF:
        return None
    base = (os.getenv("DARKCODE_BASE_URL") or "").rstrip("/")
    key = os.getenv("DARKCODE_API_KEY") or os.getenv("OPENROUTER_API_KEY") or ""
    if not base or not key:
        _EMBED_OFF = time.time() + EMBED_TTL
        return None
    body = json.dumps({"model": os.getenv("WY_EMBED_MODEL", "text-embedding-3-small"),
                       "input": text[:2000]}).encode()
    rq = urllib.request.Request(base + "/embeddings", body,
        {"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(rq, timeout=float(os.getenv("WY_EMBED_TIMEOUT", "4"))) as r:
            return json.loads(r.read())["data"][0]["embedding"]
    except Exception:
        _EMBED_OFF = time.time() + EMBED_TTL
        return None


def cos(a, b):
    d = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(y * y for y in b))
    return d / (na * nb) if na and nb else 0.0


def index() -> int:
    """Indeks embedding di luar lock; commit vec secara eksklusif."""
    if not OUT.is_file():
        return 0

    # Snapshot jurnal dan key yang sudah ada saat writer lain berhenti.
    with write_lock():
        _init_db_locked()
        lines = OUT.read_text(encoding="utf-8").splitlines()[-400:]
        c = db()
        try:
            existing = {row[0] for row in c.execute("SELECT k FROM vec")}
        finally:
            c.close()

    pending = []
    for line in lines:
        try:
            r = json.loads(line)
            if not isinstance(r, dict):
                continue
            if r.get("win") != 1 or r.get("kind") == "aux":
                continue
            tool = r.get("tool")
            if not isinstance(tool, str) or not tool:
                continue
            target = r.get("target", "")
            k = f"{tool}|{target}"
            if k in existing:
                continue
            pending.append((
                k,
                f"{tool} @ {target}",
                f'{tool} {r.get("tech", "")} {target}',
            ))
        except (ValueError, TypeError):
            continue

    # Jaringan/embedding tidak boleh menahan lock database.
    prepared = []
    for key, txt, embed_input in pending:
        vector = _embed(embed_input)
        if vector:
            prepared.append((key, txt, json.dumps(vector)))

    if not prepared:
        return 0

    # INSERT OR IGNORE menangani proses index yang bersamaan.
    with write_lock():
        _init_db_locked()
        c = db()
        try:
            c.execute("BEGIN IMMEDIATE")
            added = 0
            for row in prepared:
                cur = c.execute(
                    "INSERT OR IGNORE INTO vec(k,txt,v) VALUES(?,?,?)",
                    row,
                )
                added += max(cur.rowcount, 0)
            c.commit()
            return added
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()


def retrieve(tech: str, target: str = "", k: int = 3,
             ctx: dict | None = None) -> list[str]:
    _extra = " ".join(f"{k}={v}" for k, v in (ctx or {}).items())
    q = _embed(f"{tech} {target} {_extra}".strip())
    if not q:
        return []
    _ensure_db_initialized()
    c = db()
    try:
        out = [(cos(q, json.loads(v)), txt) for txt, v in c.execute("SELECT txt,v FROM vec")]
    finally:
        c.close()
    out.sort(reverse=True)
    return [t for s, t in out[:k] if s > 0.2]


def migrate() -> int:
    """Bangun ulang arm dari outcomes.jsonl secara eksklusif."""
    with write_lock():
        _init_db_locked()
        excluded = set()
        eval_dir = _HERE.parents[2] / "evalset"
        if eval_dir.is_dir():
            for path in eval_dir.rglob("*.json"):
                try:
                    excluded.add(json.loads(path.read_text()).get("target", ""))
                except Exception:
                    pass
        # filter tool test
        _TEST_TOOLS = {"boom_test", "tulis_test", "fetch_url"}

        c = db()
        try:
            c.execute("BEGIN IMMEDIATE")
            c.execute("DELETE FROM arm")
            c.execute("DELETE FROM events")
            count = 0
            seen = set()

            for journal in _journal_paths():
                with journal.open("r", encoding="utf-8") as stream:
                    for line in stream:
                        try:
                            rec = json.loads(line)
                        except (ValueError, TypeError):
                            continue

                        eid = rec.get("event_id")
                        if eid:
                            if eid in seen:
                                continue
                            seen.add(eid)

                        tool = normalize_tool(rec.get("tool", ""))
                        if not tool or tool in AUX or not rec.get("target") or rec.get("target") in excluded:
                            continue
                        if tool in _TEST_TOOLS:
                            continue

                        tech = rec.get("tech", "")
                        ctx = rec.get("ctx") or {}
                        bucket_key = bucket(tech, ctx)
                        weight = 1.0
                        if rec.get("ts"):
                            try:
                                stamp = time.mktime(time.strptime(
                                    rec["ts"], "%Y-%m-%dT%H:%M:%S"
                                ))
                                weight = _decay(stamp, time.time())
                            except Exception:
                                pass
                        if weight < 1e-4:
                            continue

                        reward = reward_mod.reward(
                            int(rec.get("exit", 0)),
                            int(rec.get("yield", 0)),
                            rec.get("verified"),
                            bool(rec.get("duplicate", False)),
                            bool(rec.get("state_changed", False)),
                            rank=rec.get("rank", 0),
                        )

                        for tier in {
                            features.global_bucket(),
                            features.coarse(tech, ctx),
                            bucket_key,
                        }:
                            now_ts = time.time()
                            c.execute(
                                "INSERT INTO arm(tool,bucket,a,b,n,updated_at,kind) "
                                "VALUES(?,?,1,1,0,?,'tech') "
                                "ON CONFLICT(tool,bucket) DO NOTHING",
                                (tool, tier, now_ts),
                            )
                            c.execute(
                                "UPDATE arm SET a=a+?,b=b+?,n=n+1,updated_at=? "
                                "WHERE tool=? AND bucket=?",
                                (reward * weight, (1 - reward) * weight, now_ts, tool, tier),
                            )

                        if eid:
                            c.execute(
                                "INSERT OR IGNORE INTO events(event_id,created_at) VALUES(?,?)",
                                (eid, time.time()),
                            )
                        count += 1

            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()
        return count
