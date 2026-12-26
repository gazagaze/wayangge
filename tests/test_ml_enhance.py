"""Test add-on ML enhancement. Tidak mengubah test_ml.py."""
from __future__ import annotations

import numpy as np

from darkcode.ml.enhance import calibrator, ensemble, eval_holdout, feature_store


def test_holdout_shape():
    out = eval_holdout.evaluate(k=5)
    assert out["k"] == 5
    assert out["n"] >= 1
    assert 0.0 <= out["hit_rate"] <= 1.0
    for c in out["cases"]:
        assert "ranked" in c and "expect" in c and "hit_at_k" in c


def test_calibrator_monotonic():
    raw = np.array([0.1, 0.3, 0.5, 0.7, 0.9])
    y = np.array([0, 0, 1, 1, 1])
    cal = calibrator.fit_platt(raw, y)
    out = calibrator.apply_platt(cal, raw)
    assert out.shape == raw.shape
    assert (np.diff(out) >= -1e-9).all()


def test_calibrator_save_load(tmp_path):
    cal = {"a": 1.1, "c": -0.2}
    p = calibrator.save(cal, tmp_path / "cal.json")
    assert p.is_file()
    assert calibrator.load(p) == cal


def test_ensemble_rank_deterministic():
    a = ensemble.ensemble_rank("php", 5, seed=7)
    b = ensemble.ensemble_rank("php", 5, seed=7)
    assert a == b


def test_ensemble_rank_no_rows():
    r = ensemble.ensemble_rank("php", 3, seed=1)
    assert isinstance(r, list)


def test_feature_store_roundtrip(tmp_path):
    db = tmp_path / "feat.db"
    line = "ERROR 2024-01-01 login failed for user admin from 10.0.0.1"
    v1 = feature_store.get_or_compute(line, db)
    v2 = feature_store.get_or_compute(line, db)
    assert v1.shape == v2.shape
    assert np.allclose(v1, v2)


def test_drift_same_distribution():
    from darkcode.ml.enhance import drift
    lines = ["INFO ok"] * 20
    base = drift.baseline(lines)
    res = drift.drift_score(base, lines)
    assert res["agg"] < 0.5
    assert res["is_drift"] is False


def test_drift_shifted():
    from darkcode.ml.enhance import drift
    base = drift.baseline(["INFO ok"] * 20)
    res = drift.drift_score(base, ["CRITICAL exploit injection 999.999.999"] * 20)
    assert res["is_drift"] is True
