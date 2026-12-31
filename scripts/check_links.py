#!/usr/bin/env python3
"""Check external tool URLs listed in index.html."""

import argparse
import concurrent.futures
import json
import sys
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from check_site import INDEX, extract_tools

USER_AGENT = "ai-navigation-link-check/1.0 (+https://github.com/cgxchen123/ai-navigation)"
HEAD_RETRY_CODES = (403, 405, 501)


@dataclass(frozen=True)
class LinkResult:
    name: str
    url: str
    status: str
    code: int | None
    detail: str = ""


def _request(url: str, method: str, timeout: float):
    request = urllib.request.Request(
        url,
        method=method,
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, response.geturl()


def check_url(name: str, url: str, timeout: float) -> LinkResult:
    for method in ("HEAD", "GET"):
        try:
            code, final_url = _request(url, method, timeout)
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in HEAD_RETRY_CODES:
                continue
            if exc.code < 400:
                status = "ok"
            elif exc.code < 500:
                status = "client-error"
            else:
                status = "server-error"
            return LinkResult(name, url, status, exc.code, f"HTTP {exc.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            return LinkResult(name, url, "network-error", None, str(reason))
        else:
            if code < 400:
                detail = "" if final_url == url else f"redirected to {final_url}"
                return LinkResult(name, url, "ok", code, detail)
            if method == "HEAD" and code in HEAD_RETRY_CODES:
                continue
            status = "client-error" if code < 500 else "server-error"
            return LinkResult(name, url, status, code, f"HTTP {code}")
    return LinkResult(name, url, "client-error", 405, "HEAD and GET rejected")


def check_links(tools, timeout: float, workers: int) -> list[LinkResult]:
    def run(tool):
        return check_url(tool.get("name", "?"), tool["url"], timeout)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        return list(pool.map(run, tools))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check external tool links in index.html.")
    parser.add_argument("--timeout", type=float, default=10.0, help="per-request timeout in seconds")
    parser.add_argument("--workers", type=int, default=8, help="concurrent requests")
    parser.add_argument("--json", action="store_true", dest="as_json", help="print machine-readable JSON")
    parser.add_argument("--only-broken", action="store_true", help="only print non-ok results")
    args = parser.parse_args(argv)

    tools = extract_tools(INDEX.read_text(encoding="utf-8"))
    results = check_links(tools, args.timeout, args.workers)
    broken = [result for result in results if result.status != "ok"]

    if args.as_json:
        print(json.dumps([asdict(result) for result in results], ensure_ascii=False, indent=2))
    else:
        for result in results:
            if args.only_broken and result.status == "ok":
                continue
            code = result.code if result.code is not None else "---"
            detail = f" ({result.detail})" if result.detail else ""
            print(f"{result.status:12} {code} {result.name} {result.url}{detail}")
        counts = Counter(result.status for result in results)
        summary = ", ".join(f"{count} {status}" for status, count in sorted(counts.items()))
        print(f"checked {len(results)} links: {summary}")

    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
