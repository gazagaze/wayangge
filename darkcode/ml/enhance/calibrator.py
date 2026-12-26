"""Platt scaling untuk model.json (RPC logistic). Pure numpy, add-on."""
from __future__ import annotations

import json
import pathlib

import numpy as np

DEFAULT_MODEL = pathlib.Path(__file__).resolve().parents[3] / "model.json"
DEFAULT_CAL = pathlib.Path.home() / ".wayangge" / "calibration.json"


def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -60.0, 60.0)))


def load_model(path: pathlib.Path | str = DEFAULT_MODEL) -> dict:
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    return {"w": np.asarray(data["w"], dtype=float), "b": float(data["b"])}


def raw_prob(model: dict, X: np.ndarray) -> np.ndarray:
    X = np.atleast_2d(X)
    return _sigmoid(X @ model["w"] + model["b"])


def fit_platt(raw: np.ndarray, y: np.ndarray,
              lr: float = 0.05, iters: int = 2000) -> dict:
    raw = np.asarray(raw, dtype=float).reshape(-1)
    y = np.asarray(y, dtype=float).reshape(-1)
    p = np.clip(raw, 1e-6, 1.0 - 1e-6)
    z = np.log(p / (1.0 - p))
    a, c = 1.0, 0.0
    for _ in range(iters):
        pred = _sigmoid(a * z + c)
        ga = float(np.mean((pred - y) * z))
        gc = float(np.mean(pred - y))
        a -= lr * ga
        c -= lr * gc
    return {"a": float(a), "c": float(c)}


def apply_platt(cal: dict, raw: np.ndarray) -> np.ndarray:
    p = np.clip(np.asarray(raw, dtype=float), 1e-6, 1.0 - 1e-6)
    z = np.log(p / (1.0 - p))
    return _sigmoid(cal["a"] * z + cal["c"])


def save(cal: dict, path: pathlib.Path | str = DEFAULT_CAL) -> pathlib.Path:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cal, indent=2), encoding="utf-8")
    return p


def load(path: pathlib.Path | str = DEFAULT_CAL) -> dict | None:
    p = pathlib.Path(path)
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))
