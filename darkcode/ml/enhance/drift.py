"""Deteksi drift distribusi fitur log (median/MAD shift). Pure numpy."""
from __future__ import annotations

import json
import pathlib
import re

import numpy as np

FEATURES = (
    "line_length", "digit_ratio", "special_ratio", "error_density",
    "network_indicator", "auth_indicator", "suspicious_pattern", "repetition_ratio",
)
_ERRORS = re.compile(r"\b(error|failed|denied|exception|timeout|critical)\b", re.I)
_NETWORK = re.compile(r"\b(ip|port|dns|http|https|tcp|udp|connection)\b", re.I)
_AUTH = re.compile(r"\b(login|auth|password|unauthorized|forbidden|session)\b", re.I)
_SUSP = re.compile(r"\b(injection|malware|phishing|traversal|bruteforce|"
                   r"privilege|suspicious|exploit)\b", re.I)


def _fallback_extract(line: str) -> np.ndarray:
    text = line.strip()
    n = max(len(text), 1)
    digits = sum(c.isdigit() for c in text)
    special = sum(not c.isalnum() and not c.isspace() for c in text)
    repeated = sum(text[i] == text[i - 1] for i in range(1, len(text)))
    return np.array([
        min(len(text), 10000) / 1000, digits / n, special / n,
        len(_ERRORS.findall(text)), len(_NETWORK.findall(text)),
        len(_AUTH.findall(text)), len(_SUSP.findall(text)), repeated / n,
    ], dtype=np.float64)


try:
    from wy_mem.extensions.ml_engine import extract_features, FEATURES as _F
    FEATURES = tuple(_F)
except Exception:
    extract_features = _fallback_extract


def _matrix(lines: list[str]) -> np.ndarray:
    if not lines:
        raise ValueError("butuh minimal 1 baris")
    return np.vstack([extract_features(x) for x in lines])


def baseline(lines: list[str]) -> dict:
    m = _matrix(lines)
    med = np.median(m, axis=0)
    mad = np.median(np.abs(m - med), axis=0)
    scale = np.maximum(1.4826 * mad, 0.01)
    return {"median": med.tolist(), "scale": scale.tolist(), "n": len(lines)}


def drift_score(base: dict, lines: list[str], thr: float = 0.5) -> dict:
    med0 = np.asarray(base["median"], dtype=float)
    sc0 = np.asarray(base["scale"], dtype=float)
    m = _matrix(lines)
    med1 = np.median(m, axis=0)
    z = np.abs(med1 - med0) / np.maximum(sc0, 1e-6)
    per_feat = {name: float(v) for name, v in zip(FEATURES, z)}
    agg = float(np.mean(z))
    return {
        "agg": round(agg, 4), "is_drift": agg >= thr,
        "threshold": thr,
        "per_feature": {k: round(v, 4) for k, v in per_feat.items()},
        "n": len(lines),
    }


def save_base(base: dict, path: pathlib.Path | str = "~/.wayangge/drift_base.json") -> pathlib.Path:
    p = pathlib.Path(path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(base, indent=2), encoding="utf-8")
    return p


def load_base(path: pathlib.Path | str = "~/.wayangge/drift_base.json") -> dict | None:
    p = pathlib.Path(path).expanduser()
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))
