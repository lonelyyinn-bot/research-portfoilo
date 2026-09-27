#!/usr/bin/env python3
"""Preview the generated site locally with production-like behaviour.

    python serve.py                  # http://127.0.0.1:8000/
    python serve.py --port 8080

Serves dist/ the way the static hosts in the README do: /path/ serves
/path/index.html, the 301 rules in dist/_redirects are applied, unknown URLs
get dist/404.html with a 404 status, and directories are never listed.
Standard library only; for local preview, not for production.
"""

import argparse
import functools
import http.server
import os
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_redirects(site):
    """Read "source target status" lines (Netlify/Cloudflare syntax). Domain
    rules (https://www.example.com/* ...) only apply on the live host."""
    rules = []
    path = site / "_redirects"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[0].startswith("/"):
                rules.append((parts[0], parts[1], int(parts[2].rstrip("!"))))
    return rules


def match_redirect(rules, path):
    for source, target, status in rules:
        if source.endswith("*"):
            prefix = source[:-1]
            if path.startswith(prefix):
                return target.replace(":splat", path[len(prefix):]), status
        elif path == source:
            return target, status
    return None


class Handler(http.server.SimpleHTTPRequestHandler):
    rules = []
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml",
        ".xml": "application/xml; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
    }

    def send_head(self):
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        hit = match_redirect(self.rules, path)
        if hit:
            target, status = hit
            self.send_response(status)
            self.send_header("Location", target)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        return super().send_head()

    def list_directory(self, path):
        self.send_error(404)
        return None

    def send_error(self, code, message=None, explain=None):
        page = Path(self.directory) / "404.html"
        if code != 404 or not page.exists():
            return super().send_error(code, message, explain)
        body = page.read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", default=str(ROOT / "dist"), help="site directory (default: dist)")
    parser.add_argument("--host", default="127.0.0.1", help="address to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)), help="port (default: 8000)")
    args = parser.parse_args(argv)

    site = Path(args.dir).resolve()
    if not (site / "index.html").exists():
        print(f"error: {site}/index.html not found; run `python build.py` first", file=sys.stderr)
        return 1
    Handler.rules = load_redirects(site)
    handler = functools.partial(Handler, directory=str(site))
    with http.server.ThreadingHTTPServer((args.host, args.port), handler) as server:
        print(f"Serving {site} at http://{args.host}:{args.port}/ "
              f"({len(Handler.rules)} redirect rules). Press Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
