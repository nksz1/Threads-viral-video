"""Unit test cho ai/abbrev.py (port từ Threads Video Maker).

Chạy: ./venv/bin/python tests/test_abbrev.py
Kiểm tra chuỗi thật trong pipeline: raw_text -> normalize_teencode_offline
-> expand; so sánh lời đọc TRƯỚC (không abbrev) và SAU (có abbrev).
Thẻ hiển thị dùng raw_text nên không nằm trong phạm vi test này.
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from threadstudio.ai.abbrev import expand  # noqa: E402
from threadstudio.ai.text_normalizer import normalize_teencode_offline  # noqa: E402

failures: list[str] = []


def check(label: str, text: str, expected: str | None = None) -> None:
    got = expand(text)
    status = "OK  " if expected is None or got == expected else "FAIL"
    print(f"[{status}] {label}\n      IN : {text!r}\n      OUT: {got!r}")
    if expected is not None and got != expected:
        failures.append(f"{label}: expected {expected!r}, got {got!r}")


def check_chain(label: str, raw: str) -> None:
    """Chuỗi pipeline thật: normalizer rồi abbrev."""
    base = normalize_teencode_offline(raw)
    after = expand(base)
    changed = "ĐỔI" if after != base else "giữ "
    print(f"[{changed}] {label}\n      RAW : {raw[:120]!r}\n      BASE: {base[:120]!r}\n      ABBR: {after[:120]!r}")


# --- 1. Ca tổng hợp: số tiền / giờ / ngày / IN HOA / teencode -------------
print("== ca tổng hợp ==")
check("20k", "lương 20k một tháng", "lương 20 nghìn một tháng")
check("5tr", "cái này 5tr lận", "cái này 5 triệu lận")
check("2tr5", "giá 2tr5 nhé", "giá 2 triệu rưỡi nhé")
check("1.500.000đ", "tổng 1.500.000đ", "tổng 1500000 đồng")
check("9h30", "hẹn 9h30 nhé", "hẹn 9 giờ 30 nhé")
check("9:30", "hẹn 9:30 nhé", "hẹn 9 giờ 30 nhé")
check("20/11/2025", "ngày 20/11/2025", "ngày 20 tháng 11 năm 2025")
check("KPI", "KPI tháng này cao quá", "kây pi ai tháng này cao quá")
check("CEO", "CEO công ty nói vậy", "xi i ô công ty nói vậy")
check("COVID exception", "hồi COVID ai cũng ở nhà", "hồi COVID ai cũng ở nhà")
check("teencode", "ko biết ntn nữa mn ơi", "không biết như thế nào nữa mọi người ơi")
check("shopee", "mua trên shopee rẻ lắm", "mua trên sốp pi rẻ lắm")
check("100%", "đúng 100% luôn", "đúng 100 phần trăm luôn")
check("24/7", "mở cửa 24/7", "mở cửa hai mươi tư trên bảy")  # TVM cố ý: EXTRA có 24/7=hai mươi tư trên bảy
check("1/2 phân số", "lấy 1/2 cái bánh", "lấy 1/2 cái bánh")
check("ngày chấm", "ngày 20.11.2025", "ngày 20 tháng 11 năm 2025")

# --- 2. Ca biên: không crash, không làm hỏng text -------------------------
print("\n== ca biên ==")
check("rỗng", "", "")
check("chỉ emoji", "😂😂😂", "😂😂😂")
# LƯU Ý: expand() gọi trực tiếp trên text thô chứa URL sẽ làm hỏng URL
# (từ điển có threads→thờ rét, facebook→phây búc...). Trong pipeline thật
# normalizer đã strip URL TRƯỚC khi expand chạy nên an toàn — test qua chuỗi:
check_chain("URL qua chuỗi thật", "xem link https://www.threads.com/@x/post/abc nhé mn")
check("số trơ", "12345", "12345")
check("hét to", "TÔI KHÔNG MUỐN ĐI LÀM NỮA ĐÂU", "TÔI KHÔNG MUỐN ĐI LÀM NỮA ĐÂU")
check("khoảng trắng", "   ", "   ")

# --- 3. Text thật từ các job vòng lặp đã chạy ------------------------------
print("\n== text thật từ output/*/content.json ==")
texts: list[str] = []
for f in sorted(glob.glob(str(ROOT / "output" / "threads-*" / "content.json"))):
    try:
        for s in json.load(open(f, encoding="utf-8")):
            t = (s.get("raw_text") or "").strip()
            if t:
                texts.append(t)
    except Exception:
        pass
print(f"(tổng {len(texts)} đoạn)")

patterns = {
    "tiền k/tr/đ": re.compile(r"\d+\s*(k|tr|tỷ|triệu|đ|vnđ|vnd)\b"),
    "giờ h/:": re.compile(r"\d{1,2}h\d{2}|\d{1,2}:\d{2}|\d{1,2}h\b"),
    "ngày /": re.compile(r"\d{1,2}/\d{1,2}"),
    "phần trăm": re.compile(r"\d+%"),
    "từ IN HOA": re.compile(r"\b[A-Z]{2,5}\b"),
    "teencode": re.compile(r"\b(ko|ntn|mn|hk|hok|zậy|thik|bik|lm|ns|nch|dc|hok)\b"),
}
shown = 0
for label, rx in patterns.items():
    hits = [t for t in texts if rx.search(t)][:3]
    for t in hits:
        check_chain(label, t)
        shown += 1
print(f"(đã chiếu {shown} đoạn thật)")

print()
if failures:
    print(f"FAIL: {len(failures)} ca sai:")
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("PASS: mọi ca kỳ vọng đều đúng, không crash ở ca biên.")
