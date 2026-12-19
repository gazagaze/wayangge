from __future__ import annotations

import asyncio

import pytest

from darkcode.tools import base
from darkcode.tools import bin as binmod
from darkcode.tools.base import REGISTRY, registry


@pytest.mark.parametrize("name", sorted(binmod.BINARIES))
def test_binary_terdaftar_dengan_timeout(name):
    spec = REGISTRY[name]
    assert spec.danger == "network"
    assert spec.category
    assert binmod.BINARIES[name][1] >= 60


def test_zaproxy_timeout_panjang():
    assert binmod.BINARIES["zaproxy"][1] == 900


def test_binary_skip_kalau_nama_dipakai(monkeypatch):
    monkeypatch.setitem(REGISTRY, "curl", base.ToolSpec("curl", "python", {}, None))
    binmod.register_binary("curl", "binary", 60)
    assert REGISTRY["curl"].description == "python"


def test_binary_tidak_terpasang(monkeypatch):
    monkeypatch.setattr(binmod, "have", lambda name: False)
    out = asyncio.run(registry.call("nuclei", {"args": []}))
    assert out.startswith("ERROR: nuclei tidak terpasang")


def test_binary_jalan(monkeypatch):
    monkeypatch.setattr(binmod, "have", lambda name: True)

    async def fake_exec(binary, args, timeout):
        return f"out {binary} {' '.join(args)}"

    monkeypatch.setattr(binmod, "_exec", fake_exec)
    out = asyncio.run(registry.call("dnsx", {"args": ["-silent"]}))
    assert out.startswith("[dnsx -silent]")
    assert "out dnsx -silent" in out
