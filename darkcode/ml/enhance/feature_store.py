"""Cache fitur log di SQLite terpisah (~/.wayangge/featstore.db). Add-on."""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sqlite3

import numpy as np

# --- fallback extract_features kalau wy_mem tidak ada di sys.path ---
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
        min(len(text), 10000) / 1000,
        digits / n,
        special / n,
        len(_ERRORS.findall(text)),
        len(_NETWORK.findall(text)),
        len(_AUTH.findall(text)),
        len(_SUSP.findall(text)),
        repeated / n,
    ], dtype=np.float64)


try:
    from wy_mem.extensions.ml_engine import extract_features, FEATURES as _F
    FEATURES = tuple(_F)
except Exception:
    extract_features = _fallback_extract


DB = pathlib.Path.home() / ".wayangge" / "featstore.db"


def _key(line: str) -> str:
    return hashlib.blake2s(line.encode("utf-8"), digest_size=16).hexdigest()


def _conn(path: pathlib.Path | str = DB) -> sqlite3.Connection:
    p = pathlib.Path(path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p, timeout=5.0)
    c.execute("CREATE TABLE IF NOT EXISTS feat(k TEXT PRIMARY KEY, v TEXT NOT NULL)")
    return c


def get_or_compute(line: str, path: pathlib.Path | str = DB) -> np.ndarray:
    k = _key(line)
    c = _conn(path)
    try:
        row = c.execute("SELECT v FROM feat WHERE k=?", (k,)).fetchone()
        if row is not None:
            return np.asarray(json.loads(row[0]), dtype=float)
        v = extract_features(line)
        c.execute("INSERT OR REPLACE INTO feat(k,v) VALUES(?,?)",
                  (k, json.dumps([float(x) for x in v])))
        c.commit()
        return v
    finally:
        c.close()


def batch(lines: list[str], path: pathlib.Path | str = DB) -> np.ndarray:
    if not lines:
        return np.zeros((0, len(FEATURES)), dtype=float)
    return np.vstack([get_or_compute(x, path) for x in lines])


def stats(path: pathlib.Path | str = DB) -> dict:
    c = _conn(path)
    try:
        n = c.execute("SELECT COUNT(*) FROM feat").fetchone()[0]
        return {"entries": int(n), "path": str(pathlib.Path(path).expanduser())}
    finally:
        c.close()
