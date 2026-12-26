#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
python3 - "$U" <<'PY'
import socket, ssl, sys, base64, os, json
from urllib.parse import urlsplit
u = urlsplit(sys.argv[1])
host = u.hostname or ""
port = u.port or 443
path = u.path or "/"
key = base64.b64encode(os.urandom(16)).decode()
req = (f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\n"
       f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
       f"Sec-WebSocket-Version: 13\r\nOrigin: https://evil.example\r\n\r\n")
try:
    s = socket.create_connection((host, port), timeout=10)
    if port == 443:
        s = ssl.create_default_context().wrap_socket(s, server_hostname=host)
except Exception as e:
    print("-    connect gagal:", e); raise SystemExit
s.sendall(req.encode())
buf = b""
while b"\r\n\r\n" not in buf:
    d = s.recv(4096)
    if not d:
        break
    buf += d
line = buf.split(b"\r\n", 1)[0].decode(errors="replace")
if "101" not in line:
    print("-    upgrade ditolak:", line); raise SystemExit
print("RPC-WS 101 upgrade diterima (Origin evil.example)")
payload = json.dumps({"jsonrpc": "2.0", "id": 1,
                     "method": "eth_subscribe", "params": ["newHeads"]}).encode()
mask = os.urandom(4)
n = len(payload)
hdr = bytes([0x81, 0x80 | n]) if n < 126 else bytes([0x81, 0x80 | 126]) + n.to_bytes(2, "big")
s.sendall(hdr + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))
s.settimeout(12)
try:
    d = s.recv(4096)
except Exception as e:
    print("-    subscribe tanpa balasan:", e); raise SystemExit
txt = d[2:].decode(errors="replace") if len(d) > 2 else ""
if txt:
    print("RPC-WS eth_subscribe ->", txt[:200])
else:
    print("-    subscribe kosong")
PY
