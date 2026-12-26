from pathlib import Path

import pytest

from darkcode.agent.context import ToolContext
from darkcode.config import Config
from darkcode.tools import base as tbase
from darkcode.tools import pwn
from darkcode.ui.render import UI


@pytest.fixture
def ctx(tmp_path):
    return ToolContext(
        cfg=Config(root=tmp_path),
        ui=UI(quiet=True),
        root=tmp_path,
        perm="auto",
    )


async def test_arp_sweep_menolak_interface_injection(monkeypatch):
    called = False

    async def fake_exec(*args, **kwargs):
        nonlocal called
        called = True
        return "executed"

    monkeypatch.setattr(pwn, "_exec", fake_exec)

    result = await pwn.arp_sweep("eth0;id")

    assert result.startswith("ERROR:")
    assert called is False


async def test_wifi_scan_menolak_interface_injection(monkeypatch):
    called = False

    monkeypatch.setattr(pwn.shutil, "which", lambda _: None)

    async def fake_exec(*args, **kwargs):
        nonlocal called
        called = True
        return "executed"

    monkeypatch.setattr(pwn, "_exec", fake_exec)

    result = await pwn.wifi_scan("wlan0;id")

    assert result.startswith("ERROR:")
    assert called is False


async def test_exploit_fetch_menolak_id_nonangka(monkeypatch):
    called = False

    async def fake_exec(*args, **kwargs):
        nonlocal called
        called = True
        return "executed"

    monkeypatch.setattr(pwn, "_exec", fake_exec)

    result = await pwn.exploit_fetch("123;id")

    assert result.startswith("ERROR:")
    assert called is False


async def test_pcap_read_menolak_path_di_luar_root(ctx, monkeypatch, tmp_path):
    outside = tmp_path.parent / "outside.pcap"
    outside.write_bytes(b"not a real capture")

    called = False

    async def fake_exec(*args, **kwargs):
        nonlocal called
        called = True
        return "executed"

    monkeypatch.setattr(pwn, "_exec", fake_exec)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.pcap_read(str(outside))
    finally:
        tbase.CTX.reset(token)

    assert result.startswith("ERROR:")
    assert called is False


async def test_pcap_read_menolak_limit_tidak_valid(ctx, monkeypatch):
    called = False

    async def fake_exec(*args, **kwargs):
        nonlocal called
        called = True
        return "executed"

    monkeypatch.setattr(pwn, "_exec", fake_exec)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.pcap_read("capture.pcap", limit=0)
    finally:
        tbase.CTX.reset(token)

    assert result.startswith("ERROR:")
    assert called is False


async def test_pcap_read_menggunakan_argv_dan_path_resolved(
    ctx, monkeypatch
):
    capture = ctx.root / "capture.pcap"
    capture.write_bytes(b"test")

    captured = {}

    async def fake_exec(argv, **kwargs):
        captured["argv"] = argv
        captured["kwargs"] = kwargs
        return "mocked"

    monkeypatch.setattr(pwn, "_exec", fake_exec)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.pcap_read("capture.pcap", limit=25)
    finally:
        tbase.CTX.reset(token)

    assert result == "mocked"
    assert captured["argv"] == [
        "tshark", "-r", str(capture.resolve()), "-c", "25"
    ]


async def test_run_file_memecah_args_tanpa_shell(ctx, monkeypatch):
    script = ctx.root / "sample.py"
    script.write_text("print('mock only')\n")
    script.chmod(0o644)

    captured = {}

    async def fake_exec(argv, **kwargs):
        captured["argv"] = argv
        captured["kwargs"] = kwargs
        return "mocked"

    monkeypatch.setattr(pwn, "_exec", fake_exec)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.run_file(
            "sample.py",
            '--label "hello world" --count 2',
        )
    finally:
        tbase.CTX.reset(token)

    assert result == "mocked"
    assert captured["argv"] == [
        "python3",
        str(script.resolve()),
        "--label",
        "hello world",
        "--count",
        "2",
    ]
    assert script.stat().st_mode & 0o777 == 0o644


async def test_run_file_menolak_path_di_luar_root(ctx, monkeypatch, tmp_path):
    outside = tmp_path.parent / "outside.py"
    outside.write_text("print('outside')")

    called = False

    async def fake_exec(*args, **kwargs):
        nonlocal called
        called = True
        return "executed"

    monkeypatch.setattr(pwn, "_exec", fake_exec)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.run_file(str(outside))
    finally:
        tbase.CTX.reset(token)

    assert result.startswith("ERROR:")
    assert called is False


async def test_run_file_menolak_timeout_tidak_valid(ctx, monkeypatch):
    called = False

    async def fake_exec(*args, **kwargs):
        nonlocal called
        called = True
        return "executed"

    monkeypatch.setattr(pwn, "_exec", fake_exec)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.run_file("sample.py", timeout=0)
    finally:
        tbase.CTX.reset(token)

    assert result.startswith("ERROR:")
    assert called is False


async def test_capture_start_menolak_interface_invalid(monkeypatch):
    from darkcode.tools import session

    async def fake_spawn(*args):
        pytest.fail("spawn tidak boleh dipanggil")

    monkeypatch.setattr(session, "_spawn", fake_spawn)
    result = await pwn.capture_start("eth0;id")
    assert result.startswith("ERROR:")


async def test_capture_start_menggunakan_path_workspace(ctx, monkeypatch):
    from darkcode.tools import session

    captured = {}

    async def fake_spawn(name, argv):
        captured["name"] = name
        captured["argv"] = argv
        return "MOCKED"

    monkeypatch.setattr(session, "_spawn", fake_spawn)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.capture_start(
            "eth0", name="audit_01", filter="tcp port 443"
        )
    finally:
        tbase.CTX.reset(token)

    assert result.startswith("MOCKED")
    assert captured["name"] == "cap-audit_01"
    assert captured["argv"][-1] == "tcp port 443"
    assert str(ctx.root / ".darkcode" / "audit_01.pcap") in captured["argv"]


async def test_capture_start_menolak_name_path_traversal(monkeypatch):
    from darkcode.tools import session

    async def fake_spawn(*args):
        pytest.fail("spawn tidak boleh dipanggil")

    monkeypatch.setattr(session, "_spawn", fake_spawn)
    result = await pwn.capture_start("eth0", name="../outside")
    assert result.startswith("ERROR:")


async def test_serve_dir_menolak_port_invalid(ctx, monkeypatch):
    from darkcode.tools import session

    async def fake_spawn(*args):
        pytest.fail("spawn tidak boleh dipanggil")

    monkeypatch.setattr(session, "_spawn", fake_spawn)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.serve_dir(port=70000)
    finally:
        tbase.CTX.reset(token)

    assert result.startswith("ERROR:")


async def test_serve_dir_menolak_direktori_di_luar_root(
    ctx, monkeypatch, tmp_path
):
    from darkcode.tools import session

    outside = tmp_path.parent / "outside-serve"
    outside.mkdir()

    async def fake_spawn(*args):
        pytest.fail("spawn tidak boleh dipanggil")

    monkeypatch.setattr(session, "_spawn", fake_spawn)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.serve_dir(dir=str(outside))
    finally:
        tbase.CTX.reset(token)

    assert result.startswith("ERROR:")


async def test_serve_dir_bind_hanya_loopback(ctx, monkeypatch):
    from darkcode.tools import session

    captured = {}

    async def fake_spawn(name, argv):
        captured["name"] = name
        captured["argv"] = argv
        return "MOCKED"

    monkeypatch.setattr(session, "_spawn", fake_spawn)

    token = tbase.CTX.set(ctx)
    try:
        result = await pwn.serve_dir(port=8765, dir=".")
    finally:
        tbase.CTX.reset(token)

    assert result == "MOCKED"
    assert captured["name"] == "http-8765"
    assert "127.0.0.1" in captured["argv"]
    assert "0.0.0.0" not in captured["argv"]
    assert str(ctx.root) in captured["argv"]


async def test_msf_handler_menolak_payload_command_injection(monkeypatch):
    from darkcode.tools import session

    async def fake_spawn(*args):
        pytest.fail("spawn tidak boleh dipanggil")

    monkeypatch.setattr(session, "_spawn", fake_spawn)

    result = await pwn.msf_handler(payload="x; exit")
    assert result.startswith("ERROR:")


async def test_msf_handler_menolak_lhost_invalid(monkeypatch):
    from darkcode.tools import session

    async def fake_spawn(*args):
        pytest.fail("spawn tidak boleh dipanggil")

    monkeypatch.setattr(session, "_spawn", fake_spawn)

    result = await pwn.msf_handler(lhost="127.0.0.1;id")
    assert result.startswith("ERROR:")


async def test_msf_handler_menolak_port_invalid(monkeypatch):
    from darkcode.tools import session

    async def fake_spawn(*args):
        pytest.fail("spawn tidak boleh dipanggil")

    monkeypatch.setattr(session, "_spawn", fake_spawn)

    result = await pwn.msf_handler(lport=70000)
    assert result.startswith("ERROR:")


async def test_msf_handler_validasi_input_sebelum_spawn(monkeypatch):
    from darkcode.tools import session

    captured = {}

    async def fake_spawn(name, argv):
        captured["name"] = name
        captured["argv"] = argv
        return "MOCKED"

    monkeypatch.setattr(session, "_spawn", fake_spawn)

    result = await pwn.msf_handler(
        payload="linux/x64/shell_reverse_tcp",
        lhost="127.0.0.1",
        lport=4444,
    )

    assert result == "MOCKED"
    assert captured["name"] == "msf-4444"
    assert captured["argv"][:2] == ["msfconsole", "-q"]
    assert "set LHOST 127.0.0.1" in captured["argv"][3]


async def test_capture_start_menolak_nul_dan_newline():
    assert (await pwn.capture_start("eth0", filter="tcp\x00udp")).startswith("ERROR:")
    assert (await pwn.capture_start("eth0", filter="tcp\nudp")).startswith("ERROR:")
