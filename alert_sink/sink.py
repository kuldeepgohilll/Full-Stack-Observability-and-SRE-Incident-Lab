"""Tiny Alertmanager webhook receiver so the demo works without Slack/email credentials."""
import json
import sys
from collections import deque
from http.server import BaseHTTPRequestHandler, HTTPServer

RECEIVED = deque(maxlen=50)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        for a in body.get("alerts", []):
            line = (f"[{a['status'].upper()}] {a['labels'].get('alertname')} "
                    f"severity={a['labels'].get('severity')} via {self.path} :: "
                    f"{a.get('annotations', {}).get('summary', '')}")
            RECEIVED.append({"line": line, "alert": a})
            print(line, flush=True)
        self.send_response(200); self.end_headers()

    def do_GET(self):
        payload = json.dumps([r["line"] for r in RECEIVED], indent=2).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5001
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
