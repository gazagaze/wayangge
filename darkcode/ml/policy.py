"""Thompson sampling: prior pesimis buat arm asing, floor 1 slot di posisi 2."""
from __future__ import annotations

import math

import numpy as np

MIN_N = 2
FORCE_UNTIL = 60
FORCE_SLOTS = 1
FORCE_AT = 1
UNSUPPORTED = (1.0, 4.0)
PRIOR_W = 2.0
LOG_BONUS = 0.008
EVIDENCE_BONUS = 0.18

def blend(a: float, b: float, n: float, pa: float, pb: float) -> tuple[float, float]:
    w = min(PRIOR_W / (1.0 + n), 1.0)
    return pa * w + a * (1 - w), pb * w + b * (1 - w)

def force_budget(total_n: int) -> int:
    return FORCE_SLOTS if total_n < FORCE_UNTIL or total_n >= FORCE_UNTIL * 10 else 0

EXPLORE = 0.03


def score(a: float, b: float, n: float, rng) -> float:
    bukti = EVIDENCE_BONUS * min(1.0, math.log1p(n) / math.log1p(20)) if n else 0.0
    eksplor = EXPLORE / math.sqrt(n + 1.0)
    return (rng.betavariate(max(a, 1e-3), max(b, 1e-3))
            + LOG_BONUS * math.log1p(n) + bukti + eksplor)

def rank(rows: dict, n: int, rng, total_n: int = 0, preferred=()) -> list[str]:
    budget = force_budget(total_n)
    cold = [t for t, (_, _, c) in rows.items() if c < MIN_N and t not in preferred]
    if budget and not cold:
        cold = [t for t, (_, _, c) in rows.items() if c < MIN_N]
    forced = rng.sample(cold, min(len(cold), budget)) if budget and cold else []
    rest = [(score(a, b, c, rng), t) for t, (a, b, c) in rows.items() if t not in forced]
    rest.sort(reverse=True)
    out = [t for _, t in rest]
    ekor = total_n >= FORCE_UNTIL * 10
    for i, f in enumerate(forced):
        pos = len(out) if ekor else min(FORCE_AT + i, len(out))
        out.insert(pos, f)
    return out[:n]


# --- LinUCB integration (opsional, fallback ke Thompson) ---

def rank_linucb(rows: dict, n: int, tech: str = "", ctx: dict | None = None,
                rng=None) -> list[str]:
    """Rank arm pakai LinUCB feature vector. Fallback ke rank() kalau numpy tidak ada."""
    try:
        from .linucb import LinUCB, build_features
    except Exception:
        return rank(rows, n, rng or __import__("random"), total_n=0)
    if not rows:
        return []
    import json as _json, pathlib as _pl
    _AP = _pl.Path.home()/".wayangge"/"linucb_arms.json"
    _MP = _pl.Path.home()/".wayangge"/"linucb.npz"
    try:
        _ARMS = _json.loads(_AP.read_text())
    except Exception:
        _ARMS = list(rows.keys())[:max(n, 40)]
        try:
            _AP.parent.mkdir(parents=True, exist_ok=True)
            _AP.write_text(_json.dumps(_ARMS))
        except OSError:
            pass
    arms = [a for a in _ARMS if a in rows]
    if not arms:
        arms = list(rows.keys())[:max(n, 16)]
    x = build_features(tech, ctx)
    try:
        model = LinUCB.load(_MP, n_arms=len(_ARMS), alpha=0.5)
        _arms_for_model = _ARMS
    except Exception:
        _arms_for_model = arms
        model = LinUCB(n_arms=len(_arms_for_model), alpha=0.5)
    # prior HANYA untuk arm baru (c == 0) — jangan timpa state yang sudah belajar
    for i, arm in enumerate(_arms_for_model):
        if arm not in rows: continue
        a, b, c = rows[arm]
        if c == 0:
            model.A[i] *= 1.0
            model.b[i] = np.ones(model.b.shape[1]) * (a / (a + b)) * 0.1
    ranked = []
    taken: set[str] = set()
    for _ in range(min(n, len(arms))):
        best_arm, best_idx, best_ucb = "", None, None
        for arm in arms:
            if arm in taken:
                continue
            mi = _arms_for_model.index(arm)
            A_inv = model._inv(mi)
            theta = A_inv @ model.b[mi]
            mean = float(theta @ x)
            var = float(x @ A_inv @ x)
            ucb = mean + model.alpha * float(np.sqrt(max(var, 0.0)))
            if best_ucb is None or (ucb, arm) > (best_ucb, best_arm):
                best_arm, best_idx, best_ucb = arm, mi, ucb
        if best_idx is None:
            break
        taken.add(best_arm)
        ranked.append(best_arm)
    return ranked


def update_linucb(arm: str, tech: str, ctx: dict | None, reward: float) -> None:
    """Update state LinUCB setelah feedback. Dipanggil dari eval/loop."""
    try:
        from .linucb import LinUCB, build_features
        import json as _json, pathlib as _pl
        _AP = _pl.Path.home()/".wayangge"/"linucb_arms.json"
        _MP = _pl.Path.home()/".wayangge"/"linucb.npz"
        arms = _json.loads(_AP.read_text())
        if arm not in arms:
            try:
                from darkcode.tools.mlbridge import _ALIAS
                for teknik, tools in _ALIAS.items():
                    if arm in tools and teknik in arms:
                        arm = teknik
                        break
            except Exception:
                pass
        if arm not in arms:
            # mapping otomatis berdasarkan substring nama tool
            _MAP = {
                "sql": "sqli", "sqli": "sqli", "xss": "xss", "dalfox": "xss",
                "xsstrike": "xssinject", "commix": "cmd", "jwt": "jwtattack",
                "trufflehog": "secret", "gitleaks": "secret",
                "dir_bruteforce": "fuzz", "ffuf": "fuzz", "gobuster": "fuzz",
                "arjun": "param", "paramspider": "param", "cors": "cors",
                "xsrf": "csrf", "ssrf": "ssrf", "lfi": "lfi",
                "upload": "upload", "graphql": "graphql", "swagger": "swagger",
                "git": "git", "env": "env", "backup": "backup",
            }
            low = arm.lower()
            for sub, teknik in _MAP.items():
                if sub in low and teknik in arms:
                    arm = teknik
                    break
        if arm not in arms:
            return
        model = LinUCB.load(_MP, n_arms=len(arms), alpha=0.5)
        x = build_features(tech, ctx)
        model.update(arms.index(arm), x, float(reward))
        model.save(_MP)
    except Exception:
        pass
