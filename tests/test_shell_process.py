import sys

import pytest

from darkcode.agent.context import ToolContext
from darkcode.config import Config
from darkcode.tools import base as tbase
from darkcode.ui.render import UI


@pytest.fixture
def process_ctx(tmp_path):
    return ToolContext(
        cfg=Config(root=tmp_path),
        ui=UI(quiet=True),
        root=tmp_path,
        perm="auto",
    )


async def test_run_process_meneruskan_argumen_literal(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        payload = "$(touch /tmp/wy_process_injection); echo test"
        result = await tbase.execute("run_process", {
            "argv": [
                sys.executable,
                "-c",
                "import sys; print(sys.argv[1])",
                payload,
            ],
        })
    finally:
        tbase.CTX.reset(token)

    assert "[exit 0]" in result
    assert payload in result


async def test_run_process_menolak_cwd_di_luar_proyek(process_ctx, tmp_path):
    outside = tmp_path.parent
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_process", {
            "argv": [sys.executable, "-c", "print('jalan')"],
            "cwd": str(outside),
        })
    finally:
        tbase.CTX.reset(token)

    assert "di luar direktori proyek" in result


async def test_run_process_diblokir_readonly(process_ctx):
    process_ctx.perm = "readonly"
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_process", {
            "argv": [sys.executable, "-c", "print('jalan')"],
        })
    finally:
        tbase.CTX.reset(token)

    assert "diblokir" in result


def test_run_process_terdaftar_dan_masuk_lite():
    assert "run_process" in tbase.REGISTRY
    assert "run_process" in tbase.LITE


async def test_run_process_membatasi_output(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_process", {
            "argv": [
                sys.executable, "-c",
                "print('A' * (2 * 1024 * 1024))",
            ],
        })
    finally:
        tbase.CTX.reset(token)

    assert "[exit 0]" in result
    assert "output dipotong" in result
    assert len(result) < 1_100_000


async def test_run_process_membatasi_timeout(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_process", {
            "argv": [sys.executable, "-c", "import time; time.sleep(5)"],
            "timeout": 1,
        })
    finally:
        tbase.CTX.reset(token)

    assert "timeout 1s" in result


async def test_run_process_menolak_timeout_tidak_valid(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_process", {
            "argv": [sys.executable, "-c", "print('jalan')"],
            "timeout": 301,
        })
    finally:
        tbase.CTX.reset(token)

    assert "antara 1 dan 300" in result


async def test_run_command_mempertahankan_pipe(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_command", {
            "command": "printf 'alpha\\nbeta\\n' | grep beta",
        })
    finally:
        tbase.CTX.reset(token)

    assert "[exit 0]" in result
    assert "beta" in result


async def test_run_command_menolak_cwd_di_luar_proyek(process_ctx, tmp_path):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_command", {
            "command": "pwd",
            "cwd": str(tmp_path.parent),
        })
    finally:
        tbase.CTX.reset(token)

    assert "di luar direktori proyek" in result


async def test_run_command_membatasi_timeout(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_command", {
            "command": "sleep 5",
            "timeout": 1,
        })
    finally:
        tbase.CTX.reset(token)

    assert "timeout 1s" in result


async def test_run_command_menolak_timeout_tidak_valid(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_command", {
            "command": "echo jalan",
            "timeout": 301,
        })
    finally:
        tbase.CTX.reset(token)

    assert "antara 1 dan 300" in result


async def test_run_command_membatasi_output(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_command", {
            "command": "yes A | head -c 2097152",
        })
    finally:
        tbase.CTX.reset(token)

    assert "[exit 0]" in result
    assert "output dipotong" in result
    assert len(result) < 25000


async def test_run_background_menolak_command_kosong(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_background", {"command": " "})
    finally:
        tbase.CTX.reset(token)

    assert "tidak kosong" in result


async def test_run_background_memulai_proses(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_background", {
            "command": "sleep 2",
        })
    finally:
        tbase.CTX.reset(token)

    assert result.startswith("PID ")


async def test_run_process_menolak_nul(process_ctx):
    token = tbase.CTX.set(process_ctx)
    try:
        result = await tbase.execute("run_process", {
            "argv": ["printf", "teks" + chr(0) + "berbahaya"],
        })
    finally:
        tbase.CTX.reset(token)

    assert "argumen tidak valid" in result
