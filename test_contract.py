"""Check each client's wire format and HTTP error handling against a v0 fixture."""
import json
import os
import secrets
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

token = secrets.token_hex()
payload = {"request_id": "demo-1", "action": "explain", "args": {"turbine_id": 10}}
queued = {"request_id": "demo-1", "status": "queued"}
done = dict(queued, status="done", result={"text": "example"}, seconds=3.75, credits=5.75)
seen = []


class HubFixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length)) if length else None
        seen.append((self.command, self.path, self.headers.get("Authorization") == "Bearer " + token, body))
        code, data = self.server.reply
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    do_POST = do_GET = respond


drivers = {
    "Python": ["python3", "-c", """
import json, os
from urllib.error import HTTPError
from mira_connect import MiraConnect
url = os.environ['URL']
client = MiraConnect(url+'/hub.submit.json', os.environ['STATUS_URL'], os.environ['TOKEN'])
try:
    result = client.submit('demo-1', 'explain', {'turbine_id': 10}) if os.environ['OP']=='submit' else client.status('demo-1')
except HTTPError as e:
    result = e.code
print(json.dumps(result))
"""],
    "PHP": ["php", "-r", """
require 'MiraConnect.php';
$url = getenv('URL');
$client = new MiraConnect($url.'/hub.submit.json', getenv('STATUS_URL'), getenv('TOKEN'));
try {
    $result = getenv('OP') === 'submit' ? $client->submit('demo-1', 'explain', ['turbine_id'=>10]) : $client->status('demo-1');
} catch (RuntimeException $e) { $result = $e->getCode(); }
echo json_encode($result);
"""],
    "Node": ["node", "--input-type=module", "-e", """
import {MiraConnect} from './mira-connect.mjs';
const url = process.env.URL;
const client = new MiraConnect(url+'/hub.submit.json', process.env.STATUS_URL, process.env.TOKEN);
try {
    const result = process.env.OP === 'submit' ? await client.submit('demo-1','explain',{turbine_id:10}) : await client.status('demo-1');
    console.log(JSON.stringify(result));
} catch (e) { console.log(JSON.stringify(e.status)); }
"""],
}

server = ThreadingHTTPServer(("127.0.0.1", 0), HubFixture)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}"
cases = [
    ("submit", 202, queued), ("submit", 200, done), ("status", 200, done),
    ("submit", 409, {"error": "request_id_conflict"}),
    ("submit", 401, {"error": "unauthorized"}), ("status", 404, {"error": "not_found"}),
]
try:
    for name, command in drivers.items():
        for op, code, data in cases:
            seen.clear()
            server.reply = code, data
            env = dict(os.environ, URL=url, STATUS_URL=url+"/hub.status.{id}.json", TOKEN=token, OP=op, PYTHONDONTWRITEBYTECODE="1")
            output = subprocess.check_output(command, env=env, timeout=35)
            assert json.loads(output) == (data if code < 400 else code)
            expected = ("POST", "/hub.submit.json", True, payload) if op == "submit" else ("GET", "/hub.status.demo-1.json", True, None)
            assert seen == [expected]
        seen.clear()
        env["STATUS_URL"] = f"http://localhost:{server.server_port}/hub.status.{{id}}.json"
        mismatch = subprocess.run(command, env=env, capture_output=True, timeout=10)
        assert mismatch.returncode and b"same hub origin" in mismatch.stderr and not seen
        print(f"{name}: different hub rejected before sending a request")
        print(f"{name}: {len(cases)} contract responses passed")
finally:
    server.shutdown()
    server.server_close()
