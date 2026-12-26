"""Kontrak ML dan tangga serang: yang gak boleh berubah tanpa sadar."""
from __future__ import annotations

import pytest

from darkcode.hunt.attack import _kelas, _kena
from darkcode.ml.playbook import hint, seeds, tech_of
from darkcode.ml.reward import reward


def test_rank_menurunkan_reward():
    dasar = reward(0, 5, verified=True)
    assert reward(0, 5, verified=True, rank=1) < dasar
    assert reward(0, 5, verified=True, rank=9) < reward(0, 5, verified=True, rank=2)


def test_duplikat_dan_timeout_lebih_kecil():
    assert reward(0, 5, duplicate=True) < reward(0, 5)
    assert reward(124, 1) < reward(0, 1)


def test_verified_mengalahkan_semua():
    assert reward(1, 0, verified=True) > reward(0, 9)


@pytest.mark.parametrize("url,harap", [
    ("https://a.test/x?id=1", {"idor", "sqli"}),
    ("https://a.test/x?url=b", {"redir", "ssrf"}),
    ("https://a.test/x?file=a", {"lfi", "ssti"}),
    ("https://a.test/x?q=a", {"xss", "sqli", "ssti"}),
])
def test_klasifikasi_parameter(url, harap):
    assert harap <= set(_kelas(url))


def test_tanpa_parameter_kosong():
    assert _kelas("https://a.test/x") == []


@pytest.mark.parametrize("kelas,keluaran", [
    ("lfi", "root:x:0:0:root:/root:/bin/bash"),
    ("cmd", "uid=33(www-data) gid=33(www-data)"),
    ("ssrf", "ami-id\ninstance-id"),
    ("idor", "|idor| len=200"),
    ("cors", "access-control-allow-origin: https://evil-wy.test"),
    ("graphql", '{"data":{"__schema":{"types":[]}}}'),
    ("dirlist", "<title>Index of /</title>"),
    ("headers", "|hdr| hilang: content-security-policy"),
])
def test_penanda_kena(kelas, keluaran):
    assert _kena(kelas, keluaran, "https://a.test/x?q=1")


@pytest.mark.parametrize("kelas,keluaran", [
    ("lfi", "404 Not Found"),
    ("sqli", "starting sqlmap"),
    ("xss", "no reflection"),
])
def test_penanda_bersih(kelas, keluaran):
    assert _kena(kelas, keluaran, "https://a.test/x") == ""


def test_tebakan_teknologi():
    assert "php" in tech_of("x-powered-by: PHP/8.2")
    assert "nextjs" in tech_of("x-powered-by: Next.js")
    assert tech_of("server: nginx") == ""


def test_playbook_terisi():
    assert seeds("laravel")
    assert "ignition" in hint("laravel").lower()
    assert seeds("stack-tak-dikenal") == []
