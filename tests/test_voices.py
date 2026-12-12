"""Test voice profiles (pitch) + owner mode (không cần Threads, cần mạng cho Edge TTS).

Chạy: ./venv/bin/python tests/test_voices.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from run_headless import _patch_edge_tts_proxy  # noqa: E402 — patch proxy cho edge-tts như runner

_patch_edge_tts_proxy()

from threadstudio.core.models import SegmentItem  # noqa: E402
from threadstudio.tts.router import TTSRouter, wav_duration_sec  # noqa: E402
from threadstudio.tts.voice_profiles import PROFILE_BY_ID, resolve_voice  # noqa: E402

failures: list[str] = []


def expect(label: str, got, want) -> None:
    ok = got == want
    print(f"[{'OK  ' if ok else 'FAIL'}] {label}: {got!r}")
    if not ok:
        failures.append(f"{label}: want {want!r}, got {got!r}")


print("== resolve_voice ==")
expect("nam-tu-tin", resolve_voice("nam-tu-tin"), ("edge", "vi-VN-NamMinhNeural", 0, 4))
expect("alex-dai-de", resolve_voice("alex-dai-de"), ("edge", "vi-VN-NamMinhNeural", -9, 0))
expect("nho-ngot-ngao", resolve_voice("nho-ngot-ngao"), ("edge", "vi-VN-HoaiMyNeural", 4, 2))
expect("profile:co-giao", resolve_voice("profile:co-giao"), ("edge", "vi-VN-HoaiMyNeural", -5, -8))
expect("edge:HoaiMy", resolve_voice("edge:vi-VN-HoaiMyNeural"), ("edge", "vi-VN-HoaiMyNeural", 0, 0))
expect("capcut", resolve_voice("capcut:BV421_vivn_streaming"), ("capcut", "BV421_vivn_streaming", 0, 0))
expect("bogus", resolve_voice("bogus"), ("edge", "vi-VN-HoaiMyNeural", 0, 0))
print(f"profiles: {len(PROFILE_BY_ID)} (9 kỳ vọng)")

print("\n== assign_voices owner ==")
segs = [SegmentItem(seg_id=f"s{i}", is_root_post=(i == 0), username=f"u{i}") for i in range(4)]
router = TTSRouter()
router.assign_voices(segs, ["nam-ban-tin", "nam-tu-tin", "nho-ngot-ngao"], mode="owner")
got = [s.voice_id for s in segs]
expect("owner", got, ["nam-ban-tin", "nam-tu-tin", "nho-ngot-ngao", "nam-tu-tin"])

print("\n== synth pitch smoke (Edge TTS thật) ==")
for pid in ("alex-dai-de", "nho-ngot-ngao"):
    out = Path(f"/tmp/voice_test_{pid}.wav")
    dur = router.synthesize_single("Xin chào, đây là giọng thử nghiệm.", pid, out, speed=1.2)
    ok = out.exists() and dur > 0.5
    print(f"[{'OK  ' if ok else 'FAIL'}] {pid}: {dur:.2f}s -> {out}")
    if not ok:
        failures.append(f"synth {pid} failed")

print()
if failures:
    print(f"FAIL: {len(failures)} lỗi:")
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("PASS: resolve + owner + pitch synth đều chạy.")
