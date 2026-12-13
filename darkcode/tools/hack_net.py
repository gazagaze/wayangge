from __future__ import annotations

import asyncio
import ipaddress

from darkcode.tools.base import tool
from darkcode.tools.wordlists import TOP_PORTS


async def _probe(host: str, port: int, timeout: float) -> tuple[int, bool, str]:
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
        banner = ""
        try:
            banner = (await asyncio.wait_for(reader.read(256), 2)).decode(errors="replace").strip()
        except Exception:
            pass
        writer.close()
        return port, True, banner
    except Exception:
        return port, False, ""


@tool("port_scan", "Scan TCP port (top-100 atau rentang).",
      {"type": "object", "properties": {
          "host": {"type": "string"}, "ports": {"type": "string",
          "description": "kosong=top, atau '1-1024', atau '80,443'"},
          "timeout": {"type": "number"}, "concurrency": {"type": "integer"}},
       "required": ["host"]}, danger="network", category="net")
async def port_scan(host: str, ports: str = "", timeout: float = 1.5,
                    concurrency: int = 300) -> str:
    if ports:
        targets: list[int] = []
        for part in ports.split(","):
            if "-" in part:
                a, b = part.split("-")
                targets += list(range(int(a), int(b) + 1))
            else:
                targets.append(int(part))
    else:
        targets = list(TOP_PORTS)
    sem = asyncio.Semaphore(concurrency)
    open_ports = []

    async def worker(port: int):
        async with sem:
            p, ok, banner = await _probe(host, port, timeout)
            if ok:
                open_ports.append(f"{p}/tcp open {('| ' + banner[:80]) if banner else ''}")

    await asyncio.gather(*(worker(p) for p in targets))
    if not open_ports:
        return "(tidak ada port terbuka)"
    return f"Host {host} — {len(open_ports)} terbuka\n" + "\n".join(sorted(open_ports))


@tool("banner_grab", "Ambil banner dari port tertentu.",
      {"type": "object", "properties": {"host": {"type": "string"},
                                        "port": {"type": "integer"}},
       "required": ["host", "port"]}, danger="network", category="net")
async def banner_grab(host: str, port: int) -> str:
    _, ok, banner = await _probe(host, port, 4)
    return banner or ("(port terbuka, tanpa banner)" if ok else "ERROR: tertutup")


@tool("ping_sweep", "Sweep host hidup dalam CIDR (TCP 80/443/22).",
      {"type": "object", "properties": {"cidr": {"type": "string"},
                                        "concurrency": {"type": "integer"}},
       "required": ["cidr"]}, danger="network", category="net")
async def ping_sweep(cidr: str, concurrency: int = 200) -> str:
    net = ipaddress.ip_network(cidr, strict=False)
    sem = asyncio.Semaphore(concurrency)
    alive = []

    async def check(ip):
        async with sem:
            for port in (80, 443, 22, 445):
                _, ok, _ = await _probe(str(ip), port, 0.8)
                if ok:
                    alive.append(str(ip))
                    return

    await asyncio.gather(*(check(ip) for ip in net.hosts()))
    return "\n".join(sorted(alive)) or "(tidak ada host hidup)"


@tool("traceroute", "Traceroute ke host (butuh binary traceroute).",
      {"type": "object", "properties": {"host": {"type": "string"}},
       "required": ["host"]}, danger="network", category="net")
async def traceroute(host: str) -> str:
    proc = await asyncio.create_subprocess_exec(
        "traceroute", "-n", "-w", "2", "-m", "20", host,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    out, _ = await proc.communicate()
    return out.decode(errors="replace")[:8000]


@tool("nmap_scan", "Wrapper nmap bila terpasang.",
       {"type": "object", "properties": {
          "target": {"type": "string"}, "flags": {"type": "string"}},
       "required": ["target"]}, danger="network", category="net")
async def nmap_scan(target: str, flags: str = "-sV -T4 --top-ports 200") -> str:
    import shutil
    if not shutil.which("nmap"):
        return "nmap tidak terpasang; pakai port_scan"
    proc = await asyncio.create_subprocess_exec(
        "nmap", *flags.split(), target, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT)
    out, _ = await proc.communicate()
    return out.decode(errors="replace")[:20000]