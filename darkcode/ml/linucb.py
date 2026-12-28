"""LinUCB: contextual bandit dengan feature vector learned (tanpa hash bucket).

Menggantikan Thompson sampling di policy.py untuk konteks yang lebih kaya.
Feature vector dibangun dari:
- tech one-hot (wordpress, php, iis, ...)
- ctx: waf, param_kind (numeric), resp (2xx/3xx/4xx/5xx), auth
- prior bucket (coarse): cms/iis/idp/spa/storage/graphql/unknown

State: A (d x d), b (d) per arm. Update: A += x x^T, b += r x.
Select: argmax theta^T x + alpha * sqrt(x^T A^-1 x).
"""
from __future__ import annotations

import pathlib

import numpy as np

# Dimensi feature — konsisten antara build_features & LinUCB
TECH_VOCAB = ["wordpress", "drupal", "joomla", "graphql", "jira", "aspnet",
              "nginx", "apache", "cloudflare", "react", "angular", "next",
              "azure", "aws", "s3", "keycloak", "swagger", "laravel", "php"]
# COARSE_VOCAB tidak overlap dengan TECH_VOCAB — coarse class berbeda dari tech spesifik
CTX_VOCAB = ["waf", "numeric", "auth", "trap", "bug", "blocked", "trap_sandbox", "trap_error_page", "block_waf", "block_429", "block_403"]
RESP_VOCAB = ["2xx", "3xx", "4xx", "5xx"]
COARSE_VOCAB = ["cms", "iis", "idp", "spa", "storage", "graphql", "atlassian",
                "lamp", "wafed", "paramnum", "unknown"]
DIM = len(TECH_VOCAB) + len(CTX_VOCAB) + len(RESP_VOCAB) + len(COARSE_VOCAB) + 1

_RIDGE = 1e-6  # fallback kalau A singular


def build_features(tech: str = "", ctx: dict | None = None) -> np.ndarray:
    """Bangun feature vector dari tech + ctx. Deterministik, DIM tetap."""
    tech = (tech or "").lower()
    ctx = ctx or {}
    x = np.zeros(DIM, dtype=np.float64)
    i = 0

    for w in TECH_VOCAB:
        if w in tech:
            x[i] = 1.0
        i += 1

    # precedence eksplisit — semantik sama dengan versi lama, tapi tidak ambigu saat dibaca
    for w in CTX_VOCAB:
        hit = False
        if w == "waf":
            hit = bool(ctx.get("waf"))
        elif w == "numeric":
            hit = ctx.get("param_kind") == "numeric"
        elif w == "auth":
            hit = bool(ctx.get("auth"))
        elif w == "trap":
            hit = bool(ctx.get("trap_suspected"))
        elif w == "bug":
            hit = bool(ctx.get("bug_suspected"))
        elif w == "blocked":
            hit = bool(ctx.get("blocked"))
        elif w == "trap_sandbox":
            tr = str(ctx.get("trap_reason") or "").lower()
            hit = "sandbox" in tr or "malware" in tr or "cuckoo" in tr or "qemu" in tr
        elif w == "trap_error_page":
            tr = str(ctx.get("trap_reason") or "").lower()
            hit = "title" in tr or "error" in tr or "not found" in tr or "forbidden" in tr
        elif w == "block_waf":
            hit = str(ctx.get("block_reason") or "") == "waf"
        elif w == "block_429":
            hit = str(ctx.get("block_reason") or "") == "http_429"
        elif w == "block_403":
            hit = str(ctx.get("block_reason") or "") == "http_403"
        if hit:
            x[i] = 1.0
        i += 1

    # resp: hanya digit pertama yang menentukan kelas (200/201 -> 2xx; "abc" -> tidak match)
    resp = str(ctx.get("resp") or "").strip()
    resp_class = resp[:1] if resp[:1].isdigit() else ""
    for w in RESP_VOCAB:
        if resp_class and w[0] == resp_class:
            x[i] = 1.0
        i += 1

    coarse = str(ctx.get("coarse") or "")
    for w in COARSE_VOCAB:
        if w == coarse:
            x[i] = 1.0
        i += 1

    x[-1] = 1.0  # bias
    return x


def _check_dim(x: np.ndarray, where: str) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64).reshape(-1)
    if x.shape[0] != DIM:
        raise ValueError(f"{where}: feature dim {x.shape[0]} != DIM {DIM}")
    return x


class LinUCB:
    def __init__(self, n_arms: int, alpha: float | None = None):
        if n_arms <= 0:
            raise ValueError(f"n_arms harus > 0, dapat {n_arms}")
        self.n_arms = n_arms
        # alpha adaptif: 1 + sqrt(ln(2/delta)/2) dengan delta=0.05, di-scale sqrt(DIM)
        self.alpha = alpha if alpha is not None else 1.0 + (DIM ** 0.5) * 0.35
        self.A = np.stack([np.eye(DIM) for _ in range(n_arms)])
        self.b = np.zeros((n_arms, DIM))
        self._A_inv: list[np.ndarray | None] = [None] * n_arms

    def _inv(self, i: int) -> np.ndarray:
        cached = self._A_inv[i]
        if cached is not None:
            return cached
        try:
            inv = np.linalg.inv(self.A[i])
        except np.linalg.LinAlgError:
            inv = np.linalg.inv(self.A[i] + _RIDGE * np.eye(DIM))
        self._A_inv[i] = inv
        return inv

    def select(self, x: np.ndarray, arms: list[str]) -> str:
        """Pilih arm dengan UCB tertinggi. arms: list nama arm (panjang n_arms)."""
        if not arms:
            return ""
        x = _check_dim(x, "select")
        scores = []
        for i in range(min(self.n_arms, len(arms))):
            A_inv = self._inv(i)
            theta = A_inv @ self.b[i]
            mean = float(theta @ x)
            var = float(x @ A_inv @ x)
            ucb = mean + self.alpha * float(np.sqrt(max(var, 0.0)))
            scores.append((ucb, arms[i]))
        # tie-break deterministik pada nama arm
        return max(scores, key=lambda t: (t[0], t[1]))[1]

    def update(self, arm_idx: int, x: np.ndarray, reward: float) -> None:
        x = _check_dim(x, "update")
        if not 0 <= arm_idx < self.n_arms:
            raise IndexError(f"arm_idx {arm_idx} di luar [0,{self.n_arms})")
        r = max(0.0, min(1.0, float(reward)))  # clip reward ke [0,1]
        self.A[arm_idx] += np.outer(x, x)
        self.b[arm_idx] += r * x
        self._A_inv[arm_idx] = None  # invalidate cache

    def save(self, path: str | pathlib.Path) -> None:
        path = pathlib.Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, A=self.A, b=self.b, alpha=self.alpha, n_arms=self.n_arms)

    @classmethod
    def load(cls, path: str | pathlib.Path, n_arms: int, alpha: float = 0.5) -> "LinUCB":
        path = pathlib.Path(path)
        if not path.exists():
            return cls(n_arms=n_arms, alpha=alpha)
        d = np.load(path)
        A = d["A"]
        b = d["b"]
        if A.shape[0] != n_arms:
            raise ValueError(
                f"state tersimpan punya {A.shape[0]} arm, diminta {n_arms}"
            )
        if A.shape[1:] != (DIM, DIM) or b.shape != (n_arms, DIM):
            raise ValueError(
                f"bentuk state tidak cocok: A={A.shape} b={b.shape} DIM={DIM}"
            )
        obj = cls(n_arms=n_arms, alpha=alpha)
        obj.A = A
        obj.b = b
        obj._A_inv = [None] * n_arms
        return obj
