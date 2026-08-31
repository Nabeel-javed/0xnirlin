#!/usr/bin/env python3
"""Local preview server for this GitHub profile README.

Renders README.md to GitHub-flavored HTML and serves it, re-rendering on every
request so edits show up on refresh. Binds to 0.0.0.0:$PORT (default 8000) so it
works in containerized / cloud environments.
"""
from __future__ import annotations

import html
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import markdown

REPO_ROOT = Path(__file__).resolve().parent.parent
README_PATH = REPO_ROOT / "README.md"

MARKDOWN_EXTENSIONS = [
    "extra",          # tables, fenced code, etc.
    "sane_lists",
    "nl2br",
    "toc",
    "pymdownx.tilde",
]

PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    :root {{ color-scheme: light dark; }}
    body {{
      margin: 0;
      background: #f6f8fa;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      color: #1f2328;
    }}
    .markdown-body {{
      max-width: 860px;
      margin: 32px auto;
      padding: 32px 44px;
      background: #ffffff;
      border: 1px solid #d0d7de;
      border-radius: 8px;
      line-height: 1.6;
      word-wrap: break-word;
    }}
    .markdown-body h1, .markdown-body h2 {{
      border-bottom: 1px solid #d0d7de;
      padding-bottom: .3em;
    }}
    .markdown-body h1, .markdown-body h2, .markdown-body h3 {{
      margin-top: 24px;
      margin-bottom: 16px;
      font-weight: 600;
      line-height: 1.25;
    }}
    .markdown-body a {{ color: #0969da; text-decoration: none; }}
    .markdown-body a:hover {{ text-decoration: underline; }}
    .markdown-body table {{
      border-collapse: collapse;
      display: block;
      overflow: auto;
      width: max-content;
      max-width: 100%;
      margin-bottom: 16px;
    }}
    .markdown-body th, .markdown-body td {{
      border: 1px solid #d0d7de;
      padding: 6px 13px;
    }}
    .markdown-body tr:nth-child(2n) {{ background: #f6f8fa; }}
    .markdown-body code {{
      background: rgba(175,184,193,.2);
      padding: .2em .4em;
      border-radius: 6px;
      font-size: 85%;
    }}
    .markdown-body pre {{
      background: #f6f8fa;
      padding: 16px;
      border-radius: 6px;
      overflow: auto;
    }}
    .markdown-body pre code {{ background: transparent; padding: 0; }}
    .markdown-body hr {{ border: 0; border-top: 1px solid #d0d7de; margin: 24px 0; }}
    footer {{
      max-width: 860px;
      margin: 0 auto 32px;
      padding: 0 44px;
      color: #656d76;
      font-size: 12px;
    }}
  </style>
</head>
<body>
  <article class="markdown-body">
{body}
  </article>
  <footer>Rendered from README.md by scripts/preview.py — refresh to see edits.</footer>
</body>
</html>
"""


def render_readme() -> str:
    if not README_PATH.exists():
        return PAGE_TEMPLATE.format(
            title="README not found",
            body="<h1>README.md not found</h1>",
        )
    text = README_PATH.read_text(encoding="utf-8")
    body = markdown.markdown(text, extensions=MARKDOWN_EXTENSIONS)
    title = "Profile README preview"
    return PAGE_TEMPLATE.format(title=html.escape(title), body=body)


class PreviewHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        if self.path in ("/", "/index.html", "/readme"):
            self._send(200, render_readme().encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/healthz":
            self._send(200, b"ok", "text/plain; charset=utf-8")
        else:
            self._send(404, b"Not found", "text/plain; charset=utf-8")

    def do_HEAD(self) -> None:  # noqa: N802
        self.do_GET()

    def log_message(self, fmt: str, *args) -> None:
        # Keep the log concise and on stdout.
        print("[preview] " + (fmt % args))


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "0.0.0.0")
    server = ThreadingHTTPServer((host, port), PreviewHandler)
    print(f"[preview] Serving README.md preview at http://{host}:{port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[preview] Shutting down")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
