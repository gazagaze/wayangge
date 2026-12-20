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

import json
import pathlib

import numpy as np

# Dimensi feature — konsisten antara build_features & LinUCB
TECH_VOCAB = ["wordpress", "drupal", "joomla", "graphql", "jira", "aspnet",
              "nginx", "apache", "cloudflare", "react", "angular", "next",
              "azure", "aws", "s3", "keycloak", "swagger", "laravel", "php"]
CTX_VOCAB = ["waf", "numeric", "auth"]
RESP_VOCAB = ["2xx", "3xx", "4xx", "5xx"]
COARSE_VOCAB = ["cms", "iis", "idp", "spa", "storage", "graphql", "atlassian",
                "lamp", "wafed", "paramnum", "unknown"]
DIM = len(TECH_VOCAB) + len(CTX_VOCAB) + len(RESP_VOCAB) + len(COARSE_VOCAB) + 1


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
    for w in CTX_VOCAB:
        if w == "waf" and ctx.get("waf"):
            x[i] = 1.0
        elif w == "numeric" and ctx.get("param_kind") == "numeric":
            x[i] = 1.0
        elif w == "auth" and ctx.get("auth"):
            x[i] = 1.0
        i += 1
    resp = str(ctx.get("resp") or "")
    for w in RESP_VOCAB:
        if resp.startswith(w[0]):
            x[i] = 1.0
        i += 1
    coarse = str(ctx.get("coarse") or "")
    for w in COARSE_VOCAB:
        if w == coarse:
            x[i] = 1.0
        i += 1
    x[-1] = 1.0  # bias
    return x


class LinUCB:
    def __init__(self, n_arms: int, alpha: float = 0.5):
        self.n_arms = n_arms
        self.alpha = alpha
        self.A = np.stack([np.eye(DIM) for _ in range(n_arms)])
        self.b = np.zeros((n_arms, DIM))

    def select(self, x: np.ndarray, arms: list[str]) -> str:
        """Pilih arm dengan UCB tertinggi. arms: list nama arm (panjang n_arms)."""
        if not arms:
            return ""
        x = x.reshape(-1)
        scores = []
        for i in range(min(self.n_arms, len(arms))):
            A_inv = np.linalg.inv(self.A[i])
            theta = A_inv @ self.b[i]
            ucb = float(theta @ x) + self.alpha * float(np.sqrt(x @ A_inv @ x))
            scores.append((ucb, arms[i]))
        return max(scores)[1]

    def update(self, arm_idx: int, x: np.ndarray, reward: float) -> None:
        x = x.reshape(-1)
        self.A[arm_idx] += np.outer(x, x)
        self.b[arm_idx] += reward * x

    def save(self, path: str | pathlib.Path) -> None:
        path = pathlib.Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, A=self.A, b=self.b, alpha=self.alpha)

    @classmethod
    def load(cls, path: str | pathlib.Path, n_arms: int, alpha: float = 0.5) -> "LinUCB":
        path = pathlib.Path(path)
        if not path.exists():
            return cls(n_arms=n_arms, alpha=alpha)
        d = np.load(path)
        obj = cls(n_arms=n_arms, alpha=alpha)
        obj.A = d["A"]
        obj.b = d["b"]
        return obj
