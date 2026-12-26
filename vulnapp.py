import sqlite3,urllib.request,sys
from http.server import BaseHTTPRequestHandler,HTTPServer
from urllib.parse import urlparse,parse_qs
C=sqlite3.connect(":memory:",check_same_thread=False)
C.execute("CREATE TABLE u(id INTEGER PRIMARY KEY,user TEXT,pass TEXT,role TEXT,secret TEXT)")
C.executemany("INSERT INTO u VALUES(?,?,?,?,?)",[(1,"admin","s3cr3t_admin","admin","FLAG{admin}"),(2,"gaze","gaze123","user","FLAG{gaze}"),(3,"bob","bob123","user","FLAG{bob}")])
C.commit()
class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def s(self,c,b):
  b=b.encode() if isinstance(b,str) else b
  self.send_response(c);self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
 def do_GET(self):
  p=urlparse(self.path);q=parse_qs(p.query);x=p.path
  if x=="/":self.s(200,"<a href=/login>login</a>")
  elif x=="/login":self.s(200,"<form method=POST action=/login><input name=user><input name=pass><input type=submit></form>")
  elif x.startswith("/users/"):
   try:r=C.execute(f"SELECT id,user,role,secret FROM u WHERE id={x.split('/')[-1]}").fetchone();self.s(200,f"id={r[0]} user={r[1]} role={r[2]} secret={r[3]}" if r else "404")
   except Exception as e:self.s(500,str(e))
  elif x=="/proxy":
   try:self.s(200,urllib.request.urlopen(q.get("url",[""])[0],timeout=5).read().decode(errors="replace"))
   except Exception as e:self.s(500,str(e))
  elif x=="/files":
   try:self.s(200,open(q.get("name",[""])[0]).read())
   except Exception as e:self.s(404,str(e))
  elif x=="/admin":self.s(200,"ADMIN PANEL")
  else:self.s(404,"not found")
 def do_POST(self):
  p=urlparse(self.path);n=int(self.headers.get("Content-Length",0))
  q=parse_qs(self.rfile.read(n).decode(errors="replace"))
  if p.path=="/login":
   try:r=C.execute(f"SELECT id,user,role FROM u WHERE user='{q.get('user',[''])[0]}' AND pass='{q.get('pass',[''])[0]}'").fetchone();self.s(200,f"OK {r}" if r else "401")
   except Exception as e:self.s(500,f"SQL {e}")
  else:self.s(404,"not found")
HTTPServer(("127.0.0.1",int(sys.argv[1]) if len(sys.argv)>1 else 8000),H).serve_forever()
