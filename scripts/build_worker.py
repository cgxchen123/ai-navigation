#!/usr/bin/env python3
"""Generate worker.js from index.html so the Cloudflare Worker serves the current site."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
WORKER = ROOT / "worker.js"

TEMPLATE = """// Cloudflare Workers script to serve the AI navigation site.
// Generated from index.html by scripts/build_worker.py; do not edit by hand.
const HTML = __HTML__;

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const headers = {
      'content-type': 'text/html; charset=utf-8',
      'access-control-allow-origin': '*',
    };

    // Serve the main HTML
    if (url.pathname === '/' || url.pathname === '/index.html') {
      return new Response(HTML, { headers });
    }

    // SPA fallback - return index.html for all other routes
    return new Response(HTML, { headers });
  },
};
"""


def render_worker(html):
    encoded = json.dumps(html, ensure_ascii=False)
    encoded = encoded.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return TEMPLATE.replace("__HTML__", encoded)


def main():
    html = INDEX.read_text(encoding="utf-8")
    WORKER.write_text(render_worker(html), encoding="utf-8", newline="\n")
    print(f"Wrote {WORKER.relative_to(ROOT)} ({len(html)} chars of HTML)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
