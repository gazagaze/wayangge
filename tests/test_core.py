from pathlib import Path

import pytest

from darkcode.agent.context import ToolContext
from darkcode.config import Config
from darkcode.tools import base as tbase
from darkcode.ui.render import UI


@pytest.fixture
def ctx(tmp_path: Path) -> ToolContext:
    (tmp_path / "a.txt").write_text("halo dunia\nbaris dua\n")
    cfg = Config(root=tmp_path)
    return ToolContext(cfg=cfg, ui=UI(quiet=True), root=tmp_path, perm="auto")


async def test_write_and_read(ctx):
    token = tbase.CTX.set(ctx)
    try:
        await tbase.execute("write_file", {"path": "b.txt", "content": "x"})
        out = await tbase.execute("read_file", {"path": "b.txt"})
    finally:
        tbase.CTX.reset(token)
    assert "x" in out


async def test_edit_requires_unique(ctx):
    token = tbase.CTX.set(ctx)
    try:
        dup = await tbase.execute("edit_file", {"path": "a.txt", "old": "a", "new": "z"})
        ok = await tbase.execute("edit_file", {"path": "a.txt", "old": "dunia", "new": "semua"})
    finally:
        tbase.CTX.reset(token)
    assert "muncul" in dup
    assert "OK" in ok


async def test_missing_tool():
    out = await tbase.execute("tidak_ada", {})
    assert out.startswith("ERROR")


def test_registry_nonempty():
    assert "read_file" in tbase.REGISTRY
    assert "port_scan" in tbase.REGISTRY