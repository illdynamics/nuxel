from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json,time
page=Path('/run/m23br12/webrtc.html').read_bytes().replace(b"const panel = ",b"send(message); const panel = ").replace(b"const log = ", b"""function send(message) {
  fetch('/result',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,currentTime:video.currentTime,info:byId('info').textContent,sample:byId('sample').textContent})}).catch(()=>{});
}
const log = """).replace(b"inputs.map(d => d.label || '(label hidden)').join(', ');",b"inputs.map(d => d.label || '(label hidden)').join(', '); send('enumerated');")
class H(BaseHTTPRequestHandler):
 def log_message(self,*a): pass
 def do_GET(self):
  if self.path!='/': return self.send_error(404)
  self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(page)
 def do_POST(self):
  if self.path!='/result' or self.headers.get('Origin')!='http://127.0.0.1:18743': return self.send_error(403)
  d=json.loads(self.rfile.read(min(int(self.headers['Content-Length']),2048)))
  print(time.strftime('%T'),json.dumps(d,ensure_ascii=False),flush=True)
  self.send_response(204);self.end_headers()
HTTPServer(('127.0.0.1',18743),H).serve_forever()
