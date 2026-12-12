"""Test nhạc mood (TVM port) + mixer ducking/fade của compositor.

Chạy: ./venv/bin/python tests/test_music_mix.py
- detect_mood trên text thật/tổng hợp (không cần mạng).
- generate('sad') thật bằng numpy (lần đầu chậm, cache sau đó).
- Ducking/fade: trộn narration sine 1000Hz + nhạc sine 200Hz bằng
  _mix_master_audio rồi đo bằng FFT/RMS — nhạc phải nhỏ đi rõ rệt khi có
  giọng đọc (duck ON so với OFF) và nhỏ ở đầu/cuối (fade in/out).
"""
from __future__ import annotations

import sys
import time
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from threadstudio.ai.music import detect_mood, generate, MOODS  # noqa: E402
from threadstudio.core.models import MediaConfig  # noqa: E402
from threadstudio.render.ffmpeg_compositor import _mix_master_audio  # noqa: E402

SR = 44100
TMP = Path("/tmp/music_mix_test")
TMP.mkdir(exist_ok=True)

failures: list[str] = []


def write_wav(path: Path, stereo_f32: np.ndarray) -> None:
    # stereo_f32 shape (N, 2) C-contiguous → tobytes() ra L0 R0 L1 R1... (interleaved).
    pcm = (np.clip(stereo_f32, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32).reshape(-1, 2) / 32768.0


def sine(freq: float, dur: float, amp: float = 0.5) -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    mono = amp * np.sin(2 * np.pi * freq * t)
    return np.column_stack([mono, mono])


def band_mag(stereo: np.ndarray, t0: float, t1: float, freq: float) -> float:
    seg = stereo[int(t0 * SR):int(t1 * SR), 0]
    seg = seg * np.hanning(len(seg))
    spec = np.abs(np.fft.rfft(seg))
    freqs = np.fft.rfftfreq(len(seg), 1 / SR)
    return float(spec[np.argmin(np.abs(freqs - freq))])


def rms(stereo: np.ndarray, t0: float, t1: float) -> float:
    seg = stereo[int(t0 * SR):int(t1 * SR)]
    return float(np.sqrt(np.mean(seg ** 2)))


# --- 1. detect_mood -------------------------------------------------------
print("== detect_mood ==")
cases = [
    ("tâm sự buồn", ["Mình thực sự mất định hướng quá", "buồn lắm, khóc cả đêm, chia tay rồi"], "sad"),
    ("hài", ["haha cười chết mất, hài quá, buồn cười vãi"], "happy"),
    ("drama", ["drama lừa đảo phản bội, bóc phốt công an"], "tense"),
    ("crush", ["crush của mình, thanh xuân, mơ về người thương"], "dreamy"),
    ("đời thường", ["đi làm công việc cuối tuần, gia đình bạn bè"], "chill"),
    ("không từ khóa", ["hôm nay trời đẹp, ăn cơm xong đi ngủ"], "chill"),
]
for label, texts, want in cases:
    got, hits = detect_mood(texts)
    ok = got == want
    print(f"[{'OK  ' if ok else 'FAIL'}] {label}: {got} (khớp: {hits})")
    if not ok:
        failures.append(f"detect_mood {label}: want {want}, got {got}")

# --- 2. generate('sad') thật ----------------------------------------------
print("\n== generate('sad') ==")
t0 = time.time()
sad_wav = generate("sad", 0)
dt = time.time() - t0
arr = read_wav(Path(sad_wav))
peak = float(np.abs(arr).max())
dur = len(arr) / SR
print(f"file: {sad_wav} | gen {dt:.1f}s | dur {dur:.1f}s | peak {peak:.2f} | rms {rms(arr, 0, dur):.3f}")
if not (0.5 < peak <= 1.0 and dur > 20):
    failures.append(f"generate sad: peak {peak}, dur {dur}")
if dt > 180:
    failures.append(f"generate sad quá chậm: {dt:.0f}s")

# --- 3. Mixer: ducking + fade ----------------------------------------------
print("\n== mixer duck/fade ==")
narr = np.zeros((6 * SR, 2), dtype=np.float32)
narr[:2 * SR] = sine(1000, 2, 0.5)
narr[4 * SR:] = sine(1000, 2, 0.5)
narr_path = TMP / "narr.wav"
write_wav(narr_path, narr)
music = sine(200, 6, 0.3)
music_path = TMP / "music.wav"
write_wav(music_path, music)
media = MediaConfig(bgm_enabled=True, bgm_volume_pct=20, sfx_enabled=False)

outs = {}
for duck in (True, False):
    out = TMP / f"mix_duck_{duck}.wav"
    _mix_master_audio(narration_wav=narr_path, segments=[], media=media,
                      total_dur=6.0, out_wav=out, bgm_file=str(music_path), music_duck=duck)
    outs[duck] = read_wav(out)

for duck, arr in outs.items():
    speech = band_mag(arr, 0.5, 1.5, 200)
    gap = band_mag(arr, 2.5, 3.5, 200)
    print(f"duck={duck}: nhạc 200Hz lúc nói={speech:.1f} lúc nghỉ={gap:.1f} tỉ lệ={gap / max(speech, 1e-9):.1f}x")
ratio_on = band_mag(outs[True], 2.5, 3.5, 200) / max(band_mag(outs[True], 0.5, 1.5, 200), 1e-9)
ratio_off = band_mag(outs[False], 2.5, 3.5, 200) / max(band_mag(outs[False], 0.5, 1.5, 200), 1e-9)
if ratio_on < 3.0:
    failures.append(f"duck ON không đủ mạnh: tỉ lệ nghỉ/nói chỉ {ratio_on:.1f}x")
if ratio_off > 2.0:
    failures.append(f"duck OFF mà nhạc vẫn chênh: tỉ lệ {ratio_off:.1f}x")

# Fade: narration im lặng + nhạc → đầu/cuối phải nhỏ hơn giữa
silent = TMP / "silent.wav"
write_wav(silent, np.zeros((6 * SR, 2), dtype=np.float32))
fade_out = TMP / "mix_fade.wav"
_mix_master_audio(narration_wav=silent, segments=[], media=media,
                  total_dur=6.0, out_wav=fade_out, bgm_file=str(music_path), music_duck=True)
farr = read_wav(fade_out)
r_head, r_mid, r_tail = rms(farr, 0.1, 0.5), rms(farr, 2.5, 3.5), rms(farr, 5.5, 5.9)
print(f"fade: đầu={r_head:.3f} giữa={r_mid:.3f} cuối={r_tail:.3f}")
if not (r_head < r_mid * 0.7 and r_tail < r_mid * 0.7):
    failures.append(f"fade yếu: đầu {r_head:.3f} giữa {r_mid:.3f} cuối {r_tail:.3f}")

# Hồi quy: không nhạc → output = narration (đường copy cũ)
plain_out = TMP / "mix_plain.wav"
_mix_master_audio(narration_wav=narr_path, segments=[],
                  media=MediaConfig(bgm_enabled=False, sfx_enabled=False),
                  total_dur=6.0, out_wav=plain_out)
parr = read_wav(plain_out)
print(f"no-music: rms lúc nói={rms(parr, 0.5, 1.5):.3f} lúc nghỉ={rms(parr, 2.5, 3.5):.4f}")
if rms(parr, 2.5, 3.5) > 0.01:
    failures.append("no-music mà khoảng nghỉ vẫn có tiếng")

print()
if failures:
    print(f"FAIL: {len(failures)} lỗi:")
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("PASS: detect_mood đúng, synth wav hợp lệ, ducking + fade hoạt động, no-music hồi quy đúng.")
