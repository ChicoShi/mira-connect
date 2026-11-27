"""Exercise the same wire contract against a loopback server in all three runtimes."""
import json
import os
import secrets
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

token = secrets.token_hex()
seen = []


class Sink(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self):
        size = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(size)) if size else None
        seen.append((self.command, self.path, self.headers["Authorization"] == f"Bearer {token}", body))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    do_GET = do_POST = respond


server = ThreadingHTTPServer(("127.0.0.1", 0), Sink)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/jobs"
env = dict(os.environ, URL=url, TOKEN=token, PYTHONDONTWRITEBYTECODE="1")
clients = [
    ["python3", "-c", """import os
from mira_connect import MiraConnect
u=os.environ['URL']
c=MiraConnect(u,u+'/{id}',os.environ['TOKEN'])
assert c.submit('demo-1','explain',{})['status']==c.status('demo-1')['status']=='ok'"""],
    ["php", "-r", """require 'MiraConnect.php'; $u=getenv('URL');
$c=new MiraConnect($u,$u.'/{id}',getenv('TOKEN'));
if ($c->submit('demo-1','explain',[])['status'] !== 'ok' || $c->status('demo-1')['status'] !== 'ok') exit(1);"""],
    ["node", "--input-type=module", "-e", """import {MiraConnect} from './mira-connect.mjs';
const u=process.env.URL,c=new MiraConnect(u,u+'/{id}',process.env.TOKEN);
if ((await c.submit('demo-1','explain',{})).status!=='ok' || (await c.status('demo-1')).status!=='ok') process.exit(1);"""],
]
try:
    for command in clients:
        seen.clear()
        subprocess.run(command, check=True, env=env, timeout=35)
        assert seen == [
            ("POST", "/jobs", True, {"request_id": "demo-1", "action": "explain", "args": {}}),
            ("GET", "/jobs/demo-1", True, None),
        ]
        print(command[0], "passed")
finally:
    server.shutdown()
    server.server_close()
