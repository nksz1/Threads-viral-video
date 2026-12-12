"""Nền tĩnh vẽ bằng PIL cho video Threads (không cần file video nền).

Port từ tool Threads Video Maker (user share):
- 7 preset trong threads-video-maker/tvm/backgrounds.py
  (night/sunset/mint/bokeh/grid/minimal)
- preset "neon" từ make_default_bg() trong tvm/render.py (đường hầm tím).
Chỉ dùng PIL, không Qt, không phụ thuộc TVM. Ảnh 1080x1920, cache trên đĩa.
Dùng cho chế độ sạch thay nền phẳng #0b0b10 (đỡ trống, vẫn tĩnh, không xao nhãng).
"""
from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

W, H = 1080, 1920

BG_CACHE = Path(__file__).resolve().parents[3] / "bg_cache"
BG_CACHE.mkdir(parents=True, exist_ok=True)


def _vgrad(c0: str, c1: str, c2: str | None = None) -> Image.Image:
    g = Image.linear_gradient("L").resize((W, H))          # đen (trên) → trắng (dưới)
    return ImageOps.colorize(g, black=c0, white=c2 or c1, mid=c1 if c2 else None).convert("RGB")


def _glows(base: Image.Image, colors: list[str], n: int, seed: int, rmin: int, rmax: int, alpha: int = 110,
           blur: int = 40) -> Image.Image:
    rnd = random.Random(seed)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        r = rnd.randint(rmin, rmax)
        x, y = rnd.randint(-100, W + 100), rnd.randint(-100, H + 100)
        c = Image.new("RGB", (1, 1), colors[rnd.randrange(len(colors))]).getpixel((0, 0))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*c, rnd.randint(alpha // 2, alpha)))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")


def _night() -> Image.Image:
    return _glows(_vgrad("#050d1a", "#0a2a45", "#0e4a63"), ["#22d3ee", "#3b82f6", "#6366f1"], 9, 3, 140, 380, 90, 60)


def _sunset() -> Image.Image:
    return _glows(_vgrad("#1b0a38", "#be185d", "#fb923c"), ["#fde68a", "#fb7185", "#f472b6"], 6, 5, 180, 420, 70, 70)


def _mint() -> Image.Image:
    return _glows(_vgrad("#04201f", "#0f766e", "#5eead4"), ["#a7f3d0", "#34d399", "#22d3ee"], 8, 7, 150, 360, 60, 70)


def _minimal() -> Image.Image:
    rad = ImageOps.invert(Image.radial_gradient("L")).resize((W, H))
    return ImageOps.colorize(rad, black="#04050a", white="#1d2440").convert("RGB")


def _grid() -> Image.Image:
    img = Image.new("RGB", (W, H), "#090d1c")
    d = ImageDraw.Draw(img)
    step = 90
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill="#2b3d7d", width=2)
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill="#2b3d7d", width=2)
    vig = ImageOps.invert(Image.radial_gradient("L")).resize((W, H)).filter(ImageFilter.GaussianBlur(40))
    dark = Image.new("RGB", (W, H), "#04050a")
    return Image.composite(img, dark, vig.point(lambda v: min(255, int(v * 1.7))))


def _bokeh() -> Image.Image:
    return _glows(_vgrad("#1e1b4b", "#4c1d95", "#1e3a8a"), ["#f0abfc", "#93c5fd", "#c4b5fd", "#fbcfe8"], 26, 11, 40, 150, 120, 14)


def _neon() -> Image.Image:
    """Nền neon tím dạng 'đường hầm' bằng các khung bo góc lồng nhau (từ make_default_bg)."""
    bg = Image.new("RGB", (W, H))
    px = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        px.line([(0, y), (W, y)], fill=(int(8 + 22 * t), int(4 + 6 * t), int(22 + 38 * (1 - abs(t - .5) * 2))))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    colors = [(168, 85, 247), (217, 70, 239), (99, 102, 241), (139, 92, 246)]
    n = 10
    for i in range(n):
        inset = int(36 + i * 38 + i * i * 1.5)
        gd.rounded_rectangle([inset, inset * 1.5, W - inset, H - inset * 1.5],
                             radius=max(24, 150 - i * 12), outline=colors[i % 4], width=5)
    blur = glow.filter(ImageFilter.GaussianBlur(14))
    bg = ImageChops.add(bg, blur)
    bg = ImageChops.add(bg, glow.point(lambda v: int(v * .8)))
    return bg


PRESETS: dict[str, tuple[str, callable]] = {
    "neon": ("Neon tím", _neon),
    "night": ("Xanh đêm", _night),
    "sunset": ("Hoàng hôn", _sunset),
    "mint": ("Bạc hà", _mint),
    "bokeh": ("Bokeh mơ màng", _bokeh),
    "grid": ("Lưới công nghệ", _grid),
    "minimal": ("Đen tối giản", _minimal),
}

_mem: dict[str, Image.Image] = {}


def preset_image(pid: str) -> Image.Image:
    """Ảnh nền 1080x1920 của preset (pid lạ → minimal). Cache đĩa + bộ nhớ."""
    pid = pid if pid in PRESETS else "minimal"
    if pid in _mem:
        return _mem[pid]
    f = BG_CACHE / f"{pid}_v1.png"
    if f.exists():
        try:
            _mem[pid] = Image.open(f).convert("RGB")
            return _mem[pid]
        except Exception:
            pass
    img = PRESETS[pid][1]().convert("RGB").resize((W, H))
    try:
        img.save(f)
    except OSError:
        pass
    _mem[pid] = img
    return img


def save_preset_png(pid: str, out_path: Path) -> Path:
    """Ghi ảnh preset ra file PNG, trả về đường dẫn (để compositor làm clip nền tĩnh)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    preset_image(pid).save(out_path)
    return out_path
