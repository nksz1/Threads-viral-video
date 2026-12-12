"""Unit test cho render/bg_library.py (thư viện nền YouTube).

Chạy: ./venv/bin/python tests/test_bg_library.py
Kiểm tra: parse timestamp / video id, chọn start ngẫu nhiên trong khoảng
an toàn, QC đạt trên 2 đoạn đã cắt trước đó (mc_parkour_1/2), QC trượt
trên video tĩnh, dedupe theo video id (không cần mạng).
"""
from __future__ import annotations

import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from threadstudio.render.bg_library import (  # noqa: E402
    parse_start,
    parse_youtube_id,
    pick_random_start,
    qc_segment,
)

failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"[{'OK  ' if ok else 'FAIL'}] {label} {detail}")
    if not ok:
        failures.append(label)


# --- parse timestamp -------------------------------------------------------
check("parse 20:00 = 1200", parse_start("20:00") == 1200.0)
check("parse 4:47 = 287", parse_start("4:47") == 287.0)
check("parse 1:02:03 = 3723", parse_start("1:02:03") == 3723.0)
check("parse 287 = 287", parse_start("287") == 287.0)
check("parse 0:30 = 30", parse_start("0:30") == 30.0)
try:
    parse_start("xx:yy")
    check("parse xx:yy báo lỗi", False)
except ValueError:
    check("parse xx:yy báo lỗi", True)

# --- parse video id ---------------------------------------------------------
check("id watch?v=", parse_youtube_id("https://www.youtube.com/watch?v=u7kdVe8q5zs&si=x") == "u7kdVe8q5zs")
check("id youtu.be", parse_youtube_id("https://youtu.be/XBIaqOm0RKQ?si=abc") == "XBIaqOm0RKQ")
check("id shorts", parse_youtube_id("https://www.youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ")
try:
    parse_youtube_id("https://example.com/not-youtube")
    check("id link lạ báo lỗi", False)
except ValueError:
    check("id link lạ báo lỗi", True)

# --- random start: trong [5, duration - 60 - 5], khác nhau mỗi lần ----------
rng = random.Random(42)
starts = [pick_random_start(1852, 60, rng) for _ in range(20)]
check("random start trong [5, 1787]", all(5 <= s <= 1787 for s in starts),
      f"min={min(starts):.0f} max={max(starts):.0f}")
check("random start đa dạng", len({round(s) for s in starts}) >= 10,
      f"{len({round(s) for s in starts})} giá trị khác nhau/20 lần")
rng2 = random.Random(7)
short = [pick_random_start(75, 60, rng2) for _ in range(3)]
check("video ngắn 75s vẫn có start hợp lệ", all(0 <= s <= 15 for s in short),
      f"{[round(s, 1) for s in short]}")

# --- QC: đạt trên 2 đoạn parkour đã cắt trước đó ----------------------------
pool = ROOT / "assets" / "yt_bg"
for name in ("mc_parkour_1.mp4", "mc_parkour_2.mp4"):
    p = pool / name
    if not p.exists():
        print(f"[SKIP] QC {name}: file không có")
        continue
    qc = qc_segment(p, 60.0)
    check(f"QC {name} đạt", qc["passed"],
          f"lệch {qc['frame_diffs']} TB {qc['mean_diff']}, luma {qc['lumas']}, {qc['duration']:.1f}s")

# --- QC: trượt trên video tĩnh (màu đặc, không chuyển động) ------------------
with tempfile.TemporaryDirectory(prefix="bgtest-") as td:
    still = Path(td) / "still.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=0x0b0b10:s=1280x720:r=30:d=60",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(still)],
                   check=True, timeout=120)
    qc = qc_segment(still, 60.0)
    check("QC video tĩnh trượt (đứng hình)", not qc["passed"] and qc["mean_diff"] < 15,
          f"TB {qc['mean_diff']}, lý do: {qc['reason']}")

# --- dedupe: file yt_<id>_<start>.mp4 đã có thì _pool_candidates thấy --------
from threadstudio.render.bg_library import _pool_candidates  # noqa: E402

found = _pool_candidates(pool, "u7kdVe8q5zs")
check("dedupe thấy đoạn video 2 trong pool", any("yt_u7kdVe8q5zs_1200" in f.name for f in found),
      f"{[f.name for f in found]}")
check("dedupe không nhầm video khác", not _pool_candidates(pool, "XBIaqOm0RKQ") or
      all("XBIaqOm0RKQ" in f.name for f in _pool_candidates(pool, "XBIaqOm0RKQ")))

print()
if failures:
    print(f"FAIL: {len(failures)} ca trượt: {failures}")
    raise SystemExit(1)
print("PASS: tất cả các ca test bg_library đạt")
