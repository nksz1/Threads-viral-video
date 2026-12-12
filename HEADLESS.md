# Threads-viral-video — Chạy Headless (không GUI)

Chế độ headless của **Threads-viral-video**: cào link Threads thật bằng cookie,
đọc bài + bình luận bằng giọng Việt, render video dọc `1080×1920` — chạy
không cần màn hình, không cần PyQt6 GUI. Giao diện Desktop (`run_studio.py`)
vẫn dùng được song song.

## Chạy nhanh

```bash
cd Threads-viral-video
NO_PROXY="localhost,127.0.0.1" no_proxy="localhost,127.0.0.1" ./venv/bin/python run_headless.py --sample
```

Các chế độ nguồn nội dung (chọn 1):

```bash
# 1. Kịch bản mẫu có sẵn (không cần login, để test pipeline)
./venv/bin/python run_headless.py --sample

# 2. Kịch bản nhập tay (file text, các đoạn cách nhau bằng dòng trống hoặc ---)
./venv/bin/python run_headless.py --script my_script.txt

# 3. Link Threads thật (cần cookie đăng nhập, xem mục Cookies)
./venv/bin/python run_headless.py --url "https://www.threads.com/@user/post/..." \
    --cookies ~/cookies/threads.json
```

## Tùy chọn chính

| Tùy chọn | Mặc định | Ghi chú |
|---|---|---|
| `--output` | `output/threads-<stamp>-<id>/` | Thư mục job, hoặc đường dẫn file `.mp4` đích (sẽ copy ra đó) |
| `--voice-mode` | `round_robin` | `random` / `round_robin` / `single` / `owner` (chủ thớt cố định giọng đầu, bình luận xoay vòng các giọng còn lại) |
| `--voices` | `edge:vi-VN-HoaiMyNeural,edge:vi-VN-NamMinhNeural` | Giọng, cách nhau bằng dấu phẩy; `round_robin` xen kẽ nam/nữ. CapCut: `capcut:BV421_vivn_streaming`. Profile pitch: id trần như `nam-tu-tin`, `nho-ngot-ngao` (xem dưới) |
| `--voice-speed` | `1.20` | Tốc độ đọc |
| `--max-comments` | `6` | Số bình luận tối đa (chế độ URL) |
| `--comment-mode` | `top_likes_with_author` | `top_likes_no_author` / `author_only` |
| `--theme` | `light` | Theme thẻ: `light` / `dark` |
| `--no-bgm` | tắt nhạc nền | Bí danh của `--music off` |
| `--bgm-volume` | `20` | Âm lượng nhạc nền (phần trăm) |
| `--music` | `auto` | Nhạc synth theo mood: `auto` / `off` / tên mood / `file` / `folder` (xem dưới) |
| `--no-music` | tắt nhạc nền | Bí danh của `--music off` |
| `--music-file` | — | File nhạc cho `--music file` |
| `--music-dir` | — | Thư mục nhạc cho `--music folder` |
| `--bg` | `minimal` | Nền tĩnh preset PIL: `minimal` / `neon` / `night` / `sunset` / `mint` / `bokeh` / `grid`; `video` = video nền ngẫu nhiên kiểu cũ |
| `--no-sub` | tắt video phụ | Mặc định chèn video meme/gameplay mẫu |
| `--clean` | **bản sạch** | Nền preset tĩnh, không video phụ/meme, không SFX, không nhạc ngẫu nhiên — nhạc mood (`--music`) vẫn chạy (xem dưới) |
| `--no-abbrev` | tắt mở rộng viết tắt | Mặc định BẬT: bung số/tiền/giờ/ngày/từ IN HOA cho lời đọc (xem dưới) |
| `--tts-workers` | `1` | VM ít RAM — giữ 1 |
| `--title` | slug tự lấy từ nội dung | Tên file mp4 |

## Chế độ sạch (`--clean`)

Bản mặc định của tool (theo preset gốc) chèn lung tung không theo ngữ cảnh:
video nền `random.choice` từ `assets/sample_media/bg_grid` (6 clip: tunnel cyber,
abstract tối, mưa đêm); video phụ/meme `random.shuffle` từ
`assets/sample_media/sub_videos` (mèo, reaction, parkour...); nhạc nền
`random.choice` từ `assets/sample_media/bgm` (lofi...); SFX `random.choice`
mỗi lần chuyển đoạn từ `assets/sample_media/sfx` (vine boom, bruh, rizz...)
khi `sfx_enabled` bật. Tool không hiểu ngữ cảnh nên chèn sai lúc là tất yếu.
(Lưu ý kiểm chứng 2026-12-11: `settings.json` thực tế có `sfx_enabled: false`
và mọi video vòng lặp đều ghi `sfx: []` — tiếng "âm thanh ghép đại" user nghe
thấy ở video test thật là nhạc nền ngẫu nhiên `bgm_story_night_02.mp3`, không
phải SFX. `--clean` tắt cả hai nên vẫn xử lý đúng.)

`--clean` bật bản sạch (thắng mọi cờ khác, kể cả preset/settings) — trừ nhạc:
nhạc synth theo mood (`--music`, mặc định `auto`) vẫn chạy ở bản sạch, vì đó là
nhạc chủ ý theo nội dung, không phải nhạc ngẫu nhiên. Chỉ `--music off` /
`--no-music` / `--no-bgm` mới tắt nhạc.

```bash
./venv/bin/python run_headless.py --url "https://www.threads.com/@user/post/..." \
    --cookies ~/cookies/threads.json --clean
```

| Hạng mục | Mặc định | `--clean` |
|---|---|---|
| Nền | video ngẫu nhiên từ `bg_grid` | preset tĩnh `--bg` (mặc định `minimal`), xem mục nền |
| Video phụ/meme | reel ngẫu nhiên từ `sub_videos` | không có (`sub_enabled=False`) |
| SFX chuyển đoạn | có nếu `sfx_enabled` | không (`sfx_enabled=False`) |
| Nhạc nền | lofi ngẫu nhiên 20% | nhạc synth theo mood (`--music`, mặc định `auto`); chỉ `--music off` mới tắt |
| Thẻ, avatar, chữ, giọng đọc | giữ nguyên | giữ nguyên (giọng pitch theo `--voices` profile, xem mục giọng) |

`compose_final_video(..., clean=True)` tự ép các cờ media/layout tắt (không phụ
thuộc caller) và ghi `"clean_mode": true` vào `selected-media.json` của job.
Hệ quả thấy được: thẻ vẫn nằm ở vị trí cũ (card_y_pct 28%) nên nửa dưới khung
hình là nền đen trống — chưa căn giữa lại, chờ user duyệt hướng rồi mới chỉnh.

## Nhạc nền synth theo mood (`--music`, mặc định `auto`)

Thay nhạc lofi ngẫu nhiên cũ (`assets/sample_media/bgm`, `random.choice`) bằng
nhạc **tự tổng hợp bằng code** — port từ tool Threads Video Maker user share
(`tvm/music.py` → `src/threadstudio/ai/music.py`). Không thu âm sẵn, không bản
quyền, không cần mạng: numpy tổng hợp sine piano/pluck/bell/pad/bass/kick +
reverb FFT, 5 mood × 3 biến thể tông, loop 16 ô nhịp liền mạch, chuẩn hóa peak 0.8.

| Mood | Nhịp | Hợp với |
|---|---|---|
| `chill` | 78 bpm | đời thường, công việc, học hành (mặc định khi không khớp từ khóa) |
| `happy` | 112 bpm | hài, vui, cười |
| `sad` | 66 bpm | tâm sự, buồn, chia tay |
| `tense` | 92 bpm | drama, lừa đảo, phẫn nộ |
| `dreamy` | 70 bpm | crush, tình yêu, thanh xuân |

- `--music auto`: `detect_mood()` chấm điểm từ khóa tiếng Việt + emoji trong
  lời đọc các đoạn (chill trọng số 0.5 vì là mặc định, các mood khác 1.0),
  không khớp từ nào thì về `chill`. Biến thể (0/1/2) chọn theo hash nội dung
  nên cùng một bài luôn ra cùng một bản nhạc.
- `--music sad` (hoặc tên mood khác): ép mood đó, không detect.
- `--music file --music-file x.mp3` / `--music folder --music-dir dir/`: dùng
  nhạc của bạn (folder thì chọn file theo tên khớp mood).
- `--music off` / `--no-music` / `--no-bgm`: không nhạc. Khi không resolve
  được nhạc (vd folder trống), video cũng không có nhạc — không quay lại bốc
  ngẫu nhiên kiểu cũ.
- Mix: nhạc loop liền mạch theo độ dài video, fade vào 1.5s / fade ra 2.5s,
  **ducking sidechain** tự hạ nhạc khi có giọng đọc
  (`sidechaincompress threshold=0.01 ratio=10 attack=15 release=450`, tham số
  theo TVM render.py). Âm lượng nền theo `--bgm-volume` (mặc định 20%).
- Cache: `<repo>/music_cache/{mood}_{variant}_v1.wav` — sinh lần đầu ~7s
  (sad 58s), các video sau dùng lại ngay. `selected-media.json` ghi
  `music_mood` + `music_label`.
- Test: `tests/test_music_mix.py` — detect_mood 6/6, synth wav peak 0.80,
  ducking đo bằng FFT: nhạc lúc nói nhỏ hơn lúc nghỉ 44x (duck off chỉ 1.5x),
  fade đầu/cuối rõ, không nhạc thì hồi quy đúng.

## Nền preset tĩnh (`--bg`, mặc định `minimal`)

Thay clip màu đặc `#0b0b10` (và video nền ngẫu nhiên kiểu cũ) bằng ảnh nền tĩnh
vẽ bằng PIL — port từ TVM (`tvm/backgrounds.py` + `make_default_bg` trong
`tvm/render.py` → `src/threadstudio/render/backgrounds.py`). 7 preset 1080×1920,
render 0.1–0.5s mỗi cái, cache ở `<repo>/bg_cache/`:

`minimal` (đen tối giản, mặc định) · `neon` (đường hầm tím) · `night` (xanh đêm +
đốm cyan) · `sunset` (hoàng hôn) · `mint` (bạc hà) · `bokeh` (mơ màng) ·
`grid` (lưới công nghệ). `--bg video` giữ video nền ngẫu nhiên kiểu cũ.
Compositor làm clip 2s từ ảnh PNG rồi loop tĩnh như clip màu đặc trước đây.
Ghi `bg_preset` vào `selected-media.json`.

## Nền video YouTube (`--bg-dir`, pool video nền)

Video nền lấy từ YouTube thay cho clip mẫu ngẫu nhiên cũ (`bg_grid`) và nền
tĩnh: `--bg-dir <thư mục .mp4>` — compositor bốc ngẫu nhiên 1 file trong thư
mục mỗi video, thắng cả `--bg` và nền màu đặc của `--clean` (clean vẫn tắt
meme/SFX như cũ). Ghi `bg_video_dir` + đường dẫn clip đã chọn (`background`)
vào `selected-media.json`. Compositor crop giữa 16:9 → 9:16
(`scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920`) và
loop lại theo độ dài video.

Pool hiện tại — `assets/yt_bg/` (nguồn gốc trong `assets/yt_bg/sources/`):
- `mc_parkour_1.mp4` — 60s, 1280×720 60fps h264, cắt từ video 1
  "Minecraft Parkour 7 Minutes Free To Use Gameplay 4K" (XBIaqOm0RKQ, 7:07),
  đoạn 4:47–5:47 đúng ví dụ của user. QC: độ lệch frame 66–104 (chuyển
  động mạnh), luma 45–162, không frame đen, frame xem thật: parkour nhảy
  khối đỏ/lava.
- `mc_parkour_2.mp4` — 60s, 1280×720 60fps h264, cắt từ video 2
  "Minecraft Parkour Gameplay No Copyright" (u7kdVe8q5zs, 30:52), đoạn
  12:00–13:00. QC: độ lệch frame 48–93, luma 82–134, không frame đen, frame
  xem thật: parkour cầu thành phố / leo tháp màu.
- `yt_u7kdVe8q5zs_1200.mp4` — 60s, đoạn 20:00–21:00 của video 2, thêm bằng
  `--add-bg` (xem dưới). QC: lệch frame [71.0, 111.5, 40.3, 43.8] (TB 66.6),
  luma 77–184, 60.0s.
- `yt_XBIaqOm0RKQ_318.mp4` — 60s, đoạn 5:18–6:18 của video 1, thêm bằng
  `--bg-youtube` (start NGẪU NHIÊN). QC: lệch frame [85.6, 97.5, 90.4, 108.4]
  (TB 95.5), luma 67–170, 60.0s.

Cách cắt (ghi lại để làm thêm đoạn mới): tải bằng yt-dlp chỉ đoạn cần
(`--download-sections "*280-355"` + `-f "bv[height<=720]"` — tải full file
quá chậm trên VM, ~45KB/s), rồi cắt chính xác bằng ffmpeg
(`-ss 7 -t 60 -c:v libx264 -preset veryfast -crf 20 -an`).

## Thêm nền YouTube chỉ bằng link (`--add-bg` / `--bg-youtube`)

Từ 2026-12-11, không cần làm tay từng bước nữa: chỉ cần bỏ link video
YouTube vào, tool tự tải → cắt → QC → thêm vào pool
(`src/threadstudio/render/bg_library.py`).

```bash
# Chỉ thêm nền vào pool rồi thoát (không render video):
./venv/bin/python run_headless.py --add-bg "https://youtu.be/u7kdVe8q5zs"
# Chỉ định đoạn cắt cụ thể:
./venv/bin/python run_headless.py --add-bg "https://youtu.be/u7kdVe8q5zs" --bg-start 20:00 --bg-duration 60
# Dùng link làm nền cho video đang render (chuẩn bị nền rồi dùng ĐÚNG đoạn đó):
./venv/bin/python run_headless.py --url "<link Threads>" --cookies ... --clean \
    --bg-youtube "https://youtu.be/XBIaqOm0RKQ" --music auto --voice-mode owner --voices ...
```

- **Đoạn cắt mặc định là NGẪU NHIÊN** (user chỉnh 2026-12-11: không lấy
  giữa video): start ngẫu nhiên trong [5s, thời lượng − 60s − 5s] (trừ 5s
  đầu/cuối cho an toàn), mỗi video mới thêm vào thì đoạn khác nhau cho đa
  dạng. `--bg-start` (dạng `MM:SS` hoặc số giây) dùng khi muốn chỉ định
  timestamp cụ thể; `--bg-duration` đổi độ dài đoạn (mặc định 60s).
- **Dedupe, không tải lại:** cùng video id + cùng start thì dùng lại file
  đã có; không chỉ định start mà pool đã có đoạn nào của video id đó thì
  dùng lại luôn. `--add-bg` lại cùng URL chỉ mất vài giây (chỉ lấy thông
  tin video) và in "Đã có trong pool".
- **QC tự động** (`bg_library.qc_segment`): trích frame 0s/15s/30s/45s/59s,
  tính độ lệch trung bình giữa các frame (phải > 15 — đoạn đạt đo được
  47–104, video tĩnh = 0), luma trung bình mỗi frame (phải > 10, không
  frame đen), thời lượng đúng ±2s, decode được. QC trượt thì thử timestamp
  khác, tối đa 3 lần rồi báo lỗi.
- **File nền lưu ở** `assets/yt_bg/yt_<video_id>_<start_giây>.mp4`
  (vd `yt_u7kdVe8q5zs_1200.mp4`). `--bg-youtube` thắng cả `--bg-dir` và
  nền preset/màu đặc của `--clean` (ghi `bg_video_file` vào
  `selected-media.json`); `--clean` vẫn tắt meme/SFX như cũ.
- **yt-dlp:** code tự tìm binary ở `~/.agent-reach-venv/bin/yt-dlp` rồi
  mới tới PATH (thêm `--no-check-certificate --no-update`); venv
  Threads-viral-video không cần cài thêm. Thiếu thì báo lỗi rõ ràng.
- Test: `tests/test_bg_library.py` PASS (parse timestamp/id, random start
  trong khoảng + đa dạng, QC đạt trên 2 đoạn cũ, QC trượt trên video tĩnh,
  dedupe theo video id).

## Giọng pitch + chế độ owner (`--voices` profile, `--voice-mode owner`)

Port từ TVM (`tvm/voices.py` → `src/threadstudio/tts/voice_profiles.py`):
9 profile tiếng Việt từ chỉ 2 giọng gốc Edge, khác nhau bằng pitch + rate:

| Profile | Gốc | Pitch | Rate | Chất |
|---|---|---|---|---|
| `nam-tu-tin` | NamMinh | 0 Hz | +4% | thanh niên tự tin |
| `nam-ban-tin` | NamMinh | −4 Hz | −4% | bản tin |
| `alex-dai-de` | NamMinh | −9 Hz | 0% | trầm, đại đế |
| `nho-ngot-ngao` | HoaiMy | +4 Hz | +2% | ngọt ngào |
| `review-phim` | HoaiMy | −2 Hz | +6% | review |
| `review-phim-2` | NamMinh | +3 Hz | +8% | review |
| `co-giao` | HoaiMy | −5 Hz | −8% | kể chuyện |
| `hoai-my` / `nam-minh` | gốc | 0 | 0 | chuẩn |

- Dùng id trần trong `--voices` (vd `--voices nam-ban-tin,nho-ngot-ngao,...`),
  router tự phân giải sang giọng gốc + pitch/rate (`edge-tts` hỗ trợ `pitch`
  dạng `+4Hz`/`-9Hz`). `--voices` kiểu cũ `edge:vi-VN-...` / `capcut:...`
  vẫn chạy như trước (pitch/rate = 0).
- `--voice-mode owner`: chủ thớt (bài gốc) cố định giọng đầu tiên trong pool,
  bình luận xoay vòng các giọng còn lại — mỗi người một chất giọng riêng.
  Các mode cũ `random` / `round_robin` / `single` giữ nguyên.
- Test: `tests/test_voices.py` — resolve 7/7, owner đúng thứ tự, synth thật
  Edge TTS với pitch −9 Hz / +4 Hz đều ra wav.

## Mở rộng viết tắt cho lời đọc (abbrev, mặc định BẬT)

Port từ tool Threads Video Maker user share (`threads-video-maker/tvm/abbrev.py`,
xem `src/threadstudio/ai/abbrev.py` + `abbrev_data.py`): sau bước normalize,
`run_headless.py` chạy `abbrev.expand()` lên `spoken_text` của từng đoạn rồi mới
đưa vào TTS. **Chỉ lời đọc đổi, chữ hiển thị trên thẻ không đổi** (thẻ dùng
`raw_text`). Tắt bằng `--no-abbrev`.

| Loại | Trước (lời đọc cũ) | Sau (có abbrev) |
|---|---|---|
| Số tiền | 20k, 5tr, 2tr5, 1.500.000đ | 20 nghìn, 5 triệu, 2 triệu rưỡi, 1500000 đồng |
| Giờ | 9h30, 9:30 | 9 giờ 30 |
| Ngày | 20/11/2025, 20.11.2025 | ngày 20 tháng 11 năm 2025 |
| Từ IN HOA | KPI, CEO | kây pi ai, xi i ô (COVID/NASA/FIFA... đọc như từ thường) |
| Từ điển 500+ mục | shopee, hsg, csgt, crush... | sốp pi, học sinh giỏi, cảnh sát giao thông, cờ rớt... |

Bản port bỏ phần đọc/ghi config file của TVM (luôn dùng mặc định DEFAULTS +
EXTRA, state chỉ nằm trong bộ nhớ). Một chỗ sửa so với gốc: quy tắc ngày
chấm `20.11.2025` ở TVM luôn thêm "ngày" nên "ngày 20.11.2025" thành
"ngày ngày..." — bản port kiểm tra phía trước đã có "ngày"/"hôm" chưa, giống
quy tắc ngày gạch chéo.

Giới hạn đã biết (do `text_normalizer.py` strip ký tự trước khi abbrev chạy):
- Ngày gạch chéo `20/11/2025` trong pipeline thật bị strip `/` thành
  `20 11 2025` nên quy tắc ngày không kịp chạy — chỉ ngày chấm `20.11.2025`
  mới được bung trong pipeline thật (riêng `expand()` gọi trực tiếp thì bung
  được cả hai dạng).
- Dấu `%` cũng bị strip trước nên `100%` đọc thành `100`, không thành
  `100 phần trăm`.
- Hậu tố `m` cho triệu (`40m`, `120M`) TVM không có quy tắc nên giữ nguyên.
- Từ `link` đứng riêng đọc thành `lính` (từ điển TVM cố ý vậy); `UK` viết hoa
  đọc thành `ừ` (từ điển có `uk=ừ`).
- `expand()` gọi trực tiếp trên text thô chứa URL sẽ làm hỏng URL (từ điển có
  `threads→thờ rét`...), nhưng trong pipeline URL đã bị strip ở bước normalize
  trước nên an toàn — không gọi `expand()` trên text thô có URL.

Test: `tests/test_abbrev.py` (17 ca tổng hợp có kỳ vọng + ca biên + 15 đoạn thật
từ `output/*/content.json`, 392 đoạn quét) — chạy bằng `./venv/bin/python tests/test_abbrev.py`.

## Cookies (để cào link Threads thật)

File cookie chuẩn đã verify dùng được: `~/cookies/threads.json`

Định dạng (xuất từ extension Cookie-Editor, dạng JSON thường):

```json
{
  "url": "https://www.threads.com",
  "cookies": [
    {"name": "sessionid", "value": "...", "domain": ".threads.com", "path": "/",
     "expirationDate": 1828463331.0, "secure": true, "httpOnly": true, "sameSite": "no_restriction"},
    "... 7 cookie: sessionid, csrftoken, ds_user_id, ig_did, mid, rur, dpr ..."
  ]
}
```

Runner đọc bằng `load_cookies_file()` trong `src/threadstudio/scrapers/threads_scraper.py`
(chấp nhận cả list trần lẫn object có key `"cookies"`), chuẩn hóa về định dạng
Playwright `add_cookies()` (bỏ dấu `.` đầu domain, đổi `expirationDate` → `expires`,
`sameSite: no_restriction` → `None` khi secure, `Lax` khi không), nạp vào browser
context **trước** khi mở URL. Cookie lỗi lẻ sẽ bị bỏ qua từng cái, không làm chết
cả lần cào.

**Cách xuất cookies (máy bạn):** cài extension Cookie-Editor trên Chrome → mở
https://www.threads.com (đã đăng nhập tài khoản clone) → bấm icon Cookie-Editor →
Export → **JSON** (đừng chọn định dạng mã hóa/encrypted) → gửi file `.json` cho
assistant. ⚠️ File cookie cũ `~/cookies/cookies.json` là bản export
**mã hóa** của Cookie-Editor, không đọc được — bỏ qua, đừng dùng.

**Không có cookie** thì scraper vẫn chạy như bản gốc (ẩn danh) — Threads thường
chặn hoặc trả ít nội dung, nên với link thật nên dùng cookie.

## Pipeline headless làm gì

`run_headless.py` gọi thẳng các tầng lõi, không qua `BatchPipelineManager` (QObject,
cần Qt event loop) và không qua GUI:

1. **Ingest** — `--url` → `scrape_threads_url()` (Playwright, bắt GraphQL/SSR JSON +
   fallback DOM, lọc spam Shopee/affiliate); `--script`/`--sample` → `parse_manual_script()`.
2. **Normalize** — `normalize_segments_batch()` offline (bung teencode, không cần
   key Gemini), rồi `abbrev.expand()` bung tiếp số/tiền/giờ/ngày/từ IN HOA cho
   lời đọc (mặc định bật, `--no-abbrev` để tắt; xem mục abbrev).
3. **TTS** — `TTSRouter` (Edge TTS mặc định; CapCut/VieNeu nếu chỉ định).
   `--voices` chấp nhận profile pitch (`nam-tu-tin`...) và `--voice-mode owner`
   (chủ thớt 1 giọng, bình luận xoay vòng).
4. **Cards** — `render_cards_for_job()` bằng Qt **offscreen** (giữ nguyên vẻ thẻ gốc:
   avatar, tên, like/reply/repost, brand threads). Nếu Qt không khởi động được
   (thiếu lib hệ thống sau restart — xem dưới), tự động fallback sang PIL
   `render_cards_for_job_pil()` (cùng layout, font BeVietnamPro đóng gói sẵn).
5. **Render** — `compose_final_video()` FFmpeg 1080×1920, libx264 (VM không có GPU),
   timeout 1800s (video dài >100s cần >300s mặc định trên VM này). Nhạc mood
   synth (`--music`, mặc định auto) mix với ducking + fade; nền preset tĩnh
   (`--bg`, mặc định minimal).

## Egress proxy & Chromium (chỉ máy dev có proxy MITM)

> Mục này chỉ áp dụng cho máy dev chạy sau egress proxy MITM. Máy thường
> (không đặt biến môi trường proxy) thì scraper nối trực tiếp, không cần
> forwarder: `_playwright_proxy()` trả `None` khi không có proxy env.

Chromium của Playwright **không** nối được trực tiếp tới egress proxy của VM:
CONNECT bị proxy trả `HTTP 403 Forbidden`, trong khi CONNECT y hệt từ curl/Python
lại được `200` (đã loại trừ: credentials, User-Agent, IPv6, `--proxy-server`).
Cách fix: một **forwarder TCP nội bộ** `scripts/egress_forwarder.py`
(127.0.0.1:3129 → hatch-egress-proxy:3128). Scraper tự khởi động nó khi cần
(`ensure_egress_forwarder()` trong `threads_scraper.py`, chạy detached bằng
`setsid`, sống qua các lần gọi exec) và trỏ Playwright tới `http://127.0.0.1:3129`,
kèm `--ignore-certificate-errors` (proxy MITM TLS bằng CA riêng, Chromium không
tin). Đã verify: `example.com` và `www.threads.com` đều 200 qua forwarder; trang
chủ Threads load được feed đã đăng nhập bằng cookie thật.

## Qt offscreen vs PIL (quan trọng)

- Qt offscreen **đã chạy được** khi mới cài (thẻ render đúng, tiếng Việt chuẩn),
  nhưng các lib hệ thống cài bằng apt (`libegl1`...) **không sống qua restart
  của VM** — sau một lần restart, `libEGL.so.1` biến mất và Qt chết với
  `ImportError: libEGL.so.1`. Font hệ thống (`/usr/share/fonts`) thì vẫn còn.
- Vì vậy runner **ưu tiên Qt, tự fallback sang PIL** khi Qt lỗi. PIL renderer
  (`src/threadstudio/render/card_renderer_pil.py`) dùng font **BeVietnamPro
  đóng gói sẵn** trong `assets/fonts/` (OFL, làm cho tiếng Việt) — không phụ
  thuộc gì ngoài venv. Khác biệt so với Qt (đã ghi trong docstring): avatar
  fallback là màu đặc thay vì gradient, emoji bị lược khỏi thẻ (TTS không ảnh
  hưởng), spiral `@` và icon tim vẽ lại bằng arcs/bezier cùng hình học.
- Nếu muốn Qt lại sau restart: `apt-get install -y libegl1 libgl1 libglib2.0-0
  libfontconfig1 libxkbcommon0 libdbus-1-3` (apt update qua proxy mất ~11 phút).

## Môi trường máy dev (VM — ghi chú tham khảo, không bắt buộc trên máy khác)

- Venv riêng: `./venv` (Python 3.12; PyQt6 6.12.1, edge-tts
  7.4.2, capcut-tts-api 1.5.0, playwright 1.65.3, Pillow, numpy).
- Chromium Playwright: `~/.cache/ms-playwright/chromium-1255` + headless shell
  (Chrome 159.0.8154.6).
- **Bắt buộc** chạy với `NO_PROXY="localhost,127.0.0.1"` (httpx vỡ khi parse NO_PROXY
  gốc chứa `::1`/`[::1]`). Script tự ép biến này khi khởi động, nhưng gọi tay thì
  vẫn nên kèm theo.
- Fix chứng chỉ egress đã làm: CA `/usr/local/share/ca-certificates/hatch-egress-ca.crt`
  đã append vào `venv/.../site-packages/certifi/cacert.pem` (bản gốc lưu ở
  `cacert.pem.bak-before-hatch-ca`). Nếu venv cài lại thì làm lại bước này.
- Edge TTS qua proxy: `run_headless.py` tự patch `edge_tts.Communicate` để truyền
  proxy từ env (aiohttp `ws_connect(proxy=None)` không tự lấy proxy env).
- Qt offscreen cần thư viện hệ thống: `libegl1 libgl1 libglib2.0-0 libfontconfig1
  libxkbcommon0 libdbus-1-3` (đã cài bằng apt trên VM này) — **nhưng các lib này
  mất sau restart VM**; runner tự fallback sang PIL nên không cần cài lại.
- Render FFmpeg trên VM này chạy ~3.5–4x realtime (video 124s cần ~7–8 phút);
  timeout mặc định 300s của compositor đã được nâng lên 1800s cho headless
  (`timeout_s` mới trong `compose_final_video`, mặc định GUI vẫn 300s).
- RAM thường chỉ còn vài trăm MB trống — test giữ `--tts-workers 1`, không chờ RAM,
  OOM thì chạy lại.

## File đã thêm / sửa

- **Thêm** `run_headless.py` (entry point headless, repo root).
- **Thêm** `scripts/egress_forwarder.py` (forwarder TCP 127.0.0.1:3129 → egress proxy,
  để Chromium đi được internet).
- **Thêm** `src/threadstudio/render/card_renderer_pil.py` (renderer thẻ bằng PIL,
  fallback khi Qt offscreen không chạy).
- **Thêm** `assets/fonts/BeVietnamPro-Bold.ttf`, `BeVietnamPro-Medium.ttf` (font
  tiếng Việt đóng gói sẵn cho PIL renderer).
- **Sửa** `src/threadstudio/scrapers/threads_scraper.py`: thêm tham số `cookies` cho
  `scrape_threads_url()` + hàm `load_cookies_file()` / `_normalize_playwright_cookies()`;
  thêm `ensure_egress_forwarder()` + `_playwright_proxy()` trỏ qua forwarder nội bộ;
  thêm `--ignore-certificate-errors` khi launch Chromium. Không động vào đường chạy GUI cũ.
- **Sửa** `src/threadstudio/render/ffmpeg_compositor.py`: thêm tham số `timeout_s`
  (mặc định 300, giữ nguyên cho GUI) cho `compose_final_video()` /
  `_run_ffmpeg_compositor()`; `run_headless.py` truyền 1800. Thêm chế độ sạch
  (`clean=True` + helper `_solid_bg_clip()`): nền màu đặc `#0b0b10` tĩnh thay vì
  video ngẫu nhiên, ép tắt BGM/SFX/sub-video, ghi `clean_mode` vào
  `selected-media.json`.
- **Thêm** `src/threadstudio/ai/abbrev.py` + `abbrev_data.py` (port từ Threads
  Video Maker user share): mở rộng viết tắt/số/giờ/ngày/từ IN HOA cho lời đọc
  TTS, bỏ đọc/ghi config file, sửa quy tắc ngày chấm không nhân đôi "ngày".
  Test ở `tests/test_abbrev.py`.
- **Thêm** `src/threadstudio/ai/music.py` (port TVM `music.py`): synth nhạc
  5 mood bằng numpy + `detect_mood()` + cache `<repo>/music_cache/`.
- **Thêm** `src/threadstudio/render/backgrounds.py` (port TVM presets):
  7 nền tĩnh PIL 1080×1920, cache `<repo>/bg_cache/`.
- **Thêm** `src/threadstudio/tts/voice_profiles.py` (port TVM `voices.py`):
  9 profile pitch/rate từ 2 giọng Edge gốc.
- **Thêm** `tests/test_abbrev.py`, `tests/test_music_mix.py`, `tests/test_voices.py`.
- **Sửa** `src/threadstudio/tts/router.py`: `synthesize_single`/`_synth_edge`
  nhận pitch (Hz) + rate offset từ profile; `assign_voices` thêm mode `owner`.
- **Sửa** `src/threadstudio/core/models.py`: `VoiceAssignMode.OWNER`.
- **Sửa** `src/threadstudio/render/ffmpeg_compositor.py`: `_mix_master_audio`
  nhận `bgm_file` chỉ định + ducking sidechain + fade vào/ra + `alimiter`;
  `compose_final_video` nhận `bg_preset`/`bgm_file`/`music_mood`/`music_label`,
  helper `_preset_bg_clip()`; clean không còn ép tắt BGM (nhạc mood được phép);
  `selected-media.json` ghi thêm `bg_preset`, `music_mood`, `music_label`.
- **Sửa** `run_headless.py`: thêm cờ `--clean` (bản sạch: nền trơn tối tĩnh,
  không video phụ/meme, không SFX, không BGM); `--vietnamese-only` (lọc bình
  luận tiếng Anh); `--no-abbrev` (tắt mở rộng viết tắt, mặc định bật); fix
  `--help` crash do `%` trong chuỗi help.

## Đã test xong (2026-12-11)

- **Chế độ `--sample`**: video `threadstudio-sample-test.mp4`
  (29.72s, 1080×1920, h264 + AAC, 12.8 MB) — 6 đoạn, thẻ Qt, TTS Edge HoaiMy/NamMinh.
- **Chế độ `--url` với cookie thật**: video `threadstudio-real-test.mp4`
  (123.75s, 1080×1920, h264 + AAC, 130.9 MB) — post thật
  `https://www.threads.com/@purple_anchovies/post/Dgv3pa-EXhV` ("[GÓC TÂM SỰ]..."),
  7 đoạn (root 85 likes + 6 bình luận), thẻ PIL (Qt chết do mất libEGL sau
  restart), TTS Edge 123.7s, audio mean −18.6 dB / max −2.0 dB. QC 5 frame
  (5s/25s/45s/70s/110s): thẻ đúng nội dung, avatar thật, video meme phụ đổi theo
  đoạn. Lưu ý: post dài bị cắt ở nguồn ~500 ký tự (raw_text 496 ký tự, kết thúc
  giữa câu) — là dữ liệu scraper lấy được, không phải lỗi renderer; lời đọc khớp
  đúng phần text đó.
- CapCut TTS đã test gọi được từ VM (24 giọng Việt, synthesis OK) — các lần chạy
  test dùng Edge TTS theo kế hoạch.
- **Chế độ `--clean` (2026-12-11)**: video `threads-clean-test.mp4`
  (123.75s, 1080×1920, h264 + AAC, 4.5 MB — nhỏ vì nền tĩnh nén tốt) — render lại
  đúng bài `@purple_anchovies` trên với `--clean`. QC 5 frame (5s/30s/60s/90s/115s):
  nền trơn tối tĩnh, không còn clip meme/khung video phụ, chữ tiếng Việt đúng dấu,
  avatar thật; audio chỉ còn giọng đọc (mean −19.2 dB / max −3.4 dB, 1 track AAC;
  `selected-media.json` ghi `background: "solid #0b0b10 (clean mode)"`,
  `sub_videos: []`, `bgm: ""`, `sfx: []`). Lưu ý: nửa dưới khung hình là nền đen
  trống vì thẻ vẫn ở vị trí cũ (card_y_pct 28%) — chưa căn giữa lại.
- **Chế độ `--clean` + abbrev (2026-12-11)**: video `threads-clean-test-abbrev.mp4`
  (123.80s, 1080×1920, h264 + AAC, 4.5 MB) — render lại đúng bài `@purple_anchovies`
  với abbrev mặc định bật. `translation.json` của job chứng minh abbrev chạy
  trong pipeline thật: `ngành CS` → `ngành xi ét`, `hsg` → `học sinh giỏi`.
  QC 2 frame (30s/60s/90s/115s xem thật): thẻ hiển thị chữ gốc không đổi
  (`hsg`, `k`, `mn`...), nền trơn tối, không meme — không regression.
  Test unit: `tests/test_abbrev.py` PASS (17 ca tổng hợp + ca biên + 15 đoạn thật).
- **Demo tổng hợp v2 (2026-12-11)**: video `threads-clean-test-v2.mp4`
  (124.04s, 1080×1920, h264 + AAC, 5.7 MB) — đúng bài `@purple_anchovies` với
  `--clean --bg minimal --music auto --voice-mode owner --voices
  nam-ban-tin,nam-tu-tin,nho-ngot-ngao,review-phim,co-giao`.
  `selected-media.json`: `bg_preset: minimal`, `music_mood: chill`,
  `bgm: music_cache/chill_1_v1.wav`, `sub_videos: []`, `sfx: []`. QC 3 frame
  (5s/60s/115s xem thật): nền gradient tối `minimal` tĩnh, thẻ đúng, không meme.
  Giọng owner đúng: root `nam-ban-tin`, bình luận xoay `nam-tu-tin →
  nho-ngot-ngao → review-phim → co-giao → ...`. Audio: mean −18.7 dB (bản
  không nhạc −19.2 dB) — nhạc nền nhẹ đúng mức. LƯU Ý: auto-detect ra `chill`
  chứ không phải `sad` cho bài tâm sự này — vì các bình luận nhắc `học`/`thời
  gian`/`gia đình` nhiều hơn từ khóa buồn; chỉ tính riêng bài gốc thì ra `sad`
  (khớp: thất vọng, tâm sự). Nếu muốn mood theo bài gốc thì detect chỉ trên
  root post (chưa làm, chờ quyết).
- Runner sẵn sàng cho vòng lặp liên tục: tự tìm link từ feed Threads đã đăng nhập
  (đã test lấy được 10 link post từ trang chủ) → cào → render → video tiếp theo.

## Vòng lặp liên tục (từ 2026-12-11 02:20)

- `loop/fetch_feed.py` — lấy link từ feed đã đăng nhập hoặc 1 trang bất kỳ
  (`--page`, vd trang search `https://www.threads.com/search?q=...`): dùng chung
  cookie + forwarder + Playwright như scraper, trích `a[href*="/post/"]` + đoạn
  text, ghi JSON (`--out`). Feed chính của tài khoản clone toàn bài tiếng Anh;
  tìm bài Việt bằng search với từ khóa "tâm sự", "hỏi thật", "góc tâm sự"...
- `loop/seen.json` — bài đã làm (url + trạng thái + video + thời lượng), đọc
  trước mỗi vòng để không lặp. Đã ghi sẵn video test @purple_anchovies.
- `loop/out/` — video thô từng vòng trước khi copy ra ``
  tên `threads-<slug>.mp4`.
- Fix 2026-12-11: `--help` của `run_headless.py` crash do chuỗi help chứa `%`
  ("Âm lượng nhạc nền (%)") — argparse format lỗi; đã sửa thành "phần trăm".
- Thêm 2026-12-11: cờ `--vietnamese-only` cho `run_headless.py` — sau khi cào,
  bỏ các bình luận bị nhận diện là tiếng Anh (heuristic: >= 2 ký tự dấu Việt thì
  giữ; còn lại đếm từ tiếng Anh thông dụng), giữ lại bài gốc; nếu còn < 3 đoạn
  thì thoát mã 2 để vòng lặp bỏ bài. Lý do: bài gốc tiếng Việt nhưng top comment
  có thể toàn tiếng Anh, giọng Việt đọc nghe sai — video loop 3 lần 1 trượt QC
  vì vậy, render lại với cờ này. Từ nay vòng lặp luôn dùng `--vietnamese-only`.
- Quy định vòng lặp: `--clean` mọi vòng (nền trơn tối, không meme/SFX/BGM),
  giọng Edge mặc định, max-comments 6, QC ffprobe + 3–5 frame trước khi giao.
  Vòng lặp ĐÃ DỪNG từ 2026-12-11 07:00 theo lệnh user (chê meme/SFX/nền ngẫu
  nhiên) — chỉ chạy lại khi user duyệt bản `--clean`.
