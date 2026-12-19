from __future__ import annotations

import dataclasses
import json
import time
from contextlib import contextmanager

import pytest

from darkcode.config import Config
from darkcode.llm import fake
from darkcode.tools.base import tool

try:
    from fastapi.testclient import TestClient

    from darkcode.server.app import create_app
except ModuleNotFoundError:  # pragma: no cover
    pytest.skip("butuh fastapi + httpx", allow_module_level=True)

TOKEN = "rahasia"
H = {"x-token": TOKEN}


@tool("tulis_test", "tool yang butuh izin", {"type": "object", "properties": {}},
      danger="write", category="test")
async def tulis_test() -> str:
    return "ditulis"


@tool("net_test", "tool network read-only", {"type": "object", "properties": {}},
      danger="network", category="test")
async def net_test() -> str:
    return "jaringan ok"


def _cfg(permissions="readonly"):
    cfg = Config()
    model = dataclasses.replace(cfg.model, provider="fake")
    return dataclasses.replace(cfg, model=model, permissions=permissions)


@contextmanager
def client_ro():
    with TestClient(create_app(_cfg(), token=TOKEN)) as c:
        yield c


@pytest.fixture()
def client():
    with TestClient(create_app(_cfg(), token=TOKEN)) as c:
        yield c


def _done(events):
    assert events[-1]["status"] == "done", events[-1].get("error")
    return events


def _done(events):
    assert events[-1]["status"] == "done", events[-1].get("error")
    return events


def _drain(c, job_id):
    out = []
    with c.stream("GET", f"/jobs/{job_id}/events", headers=H) as r:
        assert r.status_code == 200
        for line in r.iter_lines():
            if line.startswith("data: "):
                out.append(json.loads(line[6:]))
    return out


def test_auth(client):
    assert client.get("/health").status_code == 200
    assert client.get("/jobs").status_code == 401
    assert client.get("/jobs", headers=H).json() == []


def test_job_selesai(client, monkeypatch):
    monkeypatch.setattr(fake, "SCRIPT", [{"text": "halo dunia"}])
    job = client.post("/jobs", json={"task": "sapa"}, headers=H).json()
    events = _done(_drain(client, job["id"]))
    assert events[0]["type"] == "snapshot"
    assert any(e["type"] == "delta" for e in events)
    assert events[-1]["status"] == "done"
    assert "halo dunia" in events[-1]["result"]


def test_tool_dipanggil(client, monkeypatch):
    monkeypatch.setattr(fake, "SCRIPT", [
        {"text": "", "calls": [{"id": "c1", "name": "external_status", "args": {}}]},
        {"text": "selesai"},
    ])
    job = client.post("/jobs", json={"task": "cek binary"}, headers=H).json()
    events = _done(_drain(client, job["id"]))
    assert any(e["type"] == "tool" and "external_status" in e["text"] for e in events)
    assert events[-1]["status"] == "done"


def test_readonly_dipaksa(client, monkeypatch):
    monkeypatch.setattr(fake, "SCRIPT", [{"text": "x"}])
    job = client.post("/jobs", json={"task": "baca", "perm": "auto", "readonly": True},
                      headers=H).json()
    assert job["perm"] == "readonly"
    assert job["readonly"] is True


def test_cancel(client, monkeypatch):
    monkeypatch.setattr(fake, "SCRIPT", [{"text": "", "sleep": 5}])
    job = client.post("/jobs", json={"task": "lama"}, headers=H).json()
    r = client.post(f"/jobs/{job['id']}/cancel", headers=H)
    assert r.status_code == 200, client.get(f"/jobs/{job['id']}", headers=H).json()
    events = _drain(client, job["id"])
    assert events[-1]["status"] == "cancelled"


def test_404(client):
    assert client.get("/jobs/xxx", headers=H).status_code == 404
    assert client.post("/jobs/xxx/cancel", headers=H).status_code == 404


def test_konfirmasi_ask(monkeypatch):
    monkeypatch.setattr(fake, "SCRIPT", [
        {"text": "", "calls": [{"id": "c1", "name": "tulis_test", "args": {}}]},
        {"text": "selesai"},
    ])
    with TestClient(create_app(_cfg("ask"), token=TOKEN)) as c:
        job = c.post("/jobs", json={"task": "tulis"}, headers=H).json()
        pending = []
        for _ in range(60):
            snap = c.get(f"/jobs/{job['id']}", headers=H).json()
            pending = snap["pending"]
            if pending or snap["status"] in {"done", "error"}:
                break
            time.sleep(0.05)
        assert pending, snap
        r = c.post(f"/jobs/{job['id']}/answer",
                   json={"confirm_id": pending[0], "ok": True, "always": True}, headers=H)
        assert r.status_code == 200
        events = _done(_drain(c, job["id"]))
        assert any(e["type"] == "confirm" for e in events)
        assert events[-1]["result"] == "selesai"


def test_konfirmasi_ditolak(monkeypatch):
    monkeypatch.setattr(fake, "SCRIPT", [
        {"text": "", "calls": [{"id": "c1", "name": "tulis_test", "args": {}}]},
        {"text": "selesai"},
    ])
    with TestClient(create_app(_cfg("ask"), token=TOKEN)) as c:
        job = c.post("/jobs", json={"task": "tulis"}, headers=H).json()
        pending = []
        for _ in range(60):
            snap = c.get(f"/jobs/{job['id']}", headers=H).json()
            pending = snap["pending"]
            if pending:
                break
            time.sleep(0.05)
        assert pending, snap
        c.post(f"/jobs/{job['id']}/answer",
               json={"confirm_id": pending[0], "ok": False}, headers=H)
        events = _done(_drain(c, job["id"]))
        assert any(e["type"] == "tool" and "diblokir" in e["text"] for e in events)


def test_readonly_network_diizinkan(monkeypatch):
    monkeypatch.setattr(fake, "SCRIPT", [
        {"text": "", "calls": [{"id": "c1", "name": "net_test", "args": {}}]},
        {"text": "selesai"},
    ])
    with client_ro() as c:
        job = c.post("/jobs", json={"task": "cek"}, headers=H).json()
        events = _done(_drain(c, job["id"]))
    assert any(e["type"] == "tool" and "jaringan ok" in e["text"] for e in events)
    assert events[-1]["result"] == "selesai"


def test_dua_klien_dapat_event_sama(client, monkeypatch):
    monkeypatch.setattr(fake, "SCRIPT", [{"text": "halo"}])
    job = client.post("/jobs", json={"task": "sapa"}, headers=H).json()
    first = _done(_drain(client, job["id"]))
    second = _done(_drain(client, job["id"]))
    for events in (first, second):
        assert any(e["type"] == "delta" for e in events)
        assert events[-1]["status"] == "done"
    assert "halo" in second[-1]["result"]


def test_subscriber_dibersihkan(client, monkeypatch):
    monkeypatch.setattr(fake, "SCRIPT", [{"text": "x"}])
    job = client.post("/jobs", json={"task": "sapa"}, headers=H).json()
    _drain(client, job["id"])
    stored = client.app.state.manager.jobs[job["id"]]
    assert stored.subscribers == set()
    assert stored.log


def test_log_dibatasi(monkeypatch):
    from darkcode.server.jobs import LOG_LIMIT, Job

    job = Job(task="t", perm="readonly")
    for i in range(LOG_LIMIT + 500):
        job.emit({"type": "delta", "text": str(i)})
    assert len(job.log) <= LOG_LIMIT
    assert job.log[-1]["text"] == str(LOG_LIMIT + 499)
