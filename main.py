#!/usr/bin/env python3
"""Public-data polling sentinel for Railway trial.

Polls public JSON endpoints (no credentials), detects content changes by
hash, keeps a small in-memory change log, and serves a status page.
Stdlib only. Memory-light by design (target < 64MB RSS).
"""
import hashlib
import json
import os
import random
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Public endpoints only. No keys, no account data.
TARGETS = [
    {
        "name": "delphi-markets",
        "url": "https://competition.delphi.fyi/markets.json",
        "interval": 60,
    },
]

STATE = {
    "started_at": time.time(),
    "targets": {},
    "changes": [],  # newest last, capped
}
LOCK = threading.Lock()
MAX_CHANGES = 200


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sentinel/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status, resp.read()


def poll_loop(target):
    name, url, interval = target["name"], target["url"], target["interval"]
    with LOCK:
        STATE["targets"][name] = {
            "url": url, "last_poll": None, "last_status": None,
            "last_hash": None, "polls": 0, "errors": 0, "last_error": None,
        }
    while True:
        try:
            status, body = fetch(url)
            digest = hashlib.sha256(body).hexdigest()[:16]
            now = time.time()
            with LOCK:
                t = STATE["targets"][name]
                changed = t["last_hash"] is not None and digest != t["last_hash"]
                t.update(last_poll=now, last_status=status, polls=t["polls"] + 1)
                if changed:
                    STATE["changes"].append({
                        "target": name, "at": now,
                        "from": t["last_hash"], "to": digest,
                        "bytes": len(body),
                    })
                    del STATE["changes"][:-MAX_CHANGES]
                t["last_hash"] = digest
        except Exception as exc:  # keep polling through transient errors
            with LOCK:
                t = STATE["targets"][name]
                t.update(last_poll=time.time(), errors=t["errors"] + 1,
                         last_error=str(exc)[:200])
        # Humanized jitter around the base interval.
        time.sleep(interval * random.uniform(0.85, 1.15))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        with LOCK:
            snapshot = json.loads(json.dumps(STATE))
        snapshot["uptime_sec"] = int(time.time() - snapshot["started_at"])
        body = json.dumps(snapshot, ensure_ascii=False, indent=1).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    for target in TARGETS:
        threading.Thread(target=poll_loop, args=(target,), daemon=True).start()
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
