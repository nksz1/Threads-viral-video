"""Nhạc nền: tự tạo nhạc không lời theo tâm trạng nội dung, hoặc dùng nhạc của người dùng.

- 5 mood tự tổng hợp bằng numpy (không cần mạng, không dính bản quyền): chill/lofi, vui nhộn, buồn,
  kịch tính, mơ màng. Mỗi mood có 3 biến thể (đổi tông + giai điệu).
- detect_mood(): chấm điểm từ khoá tiếng Việt + emoji trong nội dung các box để chọn mood.
- resolve_music(): trả về (đường dẫn file nhạc, nhãn mô tả, mood, từ khớp) theo chế độ: off / auto / file / folder.

Port từ tool Threads Video Maker (user share, threads-video-maker/tvm/music.py).
Khác bản gốc: bỏ phụ thuộc TVM models/render — cache nhạc ở <repo>/music_cache,
ffmpeg lấy từ PATH; resolve() đổi signature cho pipeline headless (nhận list text
thay vì Settings/boxes).
"""
from __future__ import annotations

import hashlib
import random
import re
import shutil
import subprocess
import unicodedata
import wave
from pathlib import Path

import numpy as np

MUSIC_DIR = Path(__file__).resolve().parents[3] / "music_cache"
MUSIC_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"}
SR = 44100

MOODS: dict[str, str] = {
    "chill": "Chill / Lofi",
    "happy": "Vui nhộn",
    "sad": "Cảm xúc / Buồn",
    "tense": "Kịch tính",
    "dreamy": "Mơ màng / Lãng mạn",
}

# từ khoá (có dấu, chữ thường, so khớp nguyên từ) → mood
KEYWORDS: dict[str, list[str]] = {
    "happy": ["cười", "haha", "hihi", "hài", "hài hước", "ngại", "xấu hổ", "lầy", "bựa", "troll", "vui", "khó đỡ",
              "xỉu", "kỳ cục", "buồn cười", "meme", "ngớ ngẩn", "vô tri", "nhây", "🤣", "😂", "😆", "😅", "🙈", "😹"],
    "sad": ["buồn", "khóc", "nhớ", "chia tay", "mất mẹ", "mất ba", "cô đơn", "tiếc", "thương", "nước mắt",
            "thất vọng", "đã qua", "hối hận", "xin lỗi", "tâm sự", "mệt mỏi", "an ủi", "😢", "😭", "🥲", "💔", "😞"],
    "tense": ["sốc", "rùng rợn", "ma quái", "tức giận", "giận dữ", "drama", "lừa đảo", "phản bội", "công an", "tai nạn",
              "chết", "bạo lực", "khủng khiếp", "kinh khủng", "kinh dị", "kinh hoàng", "tố cáo", "bóc phốt", "ghét",
              "nguy hiểm", "ăn cắp", "ngoại tình", "😱", "😡", "🤬", "😤", "⚠"],
    "dreamy": ["tình yêu", "crush", "thanh xuân", "mơ", "ước", "thơ", "yêu", "người thương", "hẹn hò", "đám cưới",
               "lãng mạn", "đêm khuya", "biển", "❤", "💕", "🥰", "😍", "🌙", "✨"],
    "chill": ["công việc", "đi làm", "cafe", "cà phê", "cuộc sống", "thời gian", "kinh tế", "tiết kiệm", "học",
              "sinh viên", "cuối tuần", "gia đình", "bạn bè"],
}


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def detect_mood(texts: list[str]) -> tuple[str, list[str]]:
    """Chọn mood hợp nhất với nội dung. Trả về (mood, vài từ khớp để báo cho người dùng)."""
    blob = " ".join(texts).lower()
    score = {m: 0.0 for m in MOODS}
    hits: dict[str, list[str]] = {m: [] for m in MOODS}
    for mood, words in KEYWORDS.items():
        for w in words:
            n = len(re.findall(r"(?<!\w)" + re.escape(w) + r"(?!\w)", blob)) if w.isalpha() or " " in w \
                else blob.count(w)
            if n:
                score[mood] += n * (0.5 if mood == "chill" else 1.0)  # chill là mặc định nên trọng số thấp
                hits[mood].append(w)
    best = max(score, key=lambda m: score[m])
    if score[best] <= 0:
        return "chill", []
    return best, hits[best][:4]


# ====================================================================== tổng hợp
def _mid(n: float) -> float:
    return 440.0 * 2 ** ((n - 69) / 12)


def _env(n: int, a: float, r: float) -> np.ndarray:
    e = np.ones(n)
    an, rn = min(int(a * SR), n), min(int(r * SR), n)
    if an > 0:
        e[:an] = np.linspace(0, 1, an, endpoint=False)
    if rn > 0:
        e[n - rn:] *= np.linspace(1, 0, rn)
    return e


def _tvec(d: float) -> np.ndarray:
    return np.arange(int(d * SR)) / SR


def _epiano(f: float, d: float) -> np.ndarray:
    t = _tvec(d)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-3 * t) \
        + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-5 * t)
    return s * np.exp(-2.0 * t) * _env(len(t), 0.008, 0.05) * (1 + 0.06 * np.sin(2 * np.pi * 4.5 * t))


def _pluck(f: float, d: float) -> np.ndarray:
    t = _tvec(d)
    s = sum(a * np.sin(2 * np.pi * h * f * t) * np.exp(-k * t)
            for h, a, k in ((1, 1.0, 6), (2, 0.5, 9), (3, 0.25, 12), (4, 0.12, 15)))
    return s * _env(len(t), 0.003, 0.03)


def _piano(f: float, d: float) -> np.ndarray:
    t = _tvec(d)
    s = sum(a * np.sin(2 * np.pi * h * f * t) * np.exp(-k * t)
            for h, a, k in ((1, 1.0, 1.6), (2, 0.45, 2.4), (3, 0.2, 3.2), (4, 0.1, 4.5)))
    return s * _env(len(t), 0.004, 0.12)


def _bell(f: float, d: float) -> np.ndarray:
    t = _tvec(d)
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-4 * t) \
        + 0.25 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-7 * t)
    return s * np.exp(-1.3 * t) * _env(len(t), 0.004, 0.1)


def _pad(freqs: list[float], d: float, bright: int = 5, attack: float = 0.7, detune: float = 0.003) -> np.ndarray:
    t = _tvec(d)
    out = np.zeros(len(t))
    for f in freqs:
        for dt in (-detune, 0, detune):
            ff = f * (1 + dt)
            out += sum(np.sin(2 * np.pi * h * ff * t) / h for h in range(1, bright + 1))
    return out / (len(freqs) * 3) * _env(len(t), attack, 0.9)


def _bass(f: float, d: float, punch: float = 5.0) -> np.ndarray:
    t = _tvec(d)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-punch * t / max(d, .1)) \
        * _env(len(t), 0.01, 0.06)


def _kick(vol: float = 1.0) -> np.ndarray:
    t = _tvec(0.28)
    ph = 2 * np.pi * np.cumsum(45 + 90 * np.exp(-t * 28)) / SR
    return vol * np.sin(ph) * np.exp(-t * 11)


def _noise_hit(d: float, decay: float, rng: np.random.Generator, high: bool = True) -> np.ndarray:
    t = _tvec(d)
    n = rng.standard_normal(len(t))
    if high:
        n = np.diff(n, prepend=0)
    return n * np.exp(-t * decay)


def _p2(n: int) -> int:
    return 1 << (n - 1).bit_length()


def _lowpass(x: np.ndarray, fc: float) -> np.ndarray:
    size = _p2(len(x))
    spec = np.fft.rfft(x, size)
    f = np.fft.rfftfreq(size, 1 / SR)
    return np.fft.irfft(spec / (1 + (f / fc) ** 4), size)[: len(x)]


def _reverb(x: np.ndarray, seconds: float, wet: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    ir = rng.standard_normal(n) * np.exp(-np.linspace(0, 6, n))
    ir = _lowpass(ir, 3500)
    size = _p2(len(x) + n)
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[:len(x)]
    y /= max(np.abs(y).max(), 1e-9)
    return x * (1 - wet) + y * wet * max(np.abs(x).max(), 1e-9)


class _Mix:
    def __init__(self, seconds: float) -> None:
        self.n = int(seconds * SR)
        self.buf = np.zeros((2, self.n + SR * 4))

    def add(self, sig: np.ndarray, start: float, gain: float = 1.0, pan: float = 0.0) -> None:
        i = int(start * SR)
        j = min(i + len(sig), self.buf.shape[1])
        if i >= j:
            return
        seg = sig[: j - i] * gain
        self.buf[0, i:j] += seg * (1 - max(pan, 0))
        self.buf[1, i:j] += seg * (1 + min(pan, 0))


# (root midi, ký hiệu hợp âm) cho từng mood; 4 hợp âm lặp lại
CH = {"min": [0, 3, 7], "maj": [0, 4, 7], "m7": [0, 3, 7, 10], "maj7": [0, 4, 7, 11], "add9": [0, 4, 7, 14],
      "6": [0, 4, 7, 9], "dom7": [0, 4, 7, 10], "m9": [0, 3, 7, 14]}
PROG = {
    "chill": [(57, "m7"), (53, "maj7"), (48, "maj7"), (55, "6")],
    "happy": [(48, "maj"), (55, "maj"), (57, "min"), (53, "maj")],
    "sad": [(57, "min"), (53, "maj"), (48, "maj"), (52, "dom7")],
    "tense": [(50, "min"), (46, "maj"), (43, "min"), (45, "dom7")],
    "dreamy": [(53, "maj7"), (55, "add9"), (52, "m7"), (57, "m9")],
}
BPM = {"chill": 78, "happy": 112, "sad": 66, "tense": 92, "dreamy": 70}
SHIFT = [0, -2, 3]  # 3 biến thể = 3 tông khác nhau


def synth_mood(mood: str, variant: int = 0, bars: int = 16) -> np.ndarray:
    """Trả về mảng (2, N) float, đã chuẩn hoá, lặp liền mạch."""
    mood = mood if mood in PROG else "chill"
    rnd = random.Random(f"{mood}-{variant}")
    rng = np.random.default_rng(hash((mood, variant)) & 0xFFFF)
    bpm, beat = BPM[mood], 60 / BPM[mood]
    bar = beat * 4
    shift = SHIFT[variant % 3]
    m = _Mix(bars * bar)
    prog = [(r + shift, t) for r, t in PROG[mood]]
    # mẫu arpeggio cố định cho mỗi biến thể: 8 bước, mỗi bước chọn nốt hợp âm (hoặc nghỉ)
    pat = [[rnd.choice([0, 1, 2, 3, 2, 1, None]) for _ in range(8)] for _ in range(4)]

    for b in range(bars):
        root, typ = prog[b % 4]
        tones = [root + o for o in CH[typ]]
        t0 = b * bar
        if mood == "chill":
            m.add(_pad([_mid(n) for n in tones], bar + .3, 3, .4), t0, .30)
            m.add(_bass(_mid(root - 12), beat * 1.9), t0, .26)
            m.add(_bass(_mid(root - 12), beat * 1.4), t0 + beat * 2.5, .2)
            for i, k in enumerate(pat[b % 4]):
                if k is not None:
                    n = tones[k % len(tones)] + (12 if i % 4 == 3 else 0)
                    m.add(_epiano(_mid(n + 12), beat * 1.6), t0 + i * beat / 2 + (0.03 * beat if i % 2 else 0),
                          .34, 0.4 if i % 2 else -0.4)
            for q in (0, 2):
                m.add(_kick(), t0 + q * beat, .4)
            for q in (1, 3):
                m.add(_noise_hit(.18, 22, rng, False) * .5, t0 + q * beat, .35)
            for i in range(8):
                m.add(_noise_hit(.05, 90, rng), t0 + i * beat / 2 + (0.04 * beat if i % 2 else 0), .07)
        elif mood == "happy":
            m.add(_pad([_mid(n) for n in tones], bar, 4, .1), t0, .22)
            for q, o in enumerate((0, 0, 7, 0)):
                m.add(_bass(_mid(root - 12 + o), beat * .9), t0 + q * beat, .26)
            for i, k in enumerate(pat[b % 4]):
                n = tones[(k if k is not None else i) % len(tones)] + (12 if i % 2 else 24)
                m.add(_pluck(_mid(n), beat * .6), t0 + i * beat / 2, .42, 0.35 if i % 2 else -0.35)
            for q in (0, 2):
                m.add(_kick(), t0 + q * beat, .45)
            for q in (1, 3):
                m.add(_noise_hit(.14, 26, rng) * .5, t0 + q * beat, .45)
            for i in range(16):
                m.add(_noise_hit(.04, 110, rng), t0 + i * beat / 4, .05 + .03 * (i % 4 == 2))
        elif mood == "sad":
            m.add(_pad([_mid(n) for n in tones], bar + .5, 6, 1.2, .004), t0, .26)
            m.add(_bass(_mid(root - 12), bar, 1.5), t0, .22)
            for i in range(8):
                n = tones[[0, 1, 2, 1, 0, 1, 2, 1][i] % len(tones)] + 12
                m.add(_piano(_mid(n), beat * 1.8), t0 + i * beat / 2, .45, 0.2 if i % 2 else -0.2)
            if b % 4 == 3:
                m.add(_piano(_mid(tones[2] + 24), beat * 3), t0 + beat * 2, .22, .3)
        elif mood == "tense":
            m.add(_pad([_mid(tones[0]), _mid(tones[0] + 1), _mid(tones[0] + 6)], bar + .3, 8, 1.4, .006),
                  t0, .24)
            for i in range(8):
                m.add(_bass(_mid(root - 12), beat * .45, 4), t0 + i * beat / 2, .17 if i % 2 == 0 else .1)
            m.add(_kick(1.0), t0, .3)
            m.add(_kick(1.0), t0 + beat * 2.5, .2)
            for i in range(8):
                m.add(_noise_hit(.03, 120, rng), t0 + i * beat / 2, .16)
            if b % 4 == 3:  # tiếng 'rise' cuối mỗi 4 ô nhịp
                t = _tvec(bar)
                m.add(rng.standard_normal(len(t)) * (t / bar) ** 2 * _env(len(t), .1, .05), t0, .12)
            if b % 2 == 1:
                for k, n in enumerate((tones[0] + 12, tones[1] + 12, tones[0] + 13)):
                    m.add(_pluck(_mid(n), beat), t0 + beat * (2 + k * .5), .5)
        else:  # dreamy
            m.add(_pad([_mid(n) for n in tones], bar + .6, 5, 1.0, .005), t0, .26)
            m.add(_bass(_mid(root - 12), bar, 1.0), t0, .2)
            for i, k in enumerate(pat[b % 4]):
                if k is not None and i % 2 == 0:
                    n = tones[k % len(tones)] + 24
                    m.add(_bell(_mid(n), beat * 2.2), t0 + i * beat / 2, .3, 0.5 if i % 4 == 0 else -0.5)

    x = m.buf
    tail = x[:, m.n:]
    x = x[:, : m.n]
    x[:, : tail.shape[1]] += tail[:, : m.n]          # gấp phần đuôi reverb/nốt vào đầu → lặp liền mạch
    wet = {"chill": 0.22, "happy": 0.12, "sad": 0.38, "tense": 0.3, "dreamy": 0.5}[mood]
    rev = {"chill": 1.4, "happy": .8, "sad": 2.4, "tense": 1.8, "dreamy": 2.8}[mood]
    cut = {"chill": 4200, "happy": 9000, "sad": 6500, "tense": 5000, "dreamy": 7500}[mood]
    x = np.stack([_reverb(_lowpass(x[c], cut), rev, wet, 11 + c) for c in range(2)])
    if mood == "chill":  # lofi: nhiễu đĩa than rất nhẹ + bão hoà
        crack = (rng.random(x.shape[1]) > 0.9997) * rng.standard_normal(x.shape[1]) * 0.05
        x = np.tanh(x * 1.4) + crack
    x = x / max(np.abs(x).max(), 1e-9) * 0.8
    return x


def _write_wav(path: Path, x: np.ndarray) -> None:
    pcm = (np.clip(x, -1, 1).T * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def generate(mood: str, variant: int = 0) -> str:
    """Tạo (hoặc lấy từ cache) file wav nhạc cho mood/biến thể."""
    mood = mood if mood in MOODS else "chill"
    f = MUSIC_DIR / f"{mood}_{variant % 3}_v1.wav"
    if not f.exists() or f.stat().st_size < 10000:
        _write_wav(f, synth_mood(mood, variant))
    return str(f)


# ====================================================================== chọn nhạc
def list_library(folder: str) -> list[Path]:
    p = Path(folder)
    if not p.is_dir():
        return []
    return sorted(f for f in p.rglob("*") if f.suffix.lower() in AUDIO_EXT)


ALIASES = {
    "happy": ["vui", "happy", "funny", "upbeat", "hai", "nhon", "cheer", "fun"],
    "sad": ["buon", "sad", "emotional", "cam xuc", "piano", "melanchol"],
    "tense": ["kich tinh", "drama", "tense", "dark", "suspense", "horror", "thriller", "cang"],
    "dreamy": ["dreamy", "ambient", "romantic", "tinh yeu", "love", "mo mang", "lang man"],
    "chill": ["chill", "lofi", "lo-fi", "relax", "cafe", "nhe nhang"],
}


def pick_from_library(files: list[Path], mood: str, seed: str) -> Path:
    def score(p: Path) -> int:
        name = _fold(f"{p.parent.name} {p.stem}")
        return sum(1 for a in ALIASES.get(mood, []) if a in name)
    scores = [score(p) for p in files]
    top = max(scores)
    pool = [p for p, s in zip(files, scores) if s == top]
    return random.Random(seed).choice(pool)


def resolve_music(
    *,
    mode: str = "auto",
    mood: str = "auto",
    texts: list[str] | None = None,
    music_file: str = "",
    music_dir: str = "",
    log=None,
) -> tuple[str, str, str, list[str]] | None:
    """Chọn file nhạc nền. Trả về (đường dẫn, nhãn, mood, từ khớp) hoặc None nếu tắt/không có nhạc.

    mode: "off" | "auto" (synth theo mood) | "<tên mood>" (ép mood) | "file" | "folder".
    """
    if mode == "off":
        return None
    if mode in MOODS:  # --music happy/sad/... = ép mood cụ thể, synth như auto
        mood, mode = mode, "auto"
    if mode == "file":
        if music_file and Path(music_file).exists():
            return music_file, Path(music_file).name, "file", []
        if log:
            log("Chưa chọn file nhạc nền hợp lệ — bỏ qua nhạc.", "warn")
        return None

    texts = [t for t in (texts or []) if t and t.strip()]
    seed = hashlib.md5("|".join(texts).encode()).hexdigest()
    if mood != "auto" and mood in MOODS:
        picked, why, hits = mood, "chọn tay", []
    else:
        picked, hits = detect_mood(texts)
        why = ("khớp: " + ", ".join(hits)) if hits else "mặc định"
    if mode == "folder":
        files = list_library(music_dir)
        if not files:
            if log:
                log("Thư mục nhạc trống hoặc không tồn tại — bỏ qua nhạc.", "warn")
            return None
        f = pick_from_library(files, picked, seed)
        return str(f), f"{f.name} (mood {MOODS[picked]} · {why})", picked, hits
    return generate(picked, int(seed[:2], 16) % 3), f"{MOODS[picked]} · tự tạo ({why})", picked, hits


def preview(
    *,
    mode: str = "auto",
    mood: str = "auto",
    texts: list[str] | None = None,
    seconds: int = 15,
) -> tuple[str, str]:
    """Cắt đoạn nghe thử (wav) từ nhạc sẽ được dùng."""
    r = resolve_music(mode=mode, mood=mood, texts=texts)
    if not r:
        raise RuntimeError("Chưa có nhạc để nghe thử (kiểm tra chế độ nhạc / file / thư mục).")
    src, label, _, _ = r
    out = MUSIC_DIR / f"preview_{hashlib.md5(src.encode()).hexdigest()[:10]}.wav"
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    subprocess.run([ffmpeg, "-y", "-i", src, "-t", str(seconds), "-ar", "44100", "-ac", "2",
                    "-af", f"afade=t=out:st={seconds - 2}:d=2", str(out)],
                   capture_output=True, timeout=60, check=True)
    return str(out), label
