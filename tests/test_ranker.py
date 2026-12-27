from darkcode.ml import ranker


def test_normalisasi_membatasi_nilai():
    n = ranker.normal({"af_tech": 5, "pernah_menang": 9, "fase_dini": 0.33})
    assert n["af_tech"] == 1.0 and n["pernah_menang"] == 1.0
    assert 0 < n["fase_dini"] < 1


def test_ndcg_sempurna_dan_kosong():
    assert ranker.ndcg(["a", "b"], {"a", "b"}, 5) == 1.0
    assert ranker.ndcg(["x"], {"a"}, 5) == 0.0


def test_latih_menggeser_skor(monkeypatch, tmp_path):
    monkeypatch.setattr(ranker, "W", tmp_path / "r.json")
    monkeypatch.setattr(ranker, "M", tmp_path / "m.json")
    a = {"af_tech": 1, "punya_verify": 1, "pernah_menang": 1}
    c = {"af_tech": 0, "punya_verify": 0, "pernah_menang": 0}
    ranker.latih([(a, c)] * 60)
    b = ranker._muat()
    assert ranker.skor(b, a) > ranker.skor(b, c)
    assert ranker.urut([("x", c), ("y", a)])[0] == "y"
