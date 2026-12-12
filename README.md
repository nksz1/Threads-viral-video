<div align="center">

# 🧵 Threads-viral-video

**Threads viral video maker/generator — đọc bài viết & bình luận Threads, tạo video dọc `9:16` (`1080×1920`) với giọng đọc tiếng Việt cho TikTok / Reels / Shorts. Chạy Desktop GUI hoặc headless không cần màn hình.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![UI Fluent Blue](https://img.shields.io/badge/UI-Fluent%20Blue%20(PyQt6)-2563EB?style=for-the-badge)](https://github.com/danieldev23/fluent-blue)
[![TTS CapCut](https://img.shields.io/badge/AI%20Voice-CapCut%20%C2%B7%20VieNeu%20%C2%B7%20Edge-10B981?style=for-the-badge)](https://github.com/K07VN/capcut-tts-api)
[![Encoder FFmpeg](https://img.shields.io/badge/Render-FFmpeg%20NVENC%20%2F%20x264-EF4444?style=for-the-badge&logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![License MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=for-the-badge)](./LICENSE)

</div>

> **Threads-viral-video** — tool tạo video viral từ Threads: cào link bài viết
> thật bằng cookie → đọc bài + bình luận bằng giọng Việt → render video dọc,
> **không cần mở GUI**, chạy được trên server/VM. Nền video parkour lấy từ
> YouTube chỉ bằng link (tự cắt đoạn ngẫu nhiên + tự QC), nhạc nền synth theo
> mood không bản quyền, không meme/SFX ngẫu nhiên sai ngữ cảnh. Có cả giao
> diện Desktop GUI cho ai thích kéo-thả trực quan.

---

## 🎬 Video mẫu

Video thật render bằng chế độ headless từ các bài Threads viral (thẻ bài viết +
bình luận, giọng đọc tiếng Việt, nền Minecraft parkour cắt từ YouTube, nhạc
synth theo mood):

| "Sếp dỗi vì nhân viên không rủ đặt nước" — 20.224 like | "Dự án ma: Có người yêu" — 25.945 like | "Sếp t ổng khùng thật rồi" — 10.742 like |
|---|---|---|
| [![Sếp dỗi](docs/samples/sep-doi.webp)](docs/samples/sep-doi.mp4) | [![Dự án ma](docs/samples/du-an-ma.webp)](docs/samples/du-an-ma.mp4) | [![Sếp khùng](docs/samples/sep-khung.webp)](docs/samples/sep-khung.mp4) |

▶️ **Bấm vào ảnh** để xem video đầy đủ có tiếng (giọng đọc + nhạc nền).

---

## ⚡ Chạy headless — 1 video trong 1 lệnh

```bash
git clone https://github.com/nksz1/Threads-viral-video.git && cd Threads-viral-video
python -m venv venv && ./venv/bin/pip install -r requirements.txt
./venv/bin/pip install yt-dlp            # để thêm nền video YouTube bằng link
./venv/bin/playwright install chromium   # để cào link Threads thật
sudo apt-get install -y ffmpeg           # hoặc: winget install Gyan.FFmpeg (Windows)

# Render 1 video từ link Threads (cần file cookie, xem mục Cookie bên dưới)
./venv/bin/python run_headless.py --url "https://www.threads.com/@user/post/xxxx" \
    --cookies ~/cookies/threads.json \
    --clean --bg-dir assets/yt_bg --music auto --voice-mode owner \
    --voices nam-ban-tin,nam-tu-tin,nho-ngot-ngao,review-phim,co-giao \
    --output my-video.mp4
```

Không có link Threads? Test pipeline ngay bằng kịch bản mẫu (không cần cookie):

```bash
./venv/bin/python run_headless.py --sample
./venv/bin/python run_headless.py --script my_script.txt   # các đoạn cách nhau bằng dòng trống hoặc ---
```

Chi tiết đầy đủ: **[HEADLESS.md](./HEADLESS.md)** — mọi cờ, mọi tính năng headless, troubleshooting.

---

## ✨ Tính năng (bản headless bổ sung)

| Tính năng | Lệnh / ghi chú |
|---|---|
| **Bản sạch (`--clean`)** | Nền tĩnh, **không** video phụ/meme/SFX/ngạc nhiên ngẫu nhiên. Bản gốc chèn meme + nhạc ngẫu nhiên sai ngữ cảnh; bản sạch chỉ giữ thẻ + nền + nhạc theo mood. |
| **Nền video YouTube chỉ bằng link** | `--add-bg "<link YouTube>"` — tool tự tải đúng đoạn cần, **cắt ngẫu nhiên 60s**, tự QC (chuyển động / frame đen / lỗi decode, trượt thì cắt đoạn khác, tối đa 3 lần) rồi bỏ vào pool `assets/yt_bg/`. `--bg-start 20:00` để chỉ định đoạn; `--bg-youtube "<link>"` để dùng đúng link đó làm nền cho video đang render; `--bg-dir assets/yt_bg` để mỗi video bốc ngẫu nhiên 1 đoạn trong pool. |
| **Nhạc nền synth theo mood (`--music auto`, mặc định)** | Nhạc **tự tổng hợp bằng code** (numpy, không bản ghi, không bản quyền, offline): 5 mood `chill / happy / sad / tense / dreamy`, tự detect mood từ **bài gốc** (từ khóa + emoji tiếng Việt), ducking dưới lời đọc, fade in/out. `--music off` để tắt; `--music sad` để ép mood; `--music file/folder` để dùng nhạc của bạn. |
| **Nền preset tĩnh (`--bg`, mặc định `minimal`)** | 7 preset vẽ bằng PIL, không cần file video: `minimal / neon / night / sunset / mint / bokeh / grid`. |
| **Mở rộng viết tắt cho lời đọc (mặc định BẬT)** | Bung số/tiền/giờ/ngày/từ IN HOA cho **lời đọc** (`20k` → `20 nghìn`, `KPI` → `kây pi ai`, `9h30` → `9 giờ 30`), chữ trên thẻ vẫn giữ nguyên. Tắt bằng `--no-abbrev`. |
| **Giọng pitch + chế độ owner (`--voice-mode owner`)** | 9 profile giọng Edge (pitch −9..+4 Hz, rate −8..+8%): chủ thớt cố định giọng đầu, bình luận xoay vòng các giọng còn lại. `--voices nam-ban-tin,nam-tu-tin,...` |
| **Lọc bình luận tiếng Anh (`--vietnamese-only`)** | Loại comment tiếng Anh trước khi render (giọng Việt đọc tiếng Anh nghe sai). |
| **Bài ngắn thì lấy thêm comment (`--max-comments`, mặc định 6)** | Bài hook ngắn (root 1 câu) render ra chỉ ~10s — tăng lên 12–16 comment để video dài 25–35s. |
| **Tìm bài viral ≥10k like** | `loop/find_10k.py` — quét feed + search theo chủ đề tiếng Việt, scrape verify like, xuất `loop/feed_10k.json`. `loop/fetch_feed.py` — lấy link mới từ feed đã đăng nhập. |

---

## 🔑 Cookie (để cào link Threads thật)

Không có cookie thì scraper chạy ẩn danh — Threads thường chặn hoặc trả ít nội dung.

1. Cài extension **Cookie-Editor** trên Chrome → mở https://www.threads.com (đã đăng nhập).
2. Bấm icon Cookie-Editor → Export → **JSON** (đừng chọn định dạng mã hóa/encrypted).
3. Lưu thành `~/cookies/threads.json` (7 cookie: `sessionid, csrftoken, ds_user_id, ig_did, mid, rur, dpr`) rồi truyền `--cookies ~/cookies/threads.json`.

> ⚠️ **Không bao giờ commit file cookie lên GitHub.** File cookie đã có trong
> `.gitignore` qua `user_data/` — nhưng file cookie bạn tự đặt ở `~/cookies/`
> nằm ngoài repo nên càng an toàn. Cookie hết hạn / Threads bắt đăng nhập lại
> thì xuất file mới.

---

## 🎛️ Bảng cờ chính (`run_headless.py --help`)

| Cờ | Mặc định | Ghi chú |
|---|---|---|
| `--url` / `--script` / `--sample` | — | Nguồn nội dung (chọn 1): link Threads / file kịch bản / kịch bản mẫu |
| `--cookies` | — | File JSON cookies (Cookie-Editor export) |
| `--output` | `output/threads-<stamp>-<id>/` | Thư mục job, hoặc đường dẫn file `.mp4` đích |
| `--clean` | bản sạch | Nền tĩnh, không meme/SFX/video ngẫu nhiên; nhạc mood vẫn chạy |
| `--bg` | `minimal` | Nền tĩnh preset PIL (`minimal/neon/night/sunset/mint/bokeh/grid`; `video` = nền ngẫu nhiên kiểu cũ) |
| `--bg-dir` | — | Thư mục video nền (.mp4), bốc ngẫu nhiên 1 file mỗi video; thắng cả `--bg` và nền màu đặc của `--clean` |
| `--add-bg` | — | Chỉ thêm nền vào pool rồi thoát (không render) |
| `--bg-youtube` | — | Dùng link YouTube làm nền cho video đang render |
| `--bg-start` / `--bg-duration` | ngẫu nhiên / 60s | Đoạn cắt cụ thể (`MM:SS` hoặc số giây) / độ dài đoạn |
| `--music` | `auto` | Nhạc synth theo mood (`auto/off/tên mood/file/folder`) |
| `--no-music` / `--no-bgm` | — | Tắt nhạc nền |
| `--voices` | `edge:vi-VN-HoaiMyNeural,edge:vi-VN-NamMinhNeural` | Giọng, cách nhau bằng dấu phẩy; profile pitch: id trần như `nam-tu-tin` |
| `--voice-mode` | `round_robin` | `random / round_robin / single / owner` |
| `--voice-speed` | `1.20` | Tốc độ đọc |
| `--max-comments` | `6` | Số bình luận tối đa (chế độ URL) |
| `--comment-mode` | `top_likes_with_author` | `top_likes_no_author / author_only` |
| `--vietnamese-only` | — | Lọc bình luận tiếng Anh |
| `--theme` | `light` | Theme thẻ: `light / dark` |
| `--no-abbrev` | — | Tắt mở rộng viết tắt (mặc định bật) |
| `--tts-workers` | `1` | Số luồng TTS song song (máy yếu RAM: để 1) |

---

## 🔍 Tìm bài viral để làm video

```bash
# Lấy link mới từ feed đã đăng nhập
./venv/bin/python loop/fetch_feed.py --cookies ~/cookies/threads.json \
    --out loop/feed.json --scrolls 6 --limit 30

# Quét bài >= 10k like (feed + 12 chủ đề tiếng Việt), verify bằng scrape thật
./venv/bin/python loop/find_10k.py --cookies ~/cookies/threads.json
# → loop/feed_10k.json: link, tác giả, like, reply, nội dung chính
```

Chỉ 2 script này được commit; `feed_*.json`, `seen.json`, `out/` là dữ liệu người dùng, không đưa lên GitHub.

---

## 🛠️ Troubleshooting

| Vấn đề | Cách xử lý |
|---|---|
| Qt thiếu `libEGL.so.1` / lỗi Qt | Runner **tự fallback sang PIL** (`render/card_renderer_pil.py`, font BeVietnamPro đóng gói sẵn trong `assets/fonts/`). Không cần sửa gì. Muốn Qt lại: `apt-get install -y libegl1 libgl1 libglib2.0-0 libfontconfig1 libxkbcommon0 libdbus-1-3`. |
| Chromium 403 / không nối được proxy | Scraper chỉ dùng forwarder khi có biến môi trường proxy. Máy sau proxy MITM: xem mục "Egress proxy & Chromium" trong `HEADLESS.md`; máy thường thì không cần. |
| Edge TTS lỗi TLS / cert | Venv cần CA của proxy (nếu có). Máy thường không cần. |
| Video chỉ ~10s | Bài hook ngắn + ít comment: tăng `--max-comments 12` (hoặc 16). |
| Cookie hết hạn / bắt đăng nhập | Xuất file cookie mới bằng Cookie-Editor, thay `~/cookies/threads.json`. |
| Render chết giữa chừng (OOM) | Chạy lại — không chờ RAM. Giữ `--tts-workers 1` trên máy yếu. |
| `yt-dlp` không tìm thấy | `pip install yt-dlp` (cần cho `--add-bg` / `--bg-youtube`). |
| Thẻ nằm cao, dưới trống nhiều | Đã biết (card ở `card_y_pct` 28%). Chưa sửa — đang chờ quyết định căn giữa thẻ. |

---

## 🖥️ Giao diện Desktop

Ngoài chế độ headless, **Threads-viral-video** còn có giao diện Desktop giúp tự động hóa quy trình biến **hàng chục đường link bài viết Threads** (hoặc kịch bản nhập tay) thành video dọc **`9:16` (`1080×1920`)** sắc nét cho TikTok, Facebook Reels và YouTube Shorts.

- **Xử lý lô đa luồng theo tầng (Stage-Pipelined Concurrency)**: Cào bài viết, AI bung từ viết tắt, tổng hợp đa giọng đọc AI và xuất MP4 bằng GPU `h264_nvenc` chạy song song độc lập.
- **Sân khấu `9:16` Kéo-Thả Trực Quan (`WYSIWYG`)**: Kéo chuột đổi vị trí thẻ bình luận Threads & khung video phụ (Meme / Anime / Gameplay), lăn chuột phóng to thu nhỏ trực tiếp theo thời gian thực.
- **Đa nguồn Giọng Đọc AI & Nhân Bản Giọng (Instant Voice Cloning)**: Kết hợp **22 giọng tiếng Việt tự nhiên của CapCut**, **VieNeu-TTS Offline (Clone giọng riêng chỉ từ 3–8 giây mẫu âm thanh)** và **Microsoft Edge Neural TTS**.

### Cài đặt & khởi chạy Studio

```powershell
git clone https://github.com/nksz1/Threads-viral-video.git
cd Threads-viral-video
pip install git+https://github.com/K07VN/capcut-tts-api.git
pip install -e .
playwright install chromium   # (tuỳ chọn) để cào link Threads & đăng nhập
pip install vieneu             # (tuỳ chọn) VieNeu-TTS offline & nhân bản giọng
python run_studio.py
```

### 3 Bộ Cấu Hình Kênh Có Sẵn (Built-in Presets)

| Preset | Mục đích sử dụng | Cấu hình tự động khi nạp |
|---|---|---|
| **Bình Luận Cộng Đồng (Giống Video Mẫu 1)** | Video hỏi đáp cộng đồng nhiều góc nhìn | Bài gốc + **6 bình luận nhiều tim**, trộn ngẫu nhiên **4 giọng Nam/Nữ CapCut** (`1.20×`), thẻ Trắng chuẩn Threads, BGM `20%`, tắt SFX. |
| **Kể Chuyện Dài Tác Giả (Storytelling)** | Chuỗi bài tâm sự / bóc phốt nhiều phần của cùng tác giả | Chế độ **`Chỉ tác giả`** (tới 10 đoạn nối tiếp), khoá **1 giọng Nam Trầm duy nhất** (`1.15×`), thẻ **Nền Tối (Dark)** bo góc `12px`, BGM `18%`. |
| **Bình Luận Hài Meme (Có SFX Chuyển Cảnh)** | Bài hài hước tập trung vào bình luận mặn của cư dân mạng | **8 bình luận nhiều tim (bỏ qua bài gốc)**, giọng hoạt ngôn tốc độ `1.25×`, **bật SFX chuyển thẻ (`40%`)** chèn *Vine Boom / Pop / Whoosh* kèm Meme B-roll. |

---

## 🏗️ Kiến trúc Đa Luồng (Stage-Pipelined Architecture)

```mermaid
flowchart LR
    subgraph Ingest["1. Thu Thập (Scrape Semaphore)"]
        U["Danh sách URL Threads\nhoặc Kịch bản Lô"] --> P["Playwright Persistent Session\n+ Bộ lọc Spam Shopee/Affiliate"]
    end

    subgraph Normalize["2. Chuẩn Hoá (AI Semaphore)"]
        P --> N["Từ điển Teencode Nội bộ\n+ Gemini 2.5 Flash & Vision OCR"]
    end

    subgraph Gate["Chế Độ Duyệt Linh Hoạt"]
        N -->|"Tự động 100%"| R
        N -->|"Chờ duyệt"| I["Inline Script Inspector\n(Sửa lời đọc · Đổi giọng · Nghe thử)"]
        I --> R
    end

    subgraph Render["3 & 4. Sản Xuất Song Song (TTS & FFmpeg Semaphores)"]
        R["TTSRouter\n(CapCut · VieNeu Clone · Edge)\n44.1kHz + dynaudnorm"] --> M["Single-Pass FFmpeg Compositor\n(1080×1920 · NVENC / libx264)"]
        C["Thread-Safe Qt Card Renderer\n(QImage · Light/Dark · Che tên)"] --> M
        A["Kho Media Ngẫu Nhiên\n(3D Grid · Meme B-Roll · BGM · SFX)"] --> M
    end

    M --> O["Thành phẩm <slug>.mp4\n+ timeline.json + narration.wav"]
```

---

## 📂 Cấu trúc Thư mục Dự án

```text
Threads-viral-video/
├── run_studio.py                         # Entrypoint GUI Desktop
├── run_headless.py                       # Entrypoint headless (không GUI) — xem HEADLESS.md
├── HEADLESS.md                           # Tài liệu đầy đủ về chế độ headless
├── AGENTS.md                             # Hướng dẫn cho AI agent vận hành tool
├── pyproject.toml                        # Khai báo package & dependencies chuẩn PEP 621
├── docs/samples/                         # WebP preview + MP4 mẫu (video thật đã render)
├── assets/
│   ├── sample_media/                     # Kho tài nguyên mẫu (bg_grid, sub_videos, bgm, sfx)
│   ├── fonts/                            # Font BeVietnamPro (OFL) cho PIL card renderer
│   └── yt_bg/                            # Pool nền video cắt từ YouTube (không commit, tự thêm bằng --add-bg)
├── loop/
│   ├── fetch_feed.py                     # Lấy link mới từ feed Threads đã đăng nhập
│   └── find_10k.py                       # Tìm bài viral >= 10k like
├── tests/                                # Test: abbrev, music mix, voices, bg_library
├── src/threadstudio/
│   ├── core/
│   │   ├── models.py                     # Dataclasses: VideoJob, SegmentItem, LayoutConfig...
│   │   ├── config.py                     # Lưu trữ cấu hình JSON bền vững & Preset kênh
│   │   └── pipeline.py                   # BatchPipelineManager điều phối đa luồng 4 tầng
│   ├── scrapers/
│   │   └── threads_scraper.py            # Playwright login, GraphQL parser, lọc spam, cookie
│   ├── ai/
│   │   ├── text_normalizer.py            # Từ điển bung viết tắt nội bộ + Gemini 2.5 Flash OCR
│   │   ├── abbrev.py / abbrev_data.py    # Mở rộng số/tiền/giờ/ngày/từ IN HOA cho lời đọc
│   │   └── music.py                      # Nhạc synth theo mood (numpy, offline, không bản quyền)
│   ├── tts/
│   │   ├── router.py                     # TTSRouter hợp nhất CapCut, VieNeu Clone & Edge-TTS
│   │   └── voice_profiles.py             # 9 profile giọng Edge (pitch/rate) + chế độ owner
│   ├── render/
│   │   ├── card_renderer.py              # Vẽ thẻ Threads sắc nét bằng QImage/QPainter đa luồng
│   │   ├── card_renderer_pil.py          # Vẽ thẻ bằng PIL (fallback khi Qt thiếu libEGL)
│   │   ├── backgrounds.py                # 7 preset nền tĩnh PIL
│   │   ├── bg_library.py                 # Nền YouTube: tải đoạn → cắt → QC → pool
│   │   └── ffmpeg_compositor.py          # Ghép 1080x1920 MP4 một lượt (NVENC/x264 + mix âm thanh)
│   └── ui/
│       ├── main_window.py                # Giao diện chính 5 phân khu + CommandPalette (Ctrl+K)
│       └── widgets/stage_canvas.py       # Sân khấu 9:16 kéo-thả & phóng thu trực tiếp
└── scripts/
    ├── download_media_pack.py            # Script tự tải gói Meme, BGM, SFX & nền 9:16 online
    └── egress_forwarder.py               # Forwarder TCP cho Chromium sau proxy MITM (chỉ máy dev)
```

---

## 🔗 Liên kết & Đóng góp (Links & Credits)

- 🎙️ **Thư viện CapCut TTS Python**: [https://github.com/K07VN/capcut-tts-api](https://github.com/K07VN/capcut-tts-api)
- 🎨 **Fluent Blue UI Framework**: [https://github.com/danieldev23/fluent-blue](https://github.com/danieldev23/fluent-blue)
- 🗣️ **VieNeu-TTS & Voice Cloning**: [https://github.com/pnnbao97/VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS)
- 🧭 **Trail Code-Graph**: [https://github.com/trailhq/Trail-Code](https://github.com/trailhq/Trail-Code)

---

## 📄 Giấy phép (License)

Phát hành theo giấy phép **[MIT License](./LICENSE)** — Tự do sử dụng, tuỳ biến và phát triển mở rộng.
