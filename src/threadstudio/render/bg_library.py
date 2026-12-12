"""Thư viện nền video YouTube: chỉ cần bỏ link vào là có đoạn nền mới.

Flow đầy đủ, không làm tay từng bước:
    link YouTube -> lấy video id + thời lượng (yt-dlp)
      -> kiểm tra pool đã có đoạn của video này chưa (dedupe)
      -> tải ĐÚNG đoạn cần bằng ``yt-dlp --download-sections`` (720p,
         tải full file trên VM quá chậm ~45KB/s)
      -> cắt chính xác bằng ffmpeg (libx264, crf 20)
      -> QC (chuyển động / frame đen / decode / thời lượng)
         - QC trượt thì thử timestamp khác, tối đa 3 lần
      -> lưu vào ``assets/yt_bg/yt_<video_id>_<start_giây>.mp4``

Quy tắc chọn đoạn cắt:
  - Có ``--bg-start`` (chỉ định rõ): cắt đúng timestamp đó.
  - Không chỉ định: chọn start NGẪU NHIÊN trong [5, duration - 60 - 5]
    (trừ 5s đầu/cuối cho an toàn), mỗi lần thêm video mới thì đoạn khác
    nhau cho đa dạng. KHÔNG lấy giữa video mặc định.
  - Dedupe: cùng video id + cùng start thì dùng lại; không chỉ định start
    mà pool đã có đoạn nào của video id đó thì dùng lại luôn (không tải lại).
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from .ffmpeg_compositor import probe_duration

ROOT = Path(__file__).resolve().parents[3]  # src/threadstudio/render/ -> repo root
POOL_DIR = ROOT / "assets" / "yt_bg"

# QC: ngưỡng đã hiệu chỉnh theo 2 đoạn đạt lần trước (độ lệch frame 47–104,
# luma 45–162). Ngưỡng đặt thấp hơn nhiều so với đoạn đạt để chỉ loại
# video đơ/đen thật sự, không loại oan cảnh tĩnh nhẹ.
MIN_MEAN_FRAME_DIFF = 15.0
MIN_FRAME_LUMA = 10.0
MAX_DURATION_ERROR = 2.0
QC_TIMES = (0, 15, 30, 45, 59)

LogFn = Callable[[str], None]


def _cert_args() -> list[str]:
    """--no-check-certificate chỉ khi đi qua proxy.

    Một số VM/proxy chặn kiểu MITM thay cert TLS riêng (yt-dlp sẽ lỗi
    verify). Máy thường không có proxy thì không cần cờ này.
    """
    if (os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
            or os.environ.get("http_proxy") or os.environ.get("HTTP_PROXY")):
        return ["--no-check-certificate"]
    return []


def find_ytdlp() -> Path:
    """Tìm binary yt-dlp: PATH trước, rồi một vài vị trí venv quen thuộc.

    Venv threadstudio chưa chắc có yt-dlp nên không import thư viện mà gọi
    binary ngoài. Thiếu cả hai chỗ thì báo lỗi rõ ràng để user biết cài.
    """
    candidates = [
        Path(shutil.which("yt-dlp") or ""),
        Path.home() / ".agent-reach-venv" / "bin" / "yt-dlp",
    ]
    for cand in candidates:
        if cand and cand.exists() and cand.is_file():
            return cand
    raise RuntimeError(
        "Không tìm thấy yt-dlp (đã thử PATH và ~/.agent-reach-venv/bin/yt-dlp). "
        "Cài bằng: pip install yt-dlp"
    )


def parse_youtube_id(url: str) -> str:
    """Lấy video id 11 ký tự từ link YouTube (youtu.be / watch?v= / shorts / embed / live)."""
    m = re.search(r"(?:v=|/shorts/|/embed/|/live/|youtu\.be/)([A-Za-z0-9_-]{11})", url)
    if not m:
        raise ValueError(f"Không nhận ra link video YouTube: {url}")
    return m.group(1)


def parse_start(value: str | float | int) -> float:
    """Parse timestamp start: 'MM:SS', 'HH:MM:SS' hoặc số giây."""
    if isinstance(value, (int, float)):
        return float(value)
    parts = str(value).strip().split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        raise ValueError(f"Timestamp không hợp lệ (dạng MM:SS hoặc số giây): {value}")
    total = 0.0
    for n in nums:
        total = total * 60 + n
    if total < 0:
        raise ValueError(f"Timestamp không hợp lệ: {value}")
    return total


def fmt_mmss(seconds: float) -> str:
    s = int(round(seconds))
    return f"{s // 60}:{s % 60:02d}"


def pick_random_start(video_duration: float, seg_duration: float, rng: random.Random) -> float:
    """Chọn start ngẫu nhiên trong [5, video_duration - seg - 5].

    Trừ 5s đầu/cuối cho an toàn (tránh intro/outro). Video ngắn thì co
    đoạn lại và lấy từ đầu.
    """
    seg = min(seg_duration, max(10.0, video_duration - 10.0))
    lo, hi = 5.0, video_duration - seg - 5.0
    if hi <= lo:
        return max(0.0, video_duration - seg)
    return rng.uniform(lo, hi)


def get_video_info(url: str, ytdlp: Path | None = None) -> dict:
    """Lấy video id + thời lượng + tiêu đề qua yt-dlp --dump-json."""
    ytdlp = ytdlp or find_ytdlp()
    cmd = [
        str(ytdlp), *_cert_args(), "--no-update", "--no-warnings",
        "--no-playlist", "--skip-download", "--dump-json", url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if res.returncode != 0:
        raise RuntimeError(f"yt-dlp không lấy được thông tin video: {res.stderr[-300:]}")
    info = json.loads(res.stdout)
    return {
        "video_id": info["id"],
        "duration": float(info["duration"]),
        "title": info.get("title", ""),
    }


def _run(cmd: list[str], timeout: int, what: str) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if res.returncode != 0:
        raise RuntimeError(f"{what} thất bại: {res.stderr[-300:]}")
    return res


def _download_section(url: str, win_start: int, win_end: int, work: Path,
                      ytdlp: Path | None = None, log: LogFn = print) -> Path:
    """Tải đúng đoạn [win_start, win_end] (giây) bằng yt-dlp, 720p video-only."""
    ytdlp = ytdlp or find_ytdlp()
    out_tpl = str(work / "src.%(ext)s")
    cmd = [
        str(ytdlp), *_cert_args(), "--no-update", "--no-warnings",
        "--no-playlist", "-f", "bv[height<=720]",
        "--download-sections", f"*{win_start}-{win_end}",
        "-o", out_tpl, url,
    ]
    log(f"Tải đoạn {fmt_mmss(win_start)}–{fmt_mmss(win_end)} (yt-dlp --download-sections)...")
    _run(cmd, timeout=600, what="yt-dlp tải đoạn video")
    cands = sorted(work.glob("src.*"))
    if not cands:
        raise RuntimeError("yt-dlp chạy xong nhưng không thấy file đoạn video tải về")
    return cands[0]


def _cut_segment(src: Path, offset: float, duration: float, out: Path) -> Path:
    """Cắt chính xác `duration` giây từ `offset` trong file nguồn (re-encode)."""
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{offset:.2f}", "-i", str(src), "-t", f"{duration:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-an", str(out),
    ]
    _run(cmd, timeout=300, what="ffmpeg cắt đoạn nền")
    if not out.exists() or out.stat().st_size < 10000:
        raise RuntimeError(f"ffmpeg cắt xong nhưng file rỗng/không có: {out}")
    return out


def _frame_gray(path: Path, t: float, work: Path) -> np.ndarray:
    png = work / f"qc_{int(t)}.png"
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.1f}", "-i", str(path),
           "-frames:v", "1", str(png)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0 or not png.exists():
        raise RuntimeError(f"Không trích được frame ở {t}s: {res.stderr[-200:]}")
    return np.asarray(Image.open(png).convert("L"), dtype=np.float32)


def qc_segment(path: Path, expected_duration: float) -> dict:
    """QC đoạn cắt: chuyển động / frame đen / decode / thời lượng.

    Trả về dict {passed, duration, frame_diffs, mean_diff, lumas, reason}.
    Ngưỡng: xem MIN_MEAN_FRAME_DIFF / MIN_FRAME_LUMA ở đầu file.
    """
    dur = probe_duration(path)
    times = [t for t in QC_TIMES if t < max(dur - 0.5, 1)]
    if len(times) < 2:
        times = [0.0, max(dur / 2, 0.5)]
    with tempfile.TemporaryDirectory(prefix="bgqc-") as td:
        work = Path(td)
        frames = [_frame_gray(path, t, work) for t in times]
    diffs = [float(np.abs(frames[i + 1] - frames[i]).mean()) for i in range(len(frames) - 1)]
    lumas = [float(f.mean()) for f in frames]
    mean_diff = float(np.mean(diffs)) if diffs else 0.0
    reasons = []
    if abs(dur - expected_duration) > MAX_DURATION_ERROR:
        reasons.append(f"thời lượng {dur:.1f}s khác {expected_duration:.0f}s yêu cầu")
    if min(lumas) < MIN_FRAME_LUMA:
        reasons.append(f"có frame tối/đen (luma thấp nhất {min(lumas):.1f})")
    if mean_diff < MIN_MEAN_FRAME_DIFF:
        reasons.append(f"video gần như đứng hình (độ lệch frame TB {mean_diff:.1f})")
    return {
        "passed": not reasons,
        "duration": dur,
        "frame_diffs": [round(d, 1) for d in diffs],
        "mean_diff": round(mean_diff, 1),
        "lumas": [round(v, 1) for v in lumas],
        "reason": "; ".join(reasons) if reasons else "đạt",
    }


def _pool_candidates(pool_dir: Path, video_id: str) -> list[Path]:
    return sorted(pool_dir.glob(f"yt_{video_id}_*.mp4"))


def add_youtube_background(url: str, start: float | str | None = None,
                           duration: float = 60.0, pool_dir: Path | None = None,
                           log: LogFn = print) -> dict:
    """Toàn bộ flow: link YouTube -> đoạn nền 60s đã QC trong pool.

    Trả về dict {path, video_id, title, video_duration, start, duration,
    qc, reused, attempts}. `reused=True` nghĩa là dùng lại đoạn đã có,
    không tải/cắt/QC lại.
    """
    pool_dir = Path(pool_dir) if pool_dir else POOL_DIR
    pool_dir.mkdir(parents=True, exist_ok=True)
    ytdlp = find_ytdlp()
    info = get_video_info(url, ytdlp)
    video_id, video_duration, title = info["video_id"], info["duration"], info["title"]
    log(f"Video: {title} ({video_id}, {fmt_mmss(video_duration)})")

    start_s = parse_start(start) if start is not None else None
    if start_s is not None:
        target = pool_dir / f"yt_{video_id}_{int(round(start_s))}.mp4"
        if target.exists():
            log(f"Đã có đoạn này trong pool — dùng lại, không tải lại: {target.name}")
            return {"path": target, "video_id": video_id, "title": title,
                    "video_duration": video_duration, "start": start_s,
                    "duration": duration, "qc": None, "reused": True, "attempts": 0}
    else:
        existing = _pool_candidates(pool_dir, video_id)
        if existing:
            log(f"Đã có đoạn của video này trong pool — dùng lại, không tải lại: {existing[0].name}")
            return {"path": existing[0], "video_id": video_id, "title": title,
                    "video_duration": video_duration, "start": None,
                    "duration": duration, "qc": None, "reused": True, "attempts": 0}

    rng = random.Random()
    attempts: list[dict] = []
    tried: set[int] = set()
    for attempt in range(3):
        if start_s is not None and attempt == 0:
            cand = start_s
        elif start_s is not None:
            # Chỉ định rõ mà QC trượt: thử đoạn ngẫu nhiên khác.
            cand = pick_random_start(video_duration, duration, rng)
        else:
            cand = pick_random_start(video_duration, duration, rng)
        cand_i = int(round(cand))
        if cand_i in tried:
            continue
        tried.add(cand_i)
        seg_dur = min(float(duration), max(10.0, video_duration - 10.0))
        win_start = max(0, cand_i - 10)
        win_end = int(math.ceil(cand_i + seg_dur + 5))
        out = pool_dir / f"yt_{video_id}_{cand_i}.mp4"
        log(f"Lần thử {attempt + 1}: cắt đoạn {fmt_mmss(cand_i)}–{fmt_mmss(cand_i + seg_dur)}")
        try:
            with tempfile.TemporaryDirectory(prefix="bgdl-") as td:
                work = Path(td)
                src = _download_section(url, win_start, win_end, work, ytdlp, log)
                _cut_segment(src, cand_i - win_start, seg_dur, out)
            qc = qc_segment(out, seg_dur)
            log(f"QC: độ lệch frame {qc['frame_diffs']} (TB {qc['mean_diff']}), "
                f"luma {qc['lumas']}, thời lượng {qc['duration']:.1f}s — {qc['reason']}")
            attempts.append({"start": cand_i, "qc": qc})
            if qc["passed"]:
                log(f"Đã thêm nền vào pool: {out}")
                return {"path": out, "video_id": video_id, "title": title,
                        "video_duration": video_duration, "start": float(cand_i),
                        "duration": seg_dur, "qc": qc, "reused": False,
                        "attempts": attempts}
            out.unlink(missing_ok=True)
        except Exception as exc:
            log(f"Lần thử {attempt + 1} lỗi: {exc}")
            attempts.append({"start": cand_i, "qc": None, "error": str(exc)})
            if out.exists():
                out.unlink(missing_ok=True)
    raise RuntimeError(
        f"Không tạo được đoạn nền đạt QC sau 3 lần thử (video {video_id}). "
        f"Các lần thử: {attempts}"
    )


def resolve_bg_youtube(url: str, start: float | str | None = None,
                       duration: float = 60.0, log: LogFn = print) -> Path:
    """Chuẩn bị nền từ link YouTube, trả về đường dẫn file đoạn nền."""
    return Path(add_youtube_background(url, start=start, duration=duration, log=log)["path"])
