#!/usr/bin/env python3
"""Lab lokal: replika kelas bug yang diminta (IDOR, SSRF, 2FA logic, JWT, audience authz, media fetch)."""
import json, os, base64, hmac, hashlib, urllib.request, urllib.parse, re, sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SECRET = b"labsecret"
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lab.db")

def init_db():
    c = sqlite3.connect(DB)
    c.executescript("""
    DROP TABLE IF EXISTS users; DROP TABLE IF EXISTS invoices; DROP TABLE IF EXISTS audiences;
    CREATE TABLE users(id INTEGER PRIMARY KEY, email TEXT, pass TEXT, totp TEXT, role TEXT, phone TEXT);
    CREATE TABLE invoices(id INTEGER PRIMARY KEY, user_id INT, amount TEXT, note TEXT);
    CREATE TABLE audiences(id INTEGER PRIMARY KEY, owner_id INT, name TEXT, members TEXT, revenue TEXT);
    """)
    c.executemany("INSERT INTO users VALUES(?,?,?,?,?,?)", [
        (1, "alice@lab.local", "alicepw", "111111", "user", "+628111111111"),
        (2, "bob@lab.local",   "bobpw",   "222222", "user", "+628222222222"),
        (3, "admin@lab.local", "adminpw", "333333", "admin","+628333333333"),
    ])
    c.executemany("INSERT INTO invoices VALUES(?,?,?,?)", [
        (1001, 1, "Rp 1.500.000", "invoice alice - rahasia"),
        (1002, 2, "Rp 9.900.000", "invoice bob - rahasia"),
        (1003, 3, "Rp 77.000.000","invoice admin - rahasia"),
    ])
    c.executemany("INSERT INTO audiences VALUES(?,?,?,?,?)", [
        (1, 1, "aud-alice", "alice@lab.local", "Rp 10jt"),
        (2, 2, "aud-bob",   "bob@lab.local",   "Rp 250jt"),
        (3, 3, "aud-admin", "admin@lab.local", "Rp 9M"),
    ])
    c.commit(); c.close()

def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def unb64(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def sign(payload: dict) -> str:
    h = b64(json.dumps({"alg":"HS256","typ":"JWT"}).encode())
    p = b64(json.dumps(payload).encode())
    sig = b64(hmac.new(SECRET, f"{h}.{p}".encode(), hashlib.sha256).digest())
    return f"{h}.{p}.{sig}"

def verify(tok: str):
    try:
        h, p, s = tok.split(".")
        hdr = json.loads(unb64(h))
        if hdr.get("alg") == "none":          # BUG: alg none diterima
            return json.loads(unb64(p))
        exp = b64(hmac.new(SECRET, f"{h}.{p}".encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(exp, s):
            return None
        return json.loads(unb64(p))
    except Exception:
        return None

def q(sql, args=()):
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    r = [dict(x) for x in c.execute(sql, args).fetchall()]; c.close(); return r

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, obj, ctype="application/json"):
        body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        try: return json.loads(raw or b"{}")
        except Exception: return {}

    def _auth(self):
        a = self.headers.get("Authorization", "")
        if a.startswith("Bearer "): return verify(a[7:])
        return None

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p, qs = u.path, urllib.parse.parse_qs(u.query)

        if p == "/":
            return self._send(200, {"service":"lab","endpoints":[
                "/login","/me","/invoice/{id}","/audience/{id}","/fetch?url=","/media?src=","/2fa/verify","/admin/users"]})

        if p == "/login":
            b = self._body()
            r = q("SELECT * FROM users WHERE email=? AND pass=?", (b.get("email"), b.get("pass")))
            if not r: return self._send(401, {"error":"bad creds"})
            u_ = r[0]
            return self._send(200, {"token": sign({"uid":u_["id"],"role":u_["role"]}), "totp_required": True})

        if p == "/me":
            a = self._auth()
            if not a: return self._send(401, {"error":"no auth"})
            r = q("SELECT id,email,role,phone FROM users WHERE id=?", (a["uid"],))
            return self._send(200, r[0] if r else {"error":"none"})

        m = re.match(r"^/invoice/(\d+)$", p)
        if m:
            a = self._auth()
            if not a: return self._send(401, {"error":"no auth"})
            r = q("SELECT * FROM invoices WHERE id=?", (int(m.group(1)),))
            return self._send(200, r[0] if r else {"error":"not found"})

        m = re.match(r"^/audience/(\d+)$", p)
        if m:
            a = self._auth()
            if not a: return self._send(401, {"error":"no auth"})
            r = q("SELECT * FROM audiences WHERE id=?", (int(m.group(1)),))
            return self._send(200, r[0] if r else {"error":"not found"})

        if p == "/fetch":
            url = (qs.get("url") or [""])[0]
            if not url: return self._send(400, {"error":"url required"})
            try:
                with urllib.request.urlopen(url, timeout=5) as r:
                    data = r.read(4096)
                return self._send(200, {"url":url,"status":r.status,"body":data.decode("utf-8","replace")})
            except Exception as e:
                return self._send(200, {"url":url,"error":str(e)})

        if p == "/media":
            src = (qs.get("src") or [""])[0]
            if src.startswith("file://"):
                fp = src[7:]
                try:
                    return self._send(200, {"src":src,"content":open(fp,"rb").read(2048).decode("utf-8","replace")})
                except Exception as e:
                    return self._send(200, {"src":src,"error":str(e)})
            try:
                with urllib.request.urlopen(src, timeout=5) as r:
                    return self._send(200, {"src":src,"content":r.read(2048).decode("utf-8","replace")})
            except Exception as e:
                return self._send(200, {"src":src,"error":str(e)})

        if p == "/admin/users":
            a = self._auth()
            if not a: return self._send(401, {"error":"no auth"})
            if a.get("role") != "admin": return self._send(403, {"error":"forbidden"})
            return self._send(200, q("SELECT id,email,role,phone,totp FROM users"))

        if p == "/internal/secret":
            return self._send(200, {"internal":"metadata","aws_key":"AKIA-LAB-FAKE-1234","db":"lab.db"})

        return self._send(404, {"error":"not found"})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path); p = u.path
        if p == "/2fa/verify":
            b = self._body()
            r = q("SELECT * FROM users WHERE email=?", (b.get("email"),))
            if not r: return self._send(404, {"error":"no user"})
            if str(b.get("code")) == r[0]["totp"]:
                return self._send(200, {"ok":True,"token":sign({"uid":r[0]["id"],"role":r[0]["role"]})})
            return self._send(401, {"error":"wrong code"})
        return self._send(404, {"error":"not found"})

if __name__ == "__main__":
    init_db()
    srv = ThreadingHTTPServer(("127.0.0.1", 8080), H)
    print("lab up on 127.0.0.1:8080")
    srv.serve_forever()
