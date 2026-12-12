"""Fetch recent post links from the logged-in Threads home feed.

Reuses the scraper's cookie + egress-forwarder + Playwright launch setup.
Prints JSON list of {url, author, text} to stdout (or --out file).

Usage:
    NO_PROXY="localhost,127.0.0.1" ./venv/bin/python loop/fetch_feed.py \
        --cookies ~/cookies/threads.json \
        --out loop/feed.json --scrolls 6 --limit 30
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

os.environ["NO_PROXY"] = "localhost,127.0.0.1"
os.environ["no_proxy"] = "localhost,127.0.0.1"

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from threadstudio.scrapers.threads_scraper import (  # noqa: E402
    _normalize_playwright_cookies,
    _playwright_proxy,
    ensure_egress_forwarder,
    load_cookies_file,
)

EXTRACT_JS = """() => {
  const out = [];
  const seen = new Set();
  const links = Array.from(document.querySelectorAll('a[href*="/post/"]'));
  for (const a of links) {
    const href = a.getAttribute('href') || '';
    const m = href.match(/\\/(@[A-Za-z0-9._-]+)\\/post\\/([A-Za-z0-9_-]+)/);
    if (!m) continue;
    const url = 'https://www.threads.com/@' + m[1].slice(1) + '/post/' + m[2];
    if (seen.has(url)) continue;
    seen.add(url);
    // Walk up to the post container for a text snippet.
    let el = a;
    for (let i = 0; i < 8 && el; i++) {
      if (el.getAttribute && el.getAttribute('data-pressable-container') === 'true') break;
      el = el.parentElement;
    }
    const scope = el || a.closest('article') || a.parentElement;
    let text = '';
    if (scope) {
      const spans = Array.from(scope.querySelectorAll('span[dir="auto"]'))
        .map(s => (s.innerText || '').trim())
        .filter(t => t.length > 2 && !/^[0-9.,KMB]+$/.test(t));
      text = spans.slice(0, 3).join(' ').slice(0, 220);
    }
    out.push({url, author: m[1].slice(1), text});
  }
  return out;
}"""


def main() -> int:
    ap = argparse.ArgumentParser(description="Lấy link post từ feed Threads đã đăng nhập")
    ap.add_argument("--cookies", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--page", default="https://www.threads.com/")
    ap.add_argument("--scrolls", type=int, default=6)
    ap.add_argument("--limit", type=int, default=30)
    args = ap.parse_args()

    cookies = load_cookies_file(args.cookies)
    print(f"[feed] Đã nạp {len(cookies)} cookie", flush=True)
    if not ensure_egress_forwarder():
        print("[feed] CẢNH BÁO: forwarder không chạy, Chromium có thể không ra mạng", flush=True)

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        proxy = _playwright_proxy()
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled", "--ignore-certificate-errors"],
            proxy=proxy,
        )
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 1600},
            locale="vi-VN",
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        ctx.add_cookies(_normalize_playwright_cookies(cookies))
        page = ctx.new_page()
        page.goto(args.page, wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(4000)

        items: list[dict] = []
        seen_urls: set[str] = set()
        for i in range(args.scrolls):
            batch = page.evaluate(EXTRACT_JS)
            for it in batch:
                if it["url"] not in seen_urls:
                    seen_urls.add(it["url"])
                    items.append(it)
            if len(items) >= args.limit:
                break
            page.mouse.wheel(0, 2400)
            page.wait_for_timeout(1500)
        ctx.close()

    items = items[: args.limit]
    print(f"[feed] Lấy được {len(items)} link", flush=True)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[feed] Đã ghi {out}", flush=True)
    else:
        print(json.dumps(items, ensure_ascii=False, indent=2))
    return 0 if items else 1


if __name__ == "__main__":
    raise SystemExit(main())
