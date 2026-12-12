"""PIL fallback for the Threads post/comment card renderer.

Used when Qt offscreen is unavailable (e.g. this VM loses the apt-installed
Qt system libs — libEGL etc. — on runtime restart). Mirrors the layout of
render/card_renderer.py as closely as Pillow allows: same canvas width,
paddings, colors, avatar, username, `@ threads` brand, wrapped body text,
attached image and action bar with metrics.

Differences vs the Qt renderer (documented, not hidden):
  - Fonts: bundled BeVietnamPro (OFL, made for Vietnamese) instead of
    Segoe UI; falls back to system Noto Sans, then DejaVu Sans.
  - Avatar fallback is a solid color (Qt draws a diagonal gradient).
  - Emoji are stripped from card text (Pillow has no color-emoji font on
    this VM; the spoken TTS text is untouched).
  - The spiral `@` glyph and the heart icon are drawn from the same
    geometry as the Qt version (arcs / sampled cubic beziers).
"""
from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ..core.models import LayoutConfig, SegmentItem

_FONTS_DIR = Path(__file__).resolve().parents[3] / "assets" / "fonts"

_EMOJI_RE = re.compile(
    "["
    "\U0001F000-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U00002B00-\U00002BFF"
    "\U0000FE00-\U0000FE0F"
    "\U0000200D"
    "\u200d"
    "\u2640-\u2642"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]+",
    flags=re.UNICODE,
)


def _strip_emoji(text: str) -> str:
    return _EMOJI_RE.sub("", text)


def _find_font(bold: bool = False, italic: bool = False) -> str | None:
    """Pick the best available font file (bundled BeVietnamPro first)."""
    candidates: list[Path] = []
    if bold:
        candidates.append(_FONTS_DIR / "BeVietnamPro-Bold.ttf")
    else:
        candidates.append(_FONTS_DIR / "BeVietnamPro-Medium.ttf")
        candidates.append(_FONTS_DIR / "BeVietnamPro-Bold.ttf")
    candidates += [
        Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold else "NotoSans-Regular.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return None


def _font(size: int, bold: bool = False, italic: bool = False) -> ImageFont.FreeTypeFont:
    path = _find_font(bold=bold, italic=italic)
    if path:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default(size=size)


def format_metric(n: int) -> str:
    if n >= 1_000_000:
        v = n / 1_000_000.0
        return f"{v:.1f}M".replace(".0M", "M")
    if n >= 1_000:
        v = n / 1_000.0
        return f"{v:.1f}K".replace(".0K", "K")
    return str(max(0, n))


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    """Word-wrap text to fit `width` pixels (keeps explicit line breaks)."""
    lines: list[str] = []
    for para in text.split("\n"):
        para = para.strip()
        if not para:
            lines.append("")
            continue
        words = para.split()
        cur = ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if draw.textlength(trial, font=font) <= width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


def _cubic(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    mt = 1 - t
    return mt**3 * p0 + 3 * mt**2 * t * p1 + 3 * mt * t**2 * p2 + t**3 * p3


def _heart_points(x: float, cy: float, steps: int = 14) -> list[tuple[float, float]]:
    """Sample the same cubic-bezier heart outline as the Qt renderer."""
    segs = [
        ((x + 14, cy + 11), (x + 2, cy + 3), (x - 2, cy - 8), (x + 7, cy - 11)),
        ((x + 7, cy - 11), (x + 11, cy - 12), (x + 14, cy - 8), (x + 14, cy - 6)),
        ((x + 14, cy - 6), (x + 14, cy - 8), (x + 17, cy - 12), (x + 21, cy - 11)),
        ((x + 21, cy - 11), (x + 30, cy - 8), (x + 26, cy + 3), (x + 14, cy + 11)),
    ]
    pts: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1), (x2, y2), (x3, y3) in segs:
        for i in range(steps + 1):
            t = i / steps
            pts.append((_cubic(x0, x1, x2, x3, t), _cubic(y0, y1, y2, y3, t)))
    return pts


def render_threads_card_pil(seg: SegmentItem, layout: LayoutConfig, *, base_width: int = 920) -> Image.Image:
    """Render one Threads card into an RGBA PIL image (same geometry as Qt)."""
    is_dark = layout.card_theme == "dark"
    bg = (24, 24, 27, 255) if is_dark else (255, 255, 255, 255)
    fg = (244, 244, 245, 255) if is_dark else (20, 20, 20, 255)
    muted = (161, 161, 170, 255) if is_dark else (38, 38, 38, 255)
    border = (46, 46, 52, 255) if is_dark else (229, 231, 235, 255)

    pad_x = 40
    pad_top = 32
    pad_bottom = 30
    avatar_size = 58
    header_gap = 22
    content_w = base_width - pad_x * 2

    body_font = _font(31)
    user_font = _font(26, bold=True)
    brand_font = _font(33, bold=True)
    metric_font = _font(23)

    # Measure body text first (need height before creating the canvas).
    body_text = _strip_emoji(seg.raw_text.strip())
    probe = Image.new("RGBA", (10, 10))
    pdraw = ImageDraw.Draw(probe)
    body_lines = _wrap_text(pdraw, body_text, body_font, content_w) if body_text else []
    line_h = int(31 * 1.42)
    text_h = len(body_lines) * line_h if body_lines else 0

    attached: Image.Image | None = None
    attached_draw_h = 0
    attached_draw_w = 0
    if seg.image_locals:
        p = Path(seg.image_locals[0])
        if p.exists():
            try:
                loaded = Image.open(p).convert("RGBA")
                scale = min(content_w / loaded.width, 520 / loaded.height)
                attached_draw_w = max(1, int(loaded.width * scale))
                attached_draw_h = max(1, int(loaded.height * scale))
                attached = loaded.resize((attached_draw_w, attached_draw_h), Image.LANCZOS)
            except Exception:
                attached = None

    footer_h = 44
    total_h = pad_top + avatar_size + header_gap + text_h
    if attached is not None:
        total_h += 18 + attached_draw_h
    total_h += 22 + footer_h + pad_bottom

    img = Image.new("RGBA", (base_width, total_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    radius = float(max(0, min(64, layout.card_radius_px)))
    card_rect = [0.5, 0.5, base_width - 1.0, total_h - 1.0]
    if radius > 0.5:
        draw.rounded_rectangle(card_rect, radius=radius, fill=bg,
                               outline=border if is_dark else None, width=2 if is_dark else 1)
    else:
        draw.rectangle(card_rect, fill=bg, outline=border if is_dark else None, width=2 if is_dark else 1)

    # 1. Avatar circle
    av_x, av_y = float(pad_x), float(pad_top)
    avatar_img: Image.Image | None = None
    if seg.avatar_local and Path(seg.avatar_local).exists():
        try:
            avatar_img = Image.open(seg.avatar_local).convert("RGBA")
        except Exception:
            avatar_img = None
    mask = Image.new("L", (avatar_size, avatar_size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, avatar_size - 1, avatar_size - 1], fill=255)
    if avatar_img is not None:
        w, h = avatar_img.size
        s = max(avatar_size / w, avatar_size / h)
        resized = avatar_img.resize((int(w * s), int(h * s)), Image.LANCZOS)
        ox, oy = (resized.width - avatar_size) // 2, (resized.height - avatar_size) // 2
        img.paste(resized.crop((ox, oy, ox + avatar_size, oy + avatar_size)), (int(av_x), int(av_y)), mask)
    else:
        h_bytes = hashlib.md5(seg.username.encode("utf-8")).digest()
        import colorsys

        hue = (h_bytes[0] % 360) / 360.0
        r, g, b = colorsys.hsv_to_rgb(hue, 0.6, 0.84)
        circle = Image.new("RGBA", (avatar_size, avatar_size), (0, 0, 0, 0))
        ImageDraw.Draw(circle).ellipse(
            [0, 0, avatar_size - 1, avatar_size - 1],
            fill=(int(r * 255), int(g * 255), int(b * 255), 255),
        )
        img.paste(circle, (int(av_x), int(av_y)), mask)
        initial = (seg.username[:1] or "T").upper()
        ifont = _font(int(avatar_size * 0.44), bold=True)
        bbox = draw.textbbox((0, 0), initial, font=ifont)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((av_x + (avatar_size - tw) / 2 - bbox[0], av_y + (avatar_size - th) / 2 - bbox[1]),
                  initial, font=ifont, fill=(255, 255, 255, 255))

    # 2. Username (or privacy pill)
    uname_x = av_x + avatar_size + 18
    if layout.hide_username:
        pill_col = (63, 63, 70, 255) if is_dark else (212, 212, 216, 255)
        pill_w = min(240.0, max(120.0, len(seg.username) * 14.0))
        draw.rounded_rectangle([uname_x, av_y + 17, uname_x + pill_w, av_y + 41], radius=12, fill=pill_col)
    else:
        draw.text((uname_x, av_y + avatar_size / 2 - 13), seg.username, font=user_font, fill=fg)

    # 3. Top-right `@ threads` brand
    word = "threads"
    word_w = draw.textlength(word, font=brand_font)
    word_x = base_width - pad_x - word_w
    draw.text((word_x, av_y + avatar_size * 0.5 - 17), word, font=brand_font, fill=fg)
    gx = word_x - 36
    gy = av_y + avatar_size * 0.5
    draw.arc([gx - 14, gy - 15, gx + 14, gy + 15], start=-295, end=0, fill=fg, width=3)
    draw.ellipse([gx - 6, gy - 5, gx + 6, gy + 8], outline=fg, width=3)
    draw.arc([gx - 2, gy - 6, gx + 13, gy + 9], start=85, end=265, fill=fg, width=3)

    # 4. Body text
    cursor_y = av_y + avatar_size + header_gap
    for line in body_lines:
        draw.text((float(pad_x), cursor_y), line, font=body_font, fill=fg)
        cursor_y += line_h

    # 5. Attached photo
    if attached is not None:
        cursor_y += 18
        img_x = float(pad_x) + (content_w - attached_draw_w) * 0.5
        clip_mask = Image.new("L", (attached_draw_w, attached_draw_h), 0)
        ImageDraw.Draw(clip_mask).rounded_rectangle(
            [0, 0, attached_draw_w - 1, attached_draw_h - 1], radius=16, fill=255
        )
        img.paste(attached, (int(img_x), int(cursor_y)), clip_mask)
        draw.rounded_rectangle(
            [img_x, cursor_y, img_x + attached_draw_w, cursor_y + attached_draw_h],
            radius=16, outline=border, width=2,
        )
        cursor_y += attached_draw_h

    # 6. Action bar (Heart, Comment, Repost, Share)
    footer_y = float(total_h - pad_bottom - footer_h * 0.5)
    x = float(pad_x)
    cy = footer_y
    pen_w = 2
    # Heart
    draw.line(_heart_points(x, cy), fill=muted, width=pen_w, joint="curve")
    x += 38
    if seg.likes > 0:
        label = format_metric(seg.likes)
        draw.text((x, cy - 11), label, font=metric_font, fill=muted)
        x += draw.textlength(label, font=metric_font) + 34
    else:
        x += 26
    # Reply bubble
    draw.ellipse([x + 1, cy - 12, x + 25, cy + 10], outline=muted, width=pen_w)
    draw.line([(x + 4, cy + 7), (x + 1, cy + 12)], fill=muted, width=pen_w)
    x += 36
    if seg.replies > 0:
        label = format_metric(seg.replies)
        draw.text((x, cy - 11), label, font=metric_font, fill=muted)
        x += draw.textlength(label, font=metric_font) + 34
    else:
        x += 26
    # Repost loop
    draw.rounded_rectangle([x + 2, cy - 9, x + 26, cy + 9], radius=5, outline=muted, width=pen_w)
    draw.line([(x + 18, cy - 13), (x + 22, cy - 9), (x + 18, cy - 5)], fill=muted, width=pen_w)
    x += 38
    if seg.reposts > 0:
        label = format_metric(seg.reposts)
        draw.text((x, cy - 11), label, font=metric_font, fill=muted)
        x += draw.textlength(label, font=metric_font) + 34
    else:
        x += 26
    # Share paper plane
    draw.polygon([(x + 2, cy - 9), (x + 25, cy - 9), (x + 12, cy + 11), (x + 9, cy + 1)],
                 outline=muted, width=pen_w)

    return img


def render_cards_for_job_pil(segments: list[SegmentItem], layout: LayoutConfig, cards_dir: Path) -> None:
    """Render all enabled segments' cards with PIL (same output layout as Qt)."""
    cards_dir.mkdir(parents=True, exist_ok=True)
    for idx, seg in enumerate(segments):
        if not seg.enabled:
            continue
        img = render_threads_card_pil(seg, layout, base_width=920)
        out_png = cards_dir / f"{idx:02d}_{seg.seg_id}.png"
        img.save(str(out_png), "PNG")
        seg.card_png_path = str(out_png)
