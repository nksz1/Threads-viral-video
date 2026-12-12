"""Voice profiles: nhiều chất giọng từ 2 giọng gốc Edge bằng pitch + rate.

Port từ tool Threads Video Maker (user share, tvm/voices.py) — chỉ lấy 9 profile
tiếng Việt (2 giọng gốc NamMinh/HoaiMy + chỉnh cao độ/tốc độ). Không lấy giọng
tiếng Anh, Google, offline.

Mỗi profile = giọng gốc Edge + pitch (Hz) + rate (% cộng dồn với tốc độ chung).
Dùng làm voice_id trong TTSRouter: id trần (vd "nam-tu-tin") hoặc "profile:<id>".
"""
from __future__ import annotations

from dataclasses import dataclass

NAM = "vi-VN-NamMinhNeural"
NU = "vi-VN-HoaiMyNeural"


@dataclass(frozen=True)
class VoiceProfile:
    id: str
    name: str
    engine_voice: str  # giọng gốc Edge
    pitch: int = 0     # Hz (Edge pitch, vd -9..+4)
    rate: int = 0      # % cộng dồn với tốc độ chung
    gender: str = "Nam"


VOICE_PROFILES: list[VoiceProfile] = [
    VoiceProfile("nam-tu-tin", "Thanh Niên Tự Tin", NAM, pitch=0, rate=4, gender="Nam"),
    VoiceProfile("nam-ban-tin", "Nam Bản Tin", NAM, pitch=-4, rate=-4, gender="Nam"),
    VoiceProfile("alex-dai-de", "Alex Đại Đế", NAM, pitch=-9, rate=0, gender="Nam"),
    VoiceProfile("nho-ngot-ngao", "Nhỏ Ngọt Ngào", NU, pitch=4, rate=2, gender="Nữ"),
    VoiceProfile("review-phim", "Review Phim", NU, pitch=-2, rate=6, gender="Nữ"),
    VoiceProfile("review-phim-2", "Review Phim 2", NAM, pitch=3, rate=8, gender="Nam"),
    VoiceProfile("co-giao", "Cô Giáo Dịu Dàng", NU, pitch=-5, rate=-8, gender="Nữ"),
    VoiceProfile("hoai-my", "Hoài My (gốc)", NU, pitch=0, rate=0, gender="Nữ"),
    VoiceProfile("nam-minh", "Nam Minh (gốc)", NAM, pitch=0, rate=0, gender="Nam"),
]

PROFILE_BY_ID: dict[str, VoiceProfile] = {v.id: v for v in VOICE_PROFILES}


def resolve_voice(voice_id: str) -> tuple[str, str, int, int]:
    """Phân giải voice_id → (provider, raw_voice, pitch_hz, rate_offset_pct).

    - "nam-tu-tin" / "profile:nam-tu-tin" → edge + giọng gốc + pitch/rate của profile.
    - "edge:vi-VN-..." / "capcut:..." / "vieneu:..." → như cũ, pitch/rate = 0.
    - Không rõ → Edge Hoài My mặc định.
    """
    v = (voice_id or "").strip()
    if v.startswith("profile:"):
        v = v[len("profile:"):]
    if v in PROFILE_BY_ID:
        p = PROFILE_BY_ID[v]
        return "edge", p.engine_voice, p.pitch, p.rate
    provider, _, raw = v.partition(":")
    if provider in ("edge", "capcut", "vieneu") and raw:
        return provider, raw, 0, 0
    return "edge", "vi-VN-HoaiMyNeural", 0, 0
