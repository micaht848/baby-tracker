#!/usr/bin/env python3
"""Runs Dad Tracker on a Mac: the app's files, the AI proxy and the recall check. Nothing to install but Python 3.9+.

It only listens to this computer (127.0.0.1). Phones reach it through `tailscale serve`, which adds the secure address
and lets in only the family's own devices. See server/README.md. Records stay on each phone; none are stored here.

The AI key is read from a settings file outside this folder (setup_mac.py writes it), never from the code.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recalls  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = Path(os.environ.get("DAD_SETTINGS") or Path.home() / "Library/Application Support/Dad Tracker/settings.json")
DEFAULT_PORT = 8010

# The same limits as netlify/functions/ai.mjs: the server picks the model, the app can only send one message.
MODEL = "claude-haiku-4-5-20251001"
AI_URL = "https://api.anthropic.com/v1/messages"
MAX_TOKENS = 2000
MAX_PROMPT = 6000
MAX_IMAGE = 4 * 1024 * 1024
MAX_BODY = MAX_IMAGE + 200_000
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}

TYPES = {
    ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".json": "application/json", ".webmanifest": "application/manifest+json", ".png": "image/png", ".woff2": "font/woff2",
    ".gz": "application/gzip",
}
SQUEEZE = {".html", ".js", ".css", ".json", ".webmanifest"}


def settings() -> dict:
    try:
        return json.loads(SETTINGS.read_text())
    except (OSError, ValueError):
        return {}


def ai_key() -> str:
    return os.environ.get("ANTHROPIC_API_KEY") or settings().get("anthropic_api_key") or ""


def app_file(path: str) -> Path | None:
    """Only the app itself: files beside index.html, and assets/. Never tests, scripts, this server or hidden files."""
    name = unquote(path).lstrip("/") or "index.html"
    if not re.fullmatch(r"(assets/([\w-]+/)*)?[\w-]+(\.[\w-]+)+", name, re.ASCII):
        return None
    f = (ROOT / name).resolve()
    if f.suffix not in TYPES or ROOT not in f.parents or not f.is_file():
        return None
    return f


_files: dict = {}


def load(f: Path) -> tuple[bytes, bytes | None, str]:
    """The file, a compressed copy and its ETag. Read again when it changes, so an update shows up at once."""
    st = f.stat()
    stamp, had = (st.st_mtime_ns, st.st_size, st.st_ino), _files.get(f)
    if had and had[0] == stamp:
        return had[1]
    body = f.read_bytes()
    small = gzip.compress(body, 6, mtime=0) if f.suffix in SQUEEZE else None
    _files[f] = (stamp, (body, small, '"' + hashlib.sha256(body).hexdigest()[:20] + '"'))
    return _files[f][1]


class Limit:
    """At most `count` requests in `seconds` from one device."""

    def __init__(self, count: int, seconds: int):
        self.count, self.seconds, self.seen, self.lock = count, seconds, defaultdict(deque), threading.Lock()

    def ok(self, who: str) -> bool:
        now = time.monotonic()
        with self.lock:
            q = self.seen[who]
            while q and now - q[0] > self.seconds:
                q.popleft()
            if len(q) >= self.count:
                return False
            q.append(now)
            return True


def clean_content(content):
    """Plain text, or a list with exactly one text part and at most one photo. None for anything else."""
    def ok_text(t):
        return isinstance(t, str) and 0 < len(t) <= MAX_PROMPT

    if isinstance(content, str):
        return content if ok_text(content) else None
    if not isinstance(content, list) or not 1 <= len(content) <= 2 or not all(isinstance(p, dict) for p in content):
        return None
    texts = [p for p in content if p.get("type") == "text"]
    images = [p for p in content if p.get("type") == "image"]
    if len(texts) != 1 or len(images) > 1 or len(texts) + len(images) != len(content) or not ok_text(texts[0].get("text")):
        return None
    out = []
    if images:
        src = images[0].get("source")
        data = src.get("data") if isinstance(src, dict) else None
        if not isinstance(data, str) or not 0 < len(data) <= MAX_IMAGE or src.get("type") != "base64" or src.get("media_type") not in IMAGE_TYPES:
            return None
        out.append({"type": "image", "source": {"type": "base64", "media_type": src["media_type"], "data": data}})
    return out + [{"type": "text", "text": texts[0]["text"]}]


def ask_claude(content, max_tokens: int, key: str) -> list:
    body = json.dumps({"model": MODEL, "max_tokens": max_tokens, "messages": [{"role": "user", "content": content}]}).encode()
    req = urllib.request.Request(AI_URL, body, {"Content-Type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"})
    with urllib.request.urlopen(req, timeout=90, context=recalls.tls()) as r:
        return json.loads(r.read())["content"]


def host_ok(host: str) -> bool:
    """This computer, or its Tailscale name. Anything else is another website pointed at this server."""
    name = re.sub(r":\d+$", "", host.lower())
    extra = {h.strip().lower() for h in os.environ.get("DAD_ALLOWED_HOSTS", "").split(",") if h.strip()}
    return name in {"localhost", "127.0.0.1"} or name.endswith(".ts.net") or name in extra


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "DadTracker", ""
    timeout = 60
    ai_limit, recall_limit = Limit(20, 180), Limit(20, 60)

    def log_message(self, *args) -> None:
        """Questions and product names never go in a log."""

    def send(self, status: int, body: bytes = b"", ctype: str = "application/json", **headers) -> None:
        self.send_response(status)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        for k, v in headers.items():
            self.send_header(k.replace("_", "-"), v)
        if status != 304:
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD" and status != 304:
            self.wfile.write(body)

    def reply(self, status: int, data: dict) -> None:
        if self.command == "POST" and status >= 400:
            self.close_connection = True  # the rest of a refused upload may still be on its way
        self.send(status, json.dumps(data).encode(), Cache_Control="no-store")

    def who(self) -> str:
        return self.headers.get("X-Forwarded-For") or self.client_address[0]

    def do_GET(self) -> None:
        if not host_ok(self.headers.get("Host", "")):
            return self.reply(403, {"error": "Unknown address"})
        url = urlsplit(self.path)
        if url.path == "/api/health":
            return self.reply(200, {"app": "dad-tracker", "ai": bool(ai_key())})
        if url.path == "/api/recalls":
            return self.recall(parse_qs(url.query).get("q", [""])[0])
        if url.path == "/api/ai":
            return self.reply(405, {"error": "Method not allowed"})
        f = app_file(url.path)
        if not f:
            return self.send(404, b"Not found", "text/plain")
        body, small, tag = load(f)
        # no-cache means "ask me first", so a phone never keeps an old file without checking.
        same = {"ETag": tag, "Cache_Control": "no-cache", "Vary": "Accept-Encoding"}
        if tag in self.headers.get("If-None-Match", ""):
            return self.send(304, **same)
        if small and "gzip" in self.headers.get("Accept-Encoding", ""):
            return self.send(200, small, TYPES[f.suffix], Content_Encoding="gzip", **same)
        return self.send(200, body, TYPES[f.suffix], **same)

    do_HEAD = do_GET

    def recall(self, typed: str) -> None:
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.reply(403, {"error": "Origin not allowed"})
        if not self.recall_limit.ok(self.who()):
            return self.reply(429, {"error": "Too many searches"})
        found = recalls.look_up(typed)
        return self.reply(200, found) if found else self.reply(400, {"error": "Type a name"})

    def do_POST(self) -> None:
        host, origin = self.headers.get("Host", ""), self.headers.get("Origin", "")
        if not host_ok(host) or urlsplit(origin).netloc.lower() != host.lower():
            return self.reply(403, {"error": "Origin not allowed"})
        if urlsplit(self.path).path != "/api/ai":
            return self.reply(404, {"error": "Not found"})
        size = self.headers.get("Content-Length", "")
        if not size.isdigit() or int(size) > MAX_BODY:
            return self.reply(413, {"error": "Too big"})
        if not self.ai_limit.ok(self.who()):
            return self.reply(429, {"error": "Too many requests"})
        try:
            body = json.loads(self.rfile.read(int(size)) or b"{}")
        except ValueError:
            return self.reply(400, {"error": "Invalid JSON"})
        messages = body.get("messages") if isinstance(body, dict) else None
        one = messages[0] if isinstance(messages, list) and len(messages) == 1 and isinstance(messages[0], dict) else {}
        content = clean_content(one.get("content")) if one.get("role") == "user" else None
        if not content:
            return self.reply(400, {"error": "Invalid request"})
        asked = body.get("max_tokens")
        tokens = min(max(1, int(asked)), MAX_TOKENS) if isinstance(asked, (int, float)) and asked else MAX_TOKENS
        key = ai_key()
        if not key:
            return self.reply(503, {"error": "No AI key on this server"})
        try:
            return self.reply(200, {"content": ask_claude(content, tokens, key)})
        except urllib.error.HTTPError as e:
            print(f"AI service answered {e.code}", file=sys.stderr, flush=True)
            return self.reply(502, {"error": "AI service error"})
        except Exception as e:
            print(f"AI request failed: {type(e).__name__}", file=sys.stderr, flush=True)
            return self.reply(500, {"error": "AI request failed"})


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address) -> None:
        kind = sys.exc_info()[0]
        if kind and not issubclass(kind, (ConnectionError, TimeoutError)):  # a phone that went away is not news
            print(f"Request failed: {kind.__name__}", file=sys.stderr, flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description="Run Dad Tracker on this computer.")
    p.add_argument("--port", type=int, default=int(settings().get("port") or DEFAULT_PORT))
    port = p.parse_args().port
    print(f"Dad Tracker is running at http://127.0.0.1:{port}", flush=True)
    Server(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
