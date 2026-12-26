import pytest

from darkcode.agent.context import ToolContext
from darkcode.config import Config
from darkcode.tools import base as tbase
from darkcode.tools import git as git_tools
from darkcode.ui.render import UI


@pytest.fixture
def git_ctx(tmp_path):
    return ToolContext(
        cfg=Config(root=tmp_path),
        ui=UI(quiet=True),
        root=tmp_path,
        perm="auto",
    )


async def test_git_tools_terdaftar():
    for name in ("git_status", "git_diff", "git_commit", "git_log", "git_branch"):
        assert name in tbase.REGISTRY


async def test_git_status_memakai_argv(git_ctx, monkeypatch):
    calls = []

    async def fake(argv, **kwargs):
        calls.append(argv)
        return "[exit 0]"

    monkeypatch.setattr(git_tools, "run_process", fake)
    token = tbase.CTX.set(git_ctx)
    try:
        result = await tbase.execute("git_status", {})
    finally:
        tbase.CTX.reset(token)

    assert result == "[exit 0]"
    assert calls == [["git", "status", "--short", "--branch"]]


async def test_git_diff_memakai_argv(git_ctx, monkeypatch):
    calls = []

    async def fake(argv, **kwargs):
        calls.append(argv)
        return "[exit 0]"

    monkeypatch.setattr(git_tools, "run_process", fake)
    token = tbase.CTX.set(git_ctx)
    try:
        result = await tbase.execute(
            "git_diff", {"staged": True, "path": "src/main.py"}
        )
    finally:
        tbase.CTX.reset(token)

    assert result == "[exit 0]"
    assert calls == [["git", "diff", "--cached", "--", "src/main.py"]]


async def test_git_diff_menolak_path_di_luar_proyek(git_ctx, monkeypatch, tmp_path):
    outside = tmp_path.parent / "outside.txt"
    calls = []

    async def fake(argv, **kwargs):
        calls.append(argv)
        return "[exit 0]"

    monkeypatch.setattr(git_tools, "run_process", fake)
    token = tbase.CTX.set(git_ctx)
    try:
        result = await tbase.execute("git_diff", {"path": str(outside)})
    finally:
        tbase.CTX.reset(token)

    assert "di luar direktori proyek" in result
    assert calls == []


@pytest.mark.parametrize("limit", [0, -1, 101, True, "5"])
async def test_git_log_menolak_limit_tidak_valid(git_ctx, monkeypatch, limit):
    calls = []

    async def fake(argv, **kwargs):
        calls.append(argv)
        return "[exit 0]"

    monkeypatch.setattr(git_tools, "run_process", fake)
    token = tbase.CTX.set(git_ctx)
    try:
        result = await tbase.execute("git_log", {"limit": limit})
    finally:
        tbase.CTX.reset(token)

    assert "limit harus antara 1 dan 100" in result
    assert calls == []


async def test_git_log_memakai_argv(git_ctx, monkeypatch):
    calls = []

    async def fake(argv, **kwargs):
        calls.append(argv)
        return "[exit 0]"

    monkeypatch.setattr(git_tools, "run_process", fake)
    token = tbase.CTX.set(git_ctx)
    try:
        result = await tbase.execute("git_log", {"limit": 7})
    finally:
        tbase.CTX.reset(token)

    assert result == "[exit 0]"
    assert calls == [["git", "log", "--oneline", "-n", "7"]]


@pytest.mark.parametrize("name", ["", "-coba", "dua kata", "coba" + chr(0) + "branch"])
async def test_git_branch_menolak_nama_tidak_valid(git_ctx, monkeypatch, name):
    calls = []

    async def fake(argv, **kwargs):
        calls.append(argv)
        return "[exit 0]"

    monkeypatch.setattr(git_tools, "run_process", fake)
    token = tbase.CTX.set(git_ctx)
    try:
        result = await tbase.execute("git_branch", {"name": name})
    finally:
        tbase.CTX.reset(token)

    assert "nama branch tidak valid" in result
    assert calls == []


async def test_git_branch_memakai_argv(git_ctx, monkeypatch):
    calls = []

    async def fake(argv, **kwargs):
        calls.append(argv)
        return "[exit 0]"

    monkeypatch.setattr(git_tools, "run_process", fake)
    token = tbase.CTX.set(git_ctx)
    try:
        result = await tbase.execute(
            "git_branch", {"name": "fitur-uji", "create": True}
        )
    finally:
        tbase.CTX.reset(token)

    assert result == "[exit 0]"
    assert calls == [["git", "switch", "-c", "fitur-uji"]]


@pytest.mark.parametrize("message", ["", "   ", "pesan" + chr(0) + "rusak"])
async def test_git_commit_menolak_pesan_tidak_valid(git_ctx, monkeypatch, message):
    calls = []

    async def fake(argv, **kwargs):
        calls.append(argv)
        return "[exit 0]"

    monkeypatch.setattr(git_tools, "run_process", fake)
    token = tbase.CTX.set(git_ctx)
    try:
        result = await tbase.execute("git_commit", {"message": message})
    finally:
        tbase.CTX.reset(token)

    assert "pesan commit tidak valid" in result
    assert calls == []


async def test_git_commit_memakai_argv(git_ctx, monkeypatch):
    calls = []

    async def fake(argv, **kwargs):
        calls.append(argv)
        return "[exit 0]"

    monkeypatch.setattr(git_tools, "run_process", fake)
    token = tbase.CTX.set(git_ctx)
    try:
        result = await tbase.execute(
            "git_commit", {"message": "uji commit aman"}
        )
    finally:
        tbase.CTX.reset(token)

    assert result == "[exit 0]"
    assert calls == [
        ["git", "add", "-A"],
        ["git", "commit", "-m", "uji commit aman"],
    ]
