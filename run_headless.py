"""Headless runner for Threads Studio Pro — no PyQt6 GUI, no Qt event loop.

Runs the same core stages as the desktop app, driven from the CLI:

    ingest (Threads URL scrape / manual script / built-in sample)
      -> normalize teencode (offline, no Gemini key needed)
      -> multi-voice TTS (Edge TTS by default)
      -> card render (Qt offscreen QImage, same renderer as the GUI)
      -> FFmpeg 1080x1920 compositor

Usage:
    ./venv/bin/python run_headless.py --sample
    ./venv/bin/python run_headless.py --script my_script.txt
    ./venv/bin/python run_headless.py --url "https://www.threads.com/@user/post/..." \
        --cookies cookies-threads.json --output out/my-video.mp4

VM notes (see HEADLESS.md):
  - Run with trimmed NO_PROXY (this script also forces it before importing
    network libraries): NO_PROXY="localhost,127.0.0.1"
  - Edge TTS goes through the egress proxy; the venv's certifi bundle must
    contain the hatch egress CA (see HEADLESS.md).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import time

# --- Environment hardening, BEFORE any network/Qt import -------------------
# httpx inside some deps breaks parsing the default NO_PROXY (contains ::1).
os.environ["NO_PROXY"] = "localhost,127.0.0.1"
os.environ["no_proxy"] = "localhost,127.0.0.1"
# Qt offscreen platform: QImage/QPainter/QTextDocument without a display.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _patch_edge_tts_proxy() -> None:
    """Make edge-tts honour the egress proxy.

    aiohttp's ws_connect(proxy=None) does NOT fall back to env proxies, so a
    bare edge-tts call fails behind the VM egress proxy (WRONG_VERSION_NUMBER).
    Inject the proxy explicitly when edge-tts supports the `proxy` kwarg.
    """
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or ""
    if not proxy:
        return
    try:
        import inspect

        import edge_tts

        if "proxy" not in inspect.signature(edge_tts.Communicate.__init__).parameters:
            return
        orig_init = edge_tts.Communicate.__init__

        def _patched_init(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            kwargs.setdefault("proxy", proxy)
            return orig_init(self, *args, **kwargs)

        edge_tts.Communicate.__init__ = _patched_init  # type: ignore[method-assign]
    except Exception as exc:  # pragma: no cover - best effort
        print(f"[headless] Không patch được edge-tts proxy: {exc}", file=sys.stderr)


def _ensure_qt_app():  # type: ignore[no-untyped-def]
    """Create a QGuiApplication (offscreen) so QFont/QTextDocument work.

    Returns the app instance, or None if Qt is unavailable (caller then uses
    the PIL fallback card renderer).
    """
    try:
        from PyQt6.QtGui import QGuiApplication

        app = QGuiApplication.instance() or QGuiApplication(sys.argv)
        return app
    except Exception as exc:
        print(f"[headless] Qt offscreen không khởi động được: {exc}", file=sys.stderr)
        return None


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Threads Studio Pro — headless runner (no GUI)")
    src = p.add_mutually_exclusive_group(required=False)
    src.add_argument("--url", help="Link bài viết Threads cần cào")
    src.add_argument("--script", help="File kịch bản nhập tay (các đoạn cách nhau bằng dòng trống hoặc ---)")
    src.add_argument("--sample", action="store_true", help="Dùng kịch bản mẫu trong sample_video1_script()")
    p.add_argument("--cookies", help="File JSON cookies (Cookie-Editor export) cho threads.com")
    p.add_argument("--output", help="Thư mục chứa job, hoặc đường dẫn file .mp4 đích")
    p.add_argument("--voices", default="edge:vi-VN-HoaiMyNeural,edge:vi-VN-NamMinhNeural",
                   help="Danh sách giọng, cách nhau bằng dấu phẩy (vd edge:vi-VN-HoaiMyNeural)")
    p.add_argument("--voice-mode", default="round_robin",
                   choices=["random", "round_robin", "single", "owner"],
                   help="Cách gán giọng cho từng đoạn (owner: chủ thớt cố định giọng đầu, "
                        "bình luận xoay vòng các giọng còn lại)")
    p.add_argument("--voice-speed", type=float, default=1.20, help="Tốc độ đọc (mặc định 1.20)")
    p.add_argument("--max-comments", type=int, default=6, help="Số bình luận tối đa")
    p.add_argument("--comment-mode", default="top_likes_with_author",
                   choices=["top_likes_with_author", "top_likes_no_author", "author_only"])
    p.add_argument("--theme", default="light", choices=["light", "dark"], help="Theme thẻ bình luận")
    p.add_argument("--no-bgm", action="store_true", help="Tắt nhạc nền (bí danh của --music off)")
    p.add_argument("--bgm-volume", type=int, default=20, help="Âm lượng nhạc nền, phần trăm")
    p.add_argument("--music", default="auto",
                   choices=["auto", "off", "chill", "happy", "sad", "tense", "dreamy", "file", "folder"],
                   help="Nhạc nền synth theo mood (mặc định auto: tự detect mood từ nội dung; "
                        "tên mood = ép mood; file/folder = nhạc của bạn)")
    p.add_argument("--no-music", action="store_true", help="Tắt nhạc nền (bí danh của --music off)")
    p.add_argument("--music-file", default="", help="File nhạc cho --music file")
    p.add_argument("--music-dir", default="", help="Thư mục nhạc cho --music folder")
    p.add_argument("--bg", default="minimal",
                   choices=["minimal", "neon", "night", "sunset", "mint", "bokeh", "grid", "video"],
                   help="Nền tĩnh preset PIL (mặc định minimal); video = video nền ngẫu nhiên kiểu cũ")
    p.add_argument("--bg-dir", default="",
                   help="Thư mục chứa video nền (.mp4): compositor bốc ngẫu nhiên 1 file mỗi "
                        "video; thắng cả --bg và nền màu đặc của --clean. "
                        "Vd: --bg-dir assets/yt_bg (nền Minecraft parkour cắt từ YouTube)")
    p.add_argument("--add-bg", default="",
                   help="Chỉ thêm nền vào pool rồi thoát (không render): tải đoạn từ link "
                        "video YouTube, cắt, QC rồi lưu vào assets/yt_bg/. "
                        "Dùng kèm --bg-start/--bg-duration nếu muốn chỉ định đoạn cắt")
    p.add_argument("--bg-youtube", default="",
                   help="Link video YouTube làm nền cho video này: tự tải/cắt/QC (hoặc "
                        "dùng lại đoạn đã có trong pool) rồi dùng ĐÚNG đoạn đó làm nền, "
                        "không bốc ngẫu nhiên trong pool")
    p.add_argument("--bg-start", default="",
                   help="Timestamp bắt đầu đoạn nền cắt từ YouTube (dạng MM:SS hoặc số giây, "
                        "vd 20:00). Không chỉ định thì lấy NGẪU NHIÊN trong video")
    p.add_argument("--bg-duration", type=int, default=60,
                   help="Độ dài đoạn nền cắt từ YouTube, giây (mặc định 60)")
    p.add_argument("--no-sub", action="store_true", help="Tắt video phụ (meme/gameplay)")
    p.add_argument("--clean", action="store_true",
                   help="Bản sạch: nền trơn tối tĩnh, không video phụ/meme, không SFX, không BGM")
    p.add_argument("--no-abbrev", action="store_true",
                   help="Tắt mở rộng viết tắt/số/giờ/từ IN HOA cho lời đọc (mặc định BẬT)")
    p.add_argument("--tts-workers", type=int, default=1, help="Số luồng TTS song song (VM ít RAM: để 1)")
    p.add_argument("--title", help="Slug tên file mp4 (mặc định lấy từ nội dung bài)")
    p.add_argument("--vietnamese-only", action="store_true",
                   help="Chỉ giữ đoạn tiếng Việt (bỏ bình luận tiếng Anh); cần ít nhất 3 đoạn còn lại")
    return p


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


_VI_MARKERS = set("àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ")
_EN_COMMON = {
    # 100 từ tiếng Anh thông dụng nhất (function words + động từ/tính từ phổ biến).
    # Phải gồm cả "to/on/in/of/is/it/a" — bản cũ thiếu đúng các từ này nên một
    # bình luận tiếng Anh dài đã lọt qua (tỉ lệ từ khớp chỉ 0.12).
    "the", "be", "to", "of", "and", "a", "in", "that", "it", "was", "for",
    "on", "are", "as", "with", "his", "they", "i", "at", "this", "have",
    "from", "or", "one", "had", "by", "but", "not", "what", "all", "were",
    "we", "when", "your", "can", "said", "there", "use", "an", "each",
    "which", "she", "do", "how", "their", "if", "will", "up", "other",
    "about", "out", "many", "then", "them", "these", "so", "some", "her",
    "would", "make", "like", "him", "into", "time", "has", "look", "two",
    "more", "write", "go", "see", "no", "way", "could", "people", "my",
    "than", "first", "been", "call", "who", "its", "now", "find", "long",
    "down", "day", "did", "get", "come", "made", "may", "part", "over",
    "new", "sound", "take", "only", "little", "work", "know", "place",
    "year", "live", "me", "back", "give", "most", "very", "after", "thing",
    "our", "just", "name", "good", "say", "great", "where", "help",
    "through", "much", "before", "right", "too", "mean", "old", "any",
    "same", "tell", "want", "show", "also", "around", "form", "three",
    "small", "set", "put", "end", "does", "another", "well", "large",
    "must", "big", "even", "such", "because", "turn", "here", "why", "ask",
    "went", "read", "need", "different", "home", "us", "move", "try",
    "kind", "hand", "again", "change", "off", "play", "air", "away",
    "house", "point", "page", "letter", "mother", "answer", "found",
    "study", "still", "learn", "should", "world", "high", "every", "near",
    "add", "food", "between", "own", "below", "country", "plant", "last",
    "school", "father", "keep", "tree", "never", "start", "city", "earth",
    "eye", "light", "thought", "head", "under", "story", "saw", "left",
    "few", "while", "along", "might", "close", "next", "hard", "open",
    "example", "begin", "life", "always", "those", "both", "paper",
    "together", "got", "group", "often", "run", "is", "am", "he", "isn",
    "aren", "don", "really", "actually", "literally", "trump", "president",
}


def _is_english_text(text: str) -> bool:
    """Heuristic: True khi đoạn văn có vẻ là tiếng Anh.

    Đoạn có >= 2 ký tự dấu tiếng Việt thì chắc chắn không phải tiếng Anh.
    Còn lại, đếm từ tiếng Anh thông dụng trong các từ a-z.
    """
    import re

    low = text.lower()
    if sum(1 for ch in low if ch in _VI_MARKERS) >= 2:
        return False
    words = re.findall(r"[a-z]+", low)
    if len(words) < 3:
        return False
    en = sum(1 for w in words if w in _EN_COMMON)
    return en >= 3 and en / len(words) >= 0.10


def _filter_vietnamese(segments: list) -> list:
    """Giữ bài gốc + các bình luận tiếng Việt, bỏ bình luận tiếng Anh."""
    kept = [segments[0]] if segments else []
    dropped = 0
    for seg in segments[1:]:
        if _is_english_text(seg.raw_text or ""):
            dropped += 1
            continue
        kept.append(seg)
    if dropped:
        log(f"Lọc tiếng Việt: bỏ {dropped} bình luận tiếng Anh, còn {len(kept)} đoạn")
    return kept


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    _patch_edge_tts_proxy()

    # --add-bg: chế độ độc lập — chỉ thêm nền YouTube vào pool rồi thoát,
    # không cần --url/--script/--sample, không render video.
    if args.add_bg:
        from threadstudio.render.bg_library import add_youtube_background, fmt_mmss

        try:
            res = add_youtube_background(
                args.add_bg,
                start=args.bg_start or None,
                duration=max(10, args.bg_duration),
                log=log,
            )
        except Exception as exc:
            print(f"[headless] Thêm nền thất bại: {exc}", file=sys.stderr)
            return 1
        if res["reused"]:
            print(f"[headless] Đã có trong pool (dùng lại): {res['path']}")
        else:
            qc = res["qc"] or {}
            print(f"[headless] Đã thêm nền: {res['path']}")
            print(f"[headless] Đoạn {fmt_mmss(res['start'] or 0)}–"
                  f"{fmt_mmss((res['start'] or 0) + res['duration'])} "
                  f"(QC: lệch frame {qc.get('frame_diffs')}, luma {qc.get('lumas')})")
        return 0

    if not (args.url or args.script or args.sample):
        print("[headless] Cần 1 trong --url / --script / --sample (hoặc --add-bg để chỉ thêm nền)",
              file=sys.stderr)
        return 2

    from threadstudio.ai.text_normalizer import normalize_segments_batch
    from threadstudio.core.config import AppSettings
    from threadstudio.core.models import VideoJob
    from threadstudio.render.ffmpeg_compositor import compose_final_video
    from threadstudio.scrapers.threads_scraper import (
        load_cookies_file,
        parse_manual_script,
        sample_video1_script,
        scrape_threads_url,
    )
    from threadstudio.tts.router import TTSRouter

    settings = AppSettings.load()
    settings.max_tts_workers = max(1, args.tts_workers)
    settings.prefer_nvenc = False  # VM không có GPU NVIDIA

    job = VideoJob(
        source_url=args.url or "",
        manual_script="",
        require_review=False,
        comment_mode=args.comment_mode,
        max_comments=args.max_comments,
        voice_speed=args.voice_speed,
        voice_assign_mode=args.voice_mode,
        selected_voices=[v.strip() for v in args.voices.split(",") if v.strip()],
        layout=settings.layout,
        media=settings.media,
    )
    job.layout.card_theme = args.theme
    job.layout.sub_enabled = not args.no_sub
    job.media.bgm_enabled = not args.no_bgm
    job.media.bgm_volume_pct = args.bgm_volume
    if args.clean:
        # Bản sạch thắng mọi cờ khác: nền preset tĩnh, không meme/SFX.
        # Nhạc KHÔNG bị tắt ở đây nữa: nhạc synth theo mood (--music, mặc định
        # auto) là chủ ý, không phải nhạc ngẫu nhiên; chỉ --music off /
        # --no-music / --no-bgm mới tắt nhạc.
        job.media.sfx_enabled = False
        job.layout.sub_enabled = False
        log("Chế độ sạch (--clean): nền preset tĩnh, không video phụ/meme, không SFX, "
            "không nhạc ngẫu nhiên (nhạc mood theo --music)")
    if args.title:
        job.title_slug = args.title

    out_root = settings.resolved_output_root()
    out_dir = job.ensure_output_dir(out_root)
    log(f"Job {job.job_id} -> {out_dir}")

    cookies = None
    if args.cookies:
        cookies = load_cookies_file(args.cookies)
        log(f"Đã nạp {len(cookies)} cookie từ {args.cookies}")

    # ---- Stage 1: ingest -------------------------------------------------
    if args.url:
        log(f"Cào Threads: {args.url}")
        slug, segments = scrape_threads_url(
            args.url,
            profile_dir=settings.user_data_dir() / "headless_profile",
            media_cache_dir=out_dir / "media-cache",
            comment_mode=job.comment_mode,
            max_comments=job.max_comments,
            cookies=cookies,
        )
    elif args.script:
        raw = Path(args.script).read_text(encoding="utf-8")
        job.manual_script = raw
        slug, segments = parse_manual_script(raw)
    else:
        job.manual_script = sample_video1_script()
        slug, segments = parse_manual_script(job.manual_script)
    job.title_slug = args.title or slug
    job.segments = segments
    if args.vietnamese_only and args.url:
        job.segments = _filter_vietnamese(segments)
        if len(job.segments) < 3:
            log(f"CHỈ CÒN {len(job.segments)} ĐOẠN TIẾNG VIỆT — BỎ BÀI NÀY")
            return 2
        segments = job.segments
    log(f"Thu thập xong {len(segments)} đoạn (slug: {job.title_slug})")
    (out_dir / "content.json").write_text(
        json.dumps([s.to_dict() for s in segments], ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # ---- Stage 2: normalize (offline teencode, no Gemini) -----------------
    log("Chuẩn hóa teencode (offline)...")
    normalize_segments_batch(segments, gemini_api_key="")
    if not args.no_abbrev:
        # Mở rộng viết tắt/số/giờ/từ IN HOA cho LỜI ĐỌC (port từ TVM, ai/abbrev.py).
        # Chỉ đổi spoken_text; thẻ hiển thị dùng raw_text nên không đổi.
        from threadstudio.ai.abbrev import expand

        for seg in segments:
            if seg.spoken_text and seg.spoken_text.strip():
                seg.spoken_text = expand(seg.spoken_text)
        log("Đã mở rộng viết tắt/số/giờ/từ IN HOA cho lời đọc (abbrev, --no-abbrev để tắt)")
    (out_dir / "translation.json").write_text(
        json.dumps({s.seg_id: s.spoken_text for s in segments}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # ---- Stage 3: TTS + card render ---------------------------------------
    router = TTSRouter()
    router.assign_voices(segments, job.selected_voices, job.voice_assign_mode)

    # Cards: prefer the original Qt renderer (exact look, color emoji);
    # fall back to the PIL renderer when Qt can't start (e.g. this VM loses
    # the apt-installed Qt system libs on restart).
    try:
        from threadstudio.render.card_renderer import render_cards_for_job

        qt_app = _ensure_qt_app()
        if qt_app is None:
            raise RuntimeError("QGuiApplication không khởi động được")
        log("Render thẻ bằng Qt offscreen...")
        render_cards_for_job(segments, job.layout, out_dir / "styled-cards")
    except Exception as exc:
        log(f"Qt card render không dùng được ({exc}) — dùng PIL fallback...")
        from threadstudio.render.card_renderer_pil import render_cards_for_job_pil

        render_cards_for_job_pil(segments, job.layout, out_dir / "styled-cards")

    log(f"Tạo giọng đọc ({len(job.selected_voices)} giọng, {args.tts_workers} luồng)...")
    total_dur = router.synthesize_segments_parallel(
        segments,
        out_dir / "audio",
        speed=job.voice_speed,
        max_workers=max(1, args.tts_workers),
    )
    log(f"TTS xong, tổng {total_dur:.1f}s")

    # ---- Stage 3.5: nhạc nền synth theo mood --------------------------------
    music_file = music_mood = music_label = None
    music_off = args.no_music or args.no_bgm or args.music == "off"
    if not music_off:
        from threadstudio.ai.music import resolve_music

        texts = [s.spoken_text or s.raw_text for s in segments]
        # Mood lấy theo BÀI GỐC (segments[0]): bình luận nhắc nhiều từ khác
        # (học/thời gian/gia đình...) có thể lấn át mood của chủ đề, vd bài
        # tâm sự bị tính thành chill. Seed biến thể nhạc cũng theo bài gốc.
        mood_texts = texts[:1] if texts else []
        resolved = resolve_music(mode=args.music, texts=mood_texts,
                                 music_file=args.music_file, music_dir=args.music_dir)
        if resolved:
            music_file, music_label, music_mood, _hits = resolved
            log(f"Nhạc nền: {music_label} (mood {music_mood})")
        else:
            log("Không resolve được nhạc nền — video sẽ không có nhạc")
    if not music_file:
        # Nhạc ngẫu nhiên kiểu cũ đã bỏ: không có file nhạc resolve được thì
        # không nhạc luôn, đừng bốc ngẫu nhiên từ thư mục mẫu.
        job.media.bgm_enabled = False

    # ---- Stage 3.6: nền từ link YouTube (nếu chỉ định) ----------------------
    bg_video_file = None
    if args.bg_youtube:
        from threadstudio.render.bg_library import add_youtube_background

        log(f"Chuẩn bị nền từ link YouTube: {args.bg_youtube}")
        res = add_youtube_background(
            args.bg_youtube,
            start=args.bg_start or None,
            duration=max(10, args.bg_duration),
            log=log,
        )
        bg_video_file = str(res["path"])
        log(f"Nền video này dùng đúng đoạn: {bg_video_file}")

    # ---- Stage 4: FFmpeg compositor ---------------------------------------
    log("Ghép video 1080x1920 bằng FFmpeg...")
    # Timeout scale theo độ dài video: VM này render ~3.5-4x realtime
    # (video 124s cần >300s mặc định) nên cho tối đa 30 phút.
    final_mp4 = compose_final_video(job, out_dir, prefer_nvenc=False, timeout_s=1800, clean=args.clean,
                                    bg_preset=None if (args.bg_dir or args.bg == "video") else args.bg,
                                    bg_video_dir=args.bg_dir or None,
                                    bg_video_file=bg_video_file,
                                    bgm_file=music_file, music_mood=music_mood or "",
                                    music_label=music_label or "")
    log(f"Xong: {final_mp4} ({job.total_duration_sec:.1f}s)")

    if args.output:
        dest = Path(args.output)
        if dest.suffix.lower() == ".mp4":
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(final_mp4, dest)
            log(f"Đã copy ra: {dest}")
        else:
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copy2(final_mp4, dest / final_mp4.name)
            log(f"Đã copy ra: {dest / final_mp4.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
