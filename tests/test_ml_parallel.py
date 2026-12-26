"""Test add-on: parallel, vuln_search, fallback."""
from __future__ import annotations

import asyncio

from darkcode.ml.enhance import fallback, parallel, vuln_search


def test_parallel_runs_all():
    async def ok():
        return "ok"

    async def bad():
        raise RuntimeError("boom")

    jobs = [
        parallel.Job("a", ok, timeout=5),
        parallel.Job("b", bad, timeout=5),
    ]
    res = parallel.run_parallel_sync(jobs, max_concurrent=2)
    assert len(res) == 2
    assert res[0].ok and res[0].value == "ok"
    assert not res[1].ok and "boom" in res[1].error


def test_parallel_timeout():
    async def slow():
        await asyncio.sleep(5)
        return "late"

    res = parallel.run_parallel_sync([parallel.Job("s", slow, timeout=0.1)])
    assert not res[0].ok and "timeout" in res[0].error


def test_parallel_summary():
    async def ok():
        return 1

    res = parallel.run_parallel_sync([parallel.Job("a", ok, timeout=1)])
    s = parallel.summarize(res)
    assert s["total"] == 1 and s["ok"] == 1 and s["ok_names"] == ["a"]


def test_vuln_search_tech():
    c = vuln_search.candidates_for("php")
    assert "sqli" in c and "lfi" in c
    c2 = vuln_search.candidates_for("graphql api")
    assert "graphql" in c2 and "nosql" in c2


def test_vuln_search_ctx():
    c = vuln_search.candidates_for("nginx", {"waf": True})
    assert "waf" in c or "smuggle" in c


def test_vuln_search_unknown():
    c = vuln_search.candidates_for("xyzzy")
    assert c == vuln_search.TECH_VULNS["unknown"]


def test_fallback_chain():
    ch = fallback.chain_for("sqli")
    assert ch.paths
    # record semua tool dari semua path sebagai gagal
    for path in ch.paths:
        for tool in path:
            ch.record(tool, False, "no hit")
    assert ch.exhausted() is True
    assert ch.next_path() is None


def test_fallback_summary():
    ch = fallback.chain_for("xss")
    ch.record("kxss", True, "found")
    s = ch.summary()
    assert s["name"] == "xss"
    assert any(t == "kxss" and ok for t, ok, _ in s["attempts"])
