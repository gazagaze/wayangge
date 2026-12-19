from __future__ import annotations

from pathlib import Path

import pytest

from darkcode.agent import router
from darkcode.tools import bin as _bin  # noqa: F401  (mendaftarkan binary)

YAML = """
rules:
  - signal: "subdomain > 20"
    tool: [subjack, dnsx]
    reason: "takeover dulu"
  - signal: "host live non-CDN"
    tool: [naabu]
"""


@pytest.fixture()
def rules(tmp_path):
    path = tmp_path / "tool-router.yaml"
    path.write_text(YAML)
    return router.load(path)


def test_semua_tool_aturan_terdaftar(rules):
    assert router.problems(rules) == []


def test_tool_hantu_terdeteksi(tmp_path):
    path = tmp_path / "r.yaml"
    path.write_text("rules:\n  - signal: 'x'\n    tool: [tidak_ada_tool]\n")
    assert "belum terdaftar" in router.problems(router.load(path))[0]


def test_plan_pilih_sinyal_cocok(rules):
    picked = router.plan(rules, "ketemu subdomain 42, banyak")
    assert picked[0].tools == ("subjack", "dnsx")


def test_plan_fallback_aturan_terakhir(rules):
    assert router.plan(rules, "entah apa")[-1].tools == ("naabu",)


def test_hint_memuat_semua_aturan(rules):
    body = router.hint(rules)
    assert "subjack" in body and "naabu" in body and "takeover" in body


def test_aturan_asli_punya_mode():
    path = Path("darkcode/tool-router.yaml")
    if not path.is_file():
        pytest.skip("yaml tidak ada")
    rules = router.load(path)
    tanpa = [r.signal for r in rules if not r.mode]
    assert tanpa == []


def test_warning_tool_belum_terpasang(rules, monkeypatch):
    monkeypatch.setattr(router, "have", lambda name: False)
    assert len(router.warnings(rules)) == len(rules[0].tools) + len(rules[1].tools)


def test_hint_menandai_yang_absen(rules, monkeypatch):
    monkeypatch.setattr(router, "have", lambda name: False)
    assert "subjack[x]" in router.hint(rules)


def test_yaml_asli_konsisten():
    path = Path("darkcode/tool-router.yaml")
    if not path.is_file():
        pytest.skip("yaml tidak ada")
    assert router.problems(router.load(path)) == []
