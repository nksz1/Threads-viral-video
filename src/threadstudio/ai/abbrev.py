"""Mở rộng chữ viết tắt trước khi đọc: ko → không, ntn → như thế nào, 20k → 20 nghìn, KPI → kây pi ai…

Thứ tự xử lý: (1) số + đơn vị  (2) từ điển viết tắt  (3) đọc từng chữ cái cho từ IN HOA (KPI, CEO).

Port từ tool Threads Video Maker (user share, threads-video-maker/tvm/abbrev.py).
Khác bản gốc: bỏ phần phụ thuộc config file/Qt — luôn dùng mặc định
(DEFAULTS + EXTRA), không đọc/ghi ~/.threads_video_maker/abbrev.json.
Chỉ dùng cho lời đọc TTS (spoken_text); chữ hiển thị trên thẻ giữ nguyên.
"""
from __future__ import annotations

import json
import re

from .abbrev_data import EXTRA, UPPER_OK

# --------------------------------------------------------------- từ điển mặc định (khoá viết thường)
DEFAULTS: dict[str, str] = {
    # phủ định / ngữ khí
    "ko": "không", "k": "không", "kh": "không", "hok": "không", "hông": "không", "khum": "không",
    "đc": "được", "dc": "được", "đuoc": "được", "r": "rồi", "rùi": "rồi", "z": "vậy", "zậy": "vậy",
    "zay": "vậy", "v": "vậy", "j": "gì", "ak": "à", "ah": "à", "nha": "nha", "nhe": "nhé",
    # kết nối
    "vs": "với", "nma": "nhưng mà", "nhg": "nhưng", "cx": "cũng", "cg": "cũng", "cug": "cũng",
    "wa": "quá", "qá": "quá", "ntn": "như thế nào", "bt": "bình thường", "bth": "bình thường",
    "bn": "bao nhiêu", "trc": "trước", "lq": "liên quan", "vd": "ví dụ",
    "hqua": "hôm qua", "hnay": "hôm nay",
    # xưng hô
    "mn": "mọi người", "ae": "anh em", "ng": "người", "ngta": "người ta", "ck": "chồng", "vk": "vợ",
    "ny": "người yêu", "gf": "bạn gái", "bf": "bạn trai", "e": "em", "t": "tôi", "mk": "mình",
    "ctv": "cộng tác viên", "ad": "quản trị viên", "gd": "gia đình", "gđ": "gia đình",
    # mạng xã hội
    "cmt": "bình luận", "cmnt": "bình luận", "ib": "nhắn tin riêng", "inb": "nhắn tin riêng",
    "rep": "trả lời", "tl": "trả lời", "nt": "nhắn tin", "nc": "nói chuyện", "kb": "kết bạn",
    "mxh": "mạng xã hội", "fb": "phây búc", "ig": "in-sta-gram", "insta": "in sta gram", "yt": "du túp",
    "gg": "gu gồ", "dthw": "dễ thương", "dthg": "dễ thương", "đthw": "dễ thương",
    # lịch sự
    "tks": "cảm ơn", "thanks": "cảm ơn", "thank": "cảm ơn", "sr": "xin lỗi", "sorry": "xin lỗi",
    "plz": "làm ơn", "pls": "làm ơn", "ok": "ô kê", "oke": "ô kê", "okie": "ô kê", "okla": "ô kê la",
    "bb": "tạm biệt", "bye": "bai",
    # công việc / xã hội
    "sp": "sản phẩm", "nv": "nhân viên", "cty": "công ty", "tk": "tài khoản", "sdt": "số điện thoại",
    "sđt": "số điện thoại", "đt": "điện thoại", "cskh": "chăm sóc khách hàng", "gv": "giáo viên",
    "hs": "học sinh", "sv": "sinh viên", "bs": "bác sĩ", "bv": "bệnh viện", "hlv": "huấn luyện viên",
    "bđs": "bất động sản", "đh": "đại học", "thcs": "trung học cơ sở", "thpt": "trung học phổ thông",
    "ubnd": "uỷ ban nhân dân", "tv": "ti vi", "vl": "vãi", "vcl": "vãi",
    # địa danh
    "vn": "Việt Nam", "hn": "Hà Nội", "sg": "Sài Gòn", "hcm": "Hồ Chí Minh", "tphcm": "thành phố Hồ Chí Minh",
    "tp": "thành phố", "đn": "Đà Nẵng",
    # thứ trong tuần
    "t2": "thứ hai", "t3": "thứ ba", "t4": "thứ tư", "t5": "thứ năm", "t6": "thứ sáu", "t7": "thứ bảy",
    "cn": "chủ nhật",
    # đơn vị đứng riêng
    "kg": "ki lô gam", "km": "ki lô mét", "cm": "xăng ti mét", "vnđ": "đồng", "vnd": "đồng",
}

DEFAULTS.update({k: v for k, v in EXTRA.items() if k not in {"gđ"}})
DEFAULTS["gđ"] = "gia đình"

# từ IN HOA này đọc như một từ, không đánh vần
SPELL_EXCEPTIONS = {"OK", "COVID", "NASA", "FIFA", "ASEAN", "UNESCO", "IELTS", "TOEIC", "SEA", "LOL", "WIFI",
                    "VINFAST", "TIKTOK", "USB", "SIM"}

# tên chữ cái kiểu đọc tiếng Anh trong lời nói tiếng Việt (CEO → xi i ô, KPI → kây pi ai)
LETTERS = {"A": "ây", "B": "bi", "C": "xi", "D": "đi", "E": "i", "F": "ép", "G": "gi", "H": "ếch", "I": "ai",
           "J": "giây", "K": "kây", "L": "eo", "M": "em", "N": "en", "O": "ô", "P": "pi", "Q": "kiu", "R": "a",
           "S": "ét", "T": "ti", "U": "diu", "V": "vi", "W": "đáp bồ liu", "X": "ếch xì", "Y": "oai", "Z": "di"}

DEFAULT_STATE = {"enabled": True, "units": True, "spell": True, "custom": {}, "disabled": []}
_state: dict = {}
_cache: dict = {}


# --------------------------------------------------------------- cấu hình
# Bản port: cấu hình chỉ nằm trong bộ nhớ, luôn là mặc định — không đọc/ghi file.
def load() -> dict:
    global _state
    _state = json.loads(json.dumps(DEFAULT_STATE))
    _cache.clear()
    return _state


def state() -> dict:
    return _state or load()


def save(st: dict | None = None) -> None:
    """Chỉ cập nhật state trong bộ nhớ (không ghi file như bản gốc)."""
    global _state
    if st is not None:
        _state = st
    _cache.clear()


def effective(st: dict | None = None) -> dict[str, str]:
    """Từ điển đang dùng = mặc định − đã tắt + tuỳ chỉnh của người dùng."""
    st = st or state()
    out = {k: v for k, v in DEFAULTS.items() if k not in set(st.get("disabled", []))}
    out.update({k.lower(): v for k, v in st.get("custom", {}).items() if k.strip()})
    return out


def rows_to_state(rows: dict[str, str], base: dict) -> dict:
    """Từ bảng người dùng sửa → custom (khác mặc định) + disabled (mặc định bị xoá)."""
    rows = {k.strip().lower(): v.strip() for k, v in rows.items() if k.strip() and v.strip()}
    st = dict(base)
    st["custom"] = {k: v for k, v in rows.items() if DEFAULTS.get(k) != v}
    st["disabled"] = [k for k in DEFAULTS if k not in rows]
    return st


# --------------------------------------------------------------- xử lý
_NUM = r"(\d+(?:[.,]\d+)?)"


def _date(m: re.Match) -> str:
    d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
    if (d, mo, y) == (24, 7, None):
        return m.group(0)          # 24/7 = cả ngày cả đêm
    if not (1 <= d <= 31 and 1 <= mo <= 12):
        return m.group(0)
    before = m.string[: m.start()].rstrip().lower()
    has_ngay = before.endswith("ngày") or before.endswith("hôm")
    if y is None and d < 13 and not has_ngay:
        return m.group(0)          # 1/2, 3/4… có thể là phân số: giữ nguyên
    pre = "" if has_ngay else "ngày "
    return f"{pre}{d} tháng {mo}" + (f" năm {y}" if y else "")


def _dotdate(m: re.Match) -> str:
    # Như _date: không thêm "ngày" nữa nếu phía trước đã có "ngày"/"hôm"
    # (bản gốc TVM luôn thêm "ngày" nên "ngày 20.11.2025" thành "ngày ngày...").
    before = m.string[: m.start()].rstrip().lower()
    pre = "" if before.endswith("ngày") or before.endswith("hôm") else "ngày "
    return f"{pre}{m.group(1)} tháng {m.group(2)} năm {m.group(3)}"


def _ampm(m: re.Match) -> str:
    h, mi, ap = int(m.group(1)), m.group(2), m.group(3).lower()
    if h > 12:
        return m.group(0)
    part = ("sáng" if h != 12 else "đêm") if ap == "am" else ("trưa" if h == 12 else "chiều" if h < 6 else "tối")
    return f"{h} giờ" + (f" {int(mi)}" if mi and int(mi) else "") + f" {part}"


def _hm(m: re.Match) -> str:
    h, mi = int(m.group(1)), int(m.group(2))
    if h > 24 or mi > 59:
        return m.group(0)
    if mi == 0:
        return f"{h} giờ"
    return f"{h} giờ {mi} phút" if mi < 10 else f"{h} giờ {mi}"


_UNIT_LIST = (
    ("km/h", "ki lô mét trên giờ"), ("kmh", "ki lô mét trên giờ"), ("kwh", "ki lô oát giờ"), ("kw", "ki lô oát"),
    ("mah", "mi li am pe giờ"), ("ghz", "ghi ga héc"), ("mhz", "mê ga héc"), ("hz", "héc"), ("gb", "ghi ga bai"),
    ("mb", "mê ga bai"), ("tb", "tê ra bai"), ("kb", "ki lô bai"), ("fps", "ép pi ét"), ("cc", "xê xê"),
    ("kg", "ki lô gam"), ("km", "ki lô mét"), ("cm", "xăng ti mét"), ("mm", "mi li mét"), ("ml", "mi li lít"),
    ("m2", "mét vuông"), ("m²", "mét vuông"), ("w", "oát"),
)


def _units(t: str) -> str:
    days = {"2": "hai", "3": "ba", "4": "tư", "5": "năm", "6": "sáu", "7": "bảy"}
    t = re.sub(r"(?i)(?<![\w])(thứ\s+)t?([2-7])(?![\w])", lambda m: m.group(1) + days[m.group(2)], t)  # thứ t7
    t = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", t)                       # 1.500.000 → 1500000
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", t)                         # 1,000 → 1000
    t = re.sub(r"(?<!\d)(\d{1,2})\.(\d{1,2})\.(\d{4})(?!\d)", _dotdate, t)   # 20.11.2025
    t = re.sub(r"(?<![\d:])(\d{1,2})(?::(\d{2}))?\s?(am|pm|AM|PM)(?![\w])", _ampm, t)            # 5pm, 5:30pm
    t = re.sub(r"(?<![\d:])(\d{1,2}):(\d{2})(?![\d:])", _hm, t)                                    # 9:30
    t = re.sub(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?(?![\d/])", _date, t)               # 20/10, 20/11/2025
    t = re.sub(r"(\d+)\.(\d{1,2})(?=\s?(?:°|k|tr|tỷ|tỉ|%|triệu|nghìn|ngàn|kg|km|cm|m|l|đ)(?![\w]))", r"\1,\2", t,
               flags=re.I)                                                           # 2.5tr → 2,5tr
    t = re.sub(r"(?<![\w])(\d+)\s?tr([1-9])(?!\d)",
               lambda m: f"{m.group(1)} triệu " + ("rưỡi" if m.group(2) == "5" else f"{m.group(2)} trăm nghìn"), t)
    t = re.sub(_NUM + r"\s?(?:k|K)(?![\w])", r"\1 nghìn", t)              # 20k, 20,8K
    t = re.sub(_NUM + r"\s?(?:tr|Tr|TR)(?![\w])", r"\1 triệu", t)         # 5tr
    t = re.sub(_NUM + r"\s?(?:tỷ|tỉ)(?![\w])", r"\1 tỷ", t)
    t = re.sub(_NUM + r"\s?%", r"\1 phần trăm", t)
    t = re.sub(_NUM + r"\s?(?:vnđ|VNĐ|vnd|VND|đ)(?![\w])", r"\1 đồng", t)
    t = re.sub(r"\$\s?" + _NUM, r"\1 đô la", t)
    t = re.sub(r"(\d)\.(\d)(?=\s?°)", r"\1,\2", t)
    t = re.sub(r"(\d)\s?°\s?[cC](?![\w])", r"\1 độ xê", t)
    t = re.sub(r"(\d)\s?°\s?[fF](?![\w])", r"\1 độ ép", t)
    t = re.sub(r"(\d)\s?°(?![\w])", r"\1 độ", t)
    for unit, name in _UNIT_LIST:
        t = re.sub(_NUM + r"\s?" + re.escape(unit) + r"(?![\w/])", r"\1 " + name, t, flags=re.I)
    t = re.sub(r"(?<!\d)(\d{1,2})h(\d{2})(?!\d)", r"\1 giờ \2", t)        # 9h30
    t = re.sub(r"(?<!\d)(\d{1,2})\s?h(?![\w])", r"\1 giờ", t)             # 9h
    t = re.sub(r"(?<![\w])(\d{1,3})\s?(?:p|ph)(?![\w])", r"\1 phút", t)   # 30p
    t = re.sub(r"(?<![\w])(\d+)x(?![\w])", r"\1 lần", t)                    # 2x
    t = re.sub(r"\s&\s", " và ", t)
    t = re.sub(r"(\d),(\d{1,2})(?!\d)", r"\1 phẩy \2", t)                 # 20,8 → 20 phẩy 8
    return t


def _compile(mapping: dict[str, str]):
    keys = sorted(mapping, key=len, reverse=True)
    if not keys:
        return None
    return re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, keys)) + r")(?![\w-])", re.I)


def _shouting(t: str) -> bool:
    letters = [c for c in t if c.isalpha()]
    return len(letters) >= 8 and sum(c.isupper() for c in letters) / len(letters) > 0.6


def _spell(t: str) -> str:
    if _shouting(t):
        return t  # cả câu đang VIẾT HOA (hét to) → không đánh vần từng từ

    def repl(m: re.Match) -> str:
        w = m.group(1)
        if w in SPELL_EXCEPTIONS:
            return w
        return " ".join(LETTERS[c] for c in w)

    return re.sub(r"(?<![\w])([A-Z]{2,5})(?![\w])", repl, t)


def expand(text: str, *, st: dict | None = None) -> str:
    """Áp dụng toàn bộ quy tắc. `st` (tuỳ chọn) dùng để xem thử cấu hình chưa lưu."""
    cfg = st or state()
    if not cfg.get("enabled", True) or not text:
        return text
    t = text
    if cfg.get("units", True):
        t = _units(t)
    mapping = effective(cfg)
    if st is None:
        if "re" not in _cache:
            _cache["re"] = _compile(mapping)
        rx = _cache["re"]
    else:
        rx = _compile(mapping)
    if rx:
        shout = _shouting(t)

        def repl(m: re.Match) -> str:
            tok = m.group(1)
            key = tok.lower()
            if not shout and tok.isupper() and (len(tok) == 1 or key not in UPPER_OK):
                return tok  # KPI, UK, HR… viết hoa: để bước đánh vần xử lý, không lấy nghĩa tiếng lóng
            return mapping[key]

        t = rx.sub(repl, t)
    if cfg.get("spell", True):
        t = _spell(t)
    return t


load()
