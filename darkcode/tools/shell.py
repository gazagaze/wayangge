from __future__ import annotations


def _kode(c: int, body: str) -> int:
    """curl exit 23 = SIGPIPE karena output dipipa ke head; datanya ada -> sukses."""
    return 0 if c == 23 and body.strip() else c

import asyncio
import re
import os
import signal
from pathlib import Path

from darkcode.tools.base import get_ctx, tool

@tool("run_command", "Jalankan perintah shell. Timeout default 30s.",
      {"type": "object", "properties": {
          "command": {"type": "string"}, "cwd": {"type": "string"},
          "timeout": {"type": "integer"}},
       "required": ["command"]}, danger="exec", category="shell")
async def run_command(command: str, cwd: str = ".", timeout: int = 30, target: str = "") -> str:
    if target and target not in command:
        command = (command + " " + target).strip()
    # resolve_norm: --resolve butuh host:port:ip, bukan URL
    command = re.sub(r"(--resolve[= ]+)https?://", r"\1", command)
    ctx = get_ctx()

    if ctx is None:
        return "ERROR: ToolContext tidak tersedia"
    if command.startswith("timeout "):  # timeout tanpa durasi
        _s = command.split(None, 2)
        if len(_s) >= 2 and not re.fullmatch(r"[\d.]+[smh]?", _s[1]):
            command = "timeout 30 " + command[8:].lstrip()
    if not isinstance(command, str) or not command.strip():
        return "ERROR: command harus berupa string yang tidak kosong"
    if len(command) > 131072 or "\0" in command:
        return "ERROR: ukuran command melewati batas atau mengandung NUL"
    if isinstance(timeout, bool) or not isinstance(timeout, int):
        return "ERROR: timeout harus berupa integer"
    if not 1 <= timeout <= 300:
        return "ERROR: timeout harus antara 1 dan 300 detik"
    if not isinstance(cwd, str) or "\0" in cwd:
        return "ERROR: cwd tidak valid"

    bawaan = cwd == "."
    if bawaan:
        from darkcode.agent import target as _T  # WY_OUT bawaan
        _t = _T.current()
        if not _t:
            _t = str(getattr(ctx, "target", "") or getattr(ctx, "url", "") or "")
            _t = _t.split("//")[-1].split("/")[0].strip()
        if _t:
            cwd = str(Path.home() / ".wayangge" / "out" / _T.bersih(_t))
    try:
        _p = Path(cwd).expanduser()
        if bawaan or _p.is_absolute():
            workdir = _p.resolve()
        else:
            workdir = ctx.resolve(cwd)
        if bawaan:
            workdir.mkdir(parents=True, exist_ok=True)
        else:
            workdir.relative_to(ctx.root.resolve())
    except (ValueError, OSError):
        return "ERROR: cwd berada di luar direktori proyek"
    except Exception as e:
        return f"ERROR: cwd tidak valid: {type(e).__name__}: {e}"

    if not workdir.is_dir():
        return f"ERROR: direktori kerja tidak ditemukan: {workdir}"

    env = {**os.environ, "PAGER": "cat", "GIT_PAGER": "cat", "TERM": "dumb"}
    batas_output = 1024 * 1024

    async def hentikan(proc):
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
        except Exception:
            try:
                proc.kill()
            except ProcessLookupError:
                pass

    # Validasi sintaks tetap dipertahankan, tetapi diberi timeout.
    try:
        cek = await asyncio.create_subprocess_exec(
            "bash", "-n", "-c", command,
            cwd=workdir,
            env=env,
            start_new_session=True,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
    except Exception as e:
        return f"ERROR: gagal memulai pemeriksaan shell: {type(e).__name__}: {e}"

    try:
        cout, _ = await asyncio.wait_for(cek.communicate(), min(timeout, 5))
    except TimeoutError:
        await hentikan(cek)
        await cek.wait()
        return "ERROR: timeout saat memeriksa sintaks shell"
    except Exception as e:
        await hentikan(cek)
        await cek.wait()
        return f"ERROR pemeriksaan sintaks: {type(e).__name__}: {e}"

    if cek.returncode != 0:
        msg = cout.decode(errors="replace")[:600]
        return (
            f"[exit {cek.returncode}] ERROR sintaks shell "
            f"(perintah tidak lengkap?):\n{msg}\n"
            "petunjuk: tulis perintah ke file lalu jalankan, "
            "jangan one-liner berkuot ganda."
        )

    try:
        proc = await asyncio.create_subprocess_shell(
            command,
            executable="/bin/bash",
            cwd=workdir,
            env=env,
            start_new_session=True,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
    except Exception as e:
        return f"ERROR: gagal menjalankan shell: {type(e).__name__}: {e}"

    async def baca_output():
        potongan = []
        tersimpan = 0
        total = 0

        while True:
            chunk = await proc.stdout.read(65536)
            if not chunk:
                break
            total += len(chunk)
            sisa = batas_output - tersimpan
            if sisa > 0:
                bagian = chunk[:sisa]
                potongan.append(bagian)
                tersimpan += len(bagian)

        return b"".join(potongan), total

    selesai = asyncio.gather(baca_output(), proc.wait())

    try:
        (out, total), kode = await asyncio.wait_for(
            asyncio.shield(selesai), timeout
        )
    except TimeoutError:
        await hentikan(proc)
        await selesai
        return f"ERROR: timeout {timeout}s; proses dibunuh"
    except Exception as e:
        await hentikan(proc)
        await selesai
        return f"ERROR proses shell: {type(e).__name__}: {e}"

    body = out.decode(errors="replace")
    if total > batas_output:
        body = (
            f"[output dipotong: {total} byte; batas {batas_output} byte]\n"
            + body
        )

    code = 0 if kode == 23 else kode
    return f"[exit {_kode(code, body)}]\n{body}"

@tool("run_background", "Mulai proses latar belakang, kembalikan PID.",
      {"type": "object", "properties": {"command": {"type": "string"}},
       "required": ["command"]}, danger="exec", category="shell")
async def run_background(command: str) -> str:
    ctx = get_ctx()

    if ctx is None:
        return "ERROR: ToolContext tidak tersedia"
    if not isinstance(command, str) or not command.strip():
        return "ERROR: command harus berupa string yang tidak kosong"
    if len(command) > 131072 or "\0" in command:
        return "ERROR: ukuran command melewati batas atau mengandung NUL"

    try:
        root = ctx.root.resolve()
        if not root.is_dir():
            return "ERROR: direktori proyek tidak ditemukan"

        proc = await asyncio.create_subprocess_shell(
            command,
            cwd=root,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
            start_new_session=True,
        )
    except Exception as e:
        return f"ERROR menjalankan proses latar belakang: {type(e).__name__}: {e}"

    return f"PID {proc.pid}: {command}"


@tool("run_process", "Jalankan program dengan argumen terpisah tanpa shell.",
      {"type": "object", "properties": {
          "argv": {"type": "array", "items": {"type": "string"}},
          "cwd": {"type": "string"},
          "timeout": {"type": "integer"}},
       "required": ["argv"]}, danger="exec", category="shell")
async def run_process(argv: list[str], cwd: str = ".", timeout: int = 30) -> str:
    ctx = get_ctx()

    if not isinstance(argv, list) or not argv:
        return "ERROR: argv harus berupa daftar argumen yang tidak kosong"
    if any(not isinstance(x, str) for x in argv):
        return "ERROR: semua elemen argv harus berupa string"
    if len(argv) > 256 or sum(len(x) for x in argv) > 131072:
        return "ERROR: ukuran argv melewati batas"
    if not argv[0] or any("\0" in x for x in argv):
        return "ERROR: argv mengandung argumen tidak valid"
    if isinstance(timeout, bool) or not isinstance(timeout, int):
        return "ERROR: timeout harus berupa integer"
    if not 1 <= timeout <= 300:
        return "ERROR: timeout harus antara 1 dan 300 detik"
    if ctx is None:
        return "ERROR: ToolContext tidak tersedia"

    workdir = ctx.resolve(cwd)
    try:
        workdir.relative_to(ctx.root.resolve())
    except ValueError:
        return "ERROR: cwd berada di luar direktori proyek"

    if not workdir.is_dir():
        return f"ERROR: direktori kerja tidak ditemukan: {workdir}"

    env = {**os.environ, "PAGER": "cat", "GIT_PAGER": "cat", "TERM": "dumb"}
    batas_output = 1024 * 1024

    try:
        proc = await asyncio.create_subprocess_exec(
            *argv,
            cwd=workdir,
            env=env,
            start_new_session=True,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
    except FileNotFoundError:
        return f"ERROR: program tidak ditemukan: {argv[0]}"
    except Exception as e:
        return f"ERROR: {type(e).__name__}: {e}"

    async def baca_output():
        potongan = []
        tersimpan = 0
        total = 0

        while True:
            chunk = await proc.stdout.read(65536)
            if not chunk:
                break

            total += len(chunk)
            sisa = batas_output - tersimpan
            if sisa > 0:
                bagian = chunk[:sisa]
                potongan.append(bagian)
                tersimpan += len(bagian)

        return b"".join(potongan), total

    selesai = asyncio.gather(baca_output(), proc.wait())

    try:
        (out, total), kode = await asyncio.wait_for(
            asyncio.shield(selesai), timeout
        )
    except TimeoutError:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
        except Exception:
            proc.kill()

        await selesai
        return f"ERROR: timeout {timeout}s; proses dibunuh"

    body = out.decode(errors="replace")
    if total > batas_output:
        body = (
            f"[output dipotong: {total} byte; batas {batas_output} byte]\n"
            + body
        )

    return f"[exit {_kode(kode, body)}]\n{body}"
