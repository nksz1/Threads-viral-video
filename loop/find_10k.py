"""Tìm bài Threads viral >= 10k like để làm video.

Phase 1: quét feed + trang search theo chủ đề, trích số like NGAY TỪ DOM
       (hàng nút like/reply/repost hiển thị "279\n27\n2\n11" -> like = số đầu).
Phase 2: với ứng viên like >= 10k, scrape thật để verify like + đếm đoạn dùng được.

Usage:
    NO_PROXY="localhost,127.0.0.1" ./venv/bin/python loop/find_10k.py \
        --cookies ~/cookies/threads.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import os
os.environ["NO_PROXY"] = "localhost,127.0.0.1"
os.environ["no_proxy"] = "localhost,127.0.0.1"

from threadstudio.scrapers.threads_scraper import (  # noqa: E402
    _normalize_playwright_cookies,
    _playwright_proxy,
    ensure_egress_forwarder,
    load_cookies_file,
    scrape_threads_url,
)

COOKIES = str(Path.home() / "cookies" / "threads.json")
SEEN = ROOT / "loop" / "seen.json"
POOL_OUT = ROOT / "loop" / "feed_10k_pool.json"
FINAL_OUT = ROOT / "loop" / "feed_10k.json"

TOPICS = [
    "tâm sự", "chia tay", "lương", "crush", "drama", "gia đình",
    "đồng nghiệp", "người yêu", "tiền", "bồ", "sếp", "thất tình",
]

EXTRACT_JS = """() => {
  const out = [];
  const seen = new Set();
  const links = Array.from(document.querySelectorAll('a[href*="/post/"]'));
  const COUNT_RE = /^[\\d][\\d.,\\sKkMmNnTt]*(\\n[\\d][\\d.,\\sKkMmNnTt]*)+$/;
  for (const a of links) {
    const href = a.getAttribute('href') || '';
    const m = href.match(/\\/(@[A-Za-z0-9._-]+)\\/post\\/([A-Za-z0-9_-]+)/);
    if (!m) continue;
    const url = 'https://www.threads.com/@' + m[1].slice(1) + '/post/' + m[2];
    if (seen.has(url)) continue;
    seen.add(url);
    let el = a;
    for (let i = 0; i < 8 && el; i++) {
      if (el.getAttribute && el.getAttribute('data-pressable-container') === 'true') break;
      el = el.parentElement;
    }
    const scope = el || a.closest('article') || a.parentElement;
    let text = '';
    let likesRaw = '';
    if (scope) {
      const spans = Array.from(scope.querySelectorAll('span[dir="auto"]'))
        .map(s => (s.innerText || '').trim())
        .filter(t => t.length > 2 && !/^[0-9.,KMB]+$/.test(t));
      text = spans.slice(0, 3).join(' ').slice(0, 220);
      // Hàng số lượng like/reply/repost: "279\\n27\\n2\\n11" -> số đầu là like.
      const cands = [];
      for (const e of scope.querySelectorAll('*')) {
        const t = (e.innerText || '').trim();
        if (!COUNT_RE.test(t)) continue;
        const lines = t.split('\\n').map(s => s.trim()).filter(Boolean);
        if (lines.length < 2 || lines.length > 4) continue;
        if (!lines.every(l => /^[\\d][\\d.,\\sKkMmNnTt]*$/.test(l))) continue;
        cands.push(lines[0]);
      }
      if (cands.length) likesRaw = cands[cands.length - 1];
    }
    out.push({url, author: m[1].slice(1), text, likes_raw: likesRaw});
  }
  return out;
}"""


def parse_count(s: str) -> int:
    """'1,234' | '10K' | '10.2K' | '10 N' | '10,2 N' | '1,2 Tr' | '1.2M' -> int."""
    if not s:
        return 0
    t = s.strip().replace("\u00a0", " ").replace(" ", "")
    mult = 1
    low = t.lower()
    for suf, m in (("tr", 1_000_000), ("m", 1_000_000), ("k", 1_000), ("n", 1_000)):
        if low.endswith(suf):
            mult = m
            t = t[: -len(suf)]
            break
    if not t:
        return 0
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".")
    elif "," in t:
        # vi-VN: ',' là thập phân ("10,2") hoặc phân cách nghìn ("1,234" kiểu EN)
        parts = t.split(",")
        if len(parts) == 2 and len(parts[1]) == 3 and mult == 1 and "." not in t:
            t = "".join(parts)  # "1,234" -> 1234
        else:
            t = t.replace(",", ".")
    elif "." in t:
        parts = t.split(".")
        if len(parts) == 2 and len(parts[1]) == 3 and mult == 1:
            t = "".join(parts)  # "1.234" vi-VN -> 1234
    try:
        return int(float(t) * mult)
    except ValueError:
        return 0


VI_DIACRITICS = set("àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ")


def is_vietnamese(text: str) -> bool:
    return sum(1 for ch in text.lower() if ch in VI_DIACRITICS) >= 3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cookies", default=COOKIES)
    ap.add_argument("--min-likes", type=int, default=10_000)
    ap.add_argument("--feed-scrolls", type=int, default=8)
    ap.add_argument("--search-scrolls", type=int, default=3)
    ap.add_argument("--topics", nargs="*", default=TOPICS)
    args = ap.parse_args()

    cookies = load_cookies_file(args.cookies)
    print(f"[10k] Đã nạp {len(cookies)} cookie", flush=True)
    ensure_egress_forwarder()

    seen_urls = set()
    if SEEN.exists():
        for e in json.loads(SEEN.read_text(encoding="utf-8")):
            if isinstance(e, dict) and e.get("url"):
                seen_urls.add(e["url"])
    print(f"[10k] seen.json: {len(seen_urls)} bài đã làm", flush=True)

    from playwright.sync_api import sync_playwright

    pool: dict[str, dict] = {}
    pages = [("feed", "https://www.threads.com/")] + [
        (f"search:{t}", f"https://www.threads.com/search?q={t.replace(' ', '%20')}")
        for t in args.topics
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled", "--ignore-certificate-errors"],
            proxy=_playwright_proxy(),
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
        for name, url in pages:
            scrolls = args.feed_scrolls if name == "feed" else args.search_scrolls
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60_000)
                page.wait_for_timeout(4000)
            except Exception as e:
                print(f"[10k] {name}: lỗi tải trang: {e}", flush=True)
                continue
            before = len(pool)
            for _ in range(scrolls):
                try:
                    batch = page.evaluate(EXTRACT_JS)
                except Exception as e:
                    print(f"[10k] {name}: lỗi extract: {e}", flush=True)
                    break
                for it in batch:
                    u = it["url"]
                    if u in pool:
                        if not pool[u].get("likes") and it.get("likes_raw"):
                            pool[u]["likes"] = parse_count(it["likes_raw"])
                        continue
                    pool[u] = {
                        "url": u,
                        "author": it.get("author", ""),
                        "text": it.get("text", ""),
                        "likes": parse_count(it.get("likes_raw", "")),
                        "likes_raw": it.get("likes_raw", ""),
                        "source": name,
                    }
                page.mouse.wheel(0, 2400)
                page.wait_for_timeout(1500)
            print(f"[10k] {name}: +{len(pool) - before} mới (tổng pool {len(pool)})", flush=True)
        ctx.close()

    pool_list = sorted(pool.values(), key=lambda x: x.get("likes", 0), reverse=True)
    POOL_OUT.write_text(json.dumps(pool_list, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[10k] Pool: {len(pool_list)} bài unique, đã ghi {POOL_OUT}", flush=True)
    with_likes = [x for x in pool_list if x.get("likes", 0) > 0]
    print(f"[10k] Trong đó {len(with_likes)} bài đọc được số like; "
          f"max like = {pool_list[0].get('likes', 0) if pool_list else 0}", flush=True)

    # Lọc sơ bộ: like >= 10k, chưa làm, tiếng Việt (theo snippet)
    cands = [
        x for x in pool_list
        if x.get("likes", 0) >= args.min_likes
        and x["url"] not in seen_urls
        and is_vietnamese(x.get("text", ""))
    ]
    print(f"[10k] Ứng viên >= {args.min_likes} like, tiếng Việt, chưa làm: {len(cands)}", flush=True)
    for c in cands:
        print(f"  - {c['likes']:>7} @{c['author']}: {c['text'][:80]}", flush=True)

    # Verify bằng scrape thật: like root + số đoạn dùng được
    results = []
    profile_dir = Path("/tmp/find10k_profile")
    media_dir = Path("/tmp/find10k_media")
    for i, c in enumerate(cands):
        print(f"[10k] Scrape {i+1}/{len(cands)}: {c['url']}", flush=True)
        try:
            slug, segs = scrape_threads_url(
                c["url"],
                profile_dir=profile_dir,
                media_cache_dir=media_dir,
                max_comments=6,
                cookies=cookies,
            )
        except Exception as e:
            print(f"  -> lỗi scrape: {e}", flush=True)
            continue
        if not segs:
            continue
        root = segs[0]
        n_seg = len(segs)
        root_text = (root.raw_text or "").strip()
        print(f"  -> like thật: {root.likes}, replies: {root.replies}, đoạn: {n_seg}", flush=True)
        if root.likes < args.min_likes:
            continue
        if not is_vietnamese(root_text):
            print("  -> loại: root không phải tiếng Việt", flush=True)
            continue
        results.append({
            "url": c["url"],
            "author": root.username,
            "likes": root.likes,
            "replies": root.replies,
            "reposts": root.reposts,
            "segments": n_seg,
            "text": root_text,
            "comment_preview": [s.raw_text[:120] for s in segs[1:4]],
            "source": c.get("source", ""),
        })
    results.sort(key=lambda x: x["likes"], reverse=True)
    FINAL_OUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[10k] KẾT QUẢ: {len(results)} bài đạt >= {args.min_likes} like đã verify, ghi {FINAL_OUT}", flush=True)
    for r in results:
        print(f"  {r['likes']:>7} @{r['author']} ({r['segments']} đoạn): {r['text'][:90]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
