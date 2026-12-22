#!/usr/bin/env python3
"""Loopback-only GPU telemetry endpoint. Access remotely via SSH tunnel."""
import json
import subprocess
import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path(__file__).resolve().parents[1]

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/health", "/gpus"):
            self.send_error(404)
            return
        if self.path == "/health":
            status, data = 200, {"status": "ok", "service": "turna-node", "version": "0.1"}
        else:
            try:
                p = subprocess.run([sys.executable, str(ROOT / "tools/gpu_inventory.py")],
                                   capture_output=True, text=True, timeout=15)
                data = json.loads(p.stdout)
                status = 200 if p.returncode == 0 else 503
            except (OSError, ValueError, subprocess.SubprocessError):
                status, data = 503, {"status": "error", "devices": []}
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
