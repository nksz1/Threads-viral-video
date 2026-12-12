# AGENTS.md — Hướng dẫn cho AI agent vận hành Threads-viral-video

File này dành cho **Muse / AI agent** chạy tool này thay người dùng.
Chi tiết kỹ thuật đầy đủ xem [HEADLESS.md](./HEADLESS.md); file này chỉ ghi
quy tắc vận hành đã chốt.

## Môi trường chạy

- Làm việc trong thư mục repo. Dùng venv của repo: `./venv/bin/python`.
- Chạy với `NO_PROXY="localhost,127.0.0.1"` (một số thư viện vỡ khi parse
  `NO_PROXY` chứa `::1`).
- Cookie Threads: file JSON export từ extension Cookie-Editor, mặc định đặt ở
  `~/cookies/threads.json`, truyền qua `--cookies`. **Không bao giờ** paste
  giá trị cookie vào chat, không commit file cookie, không lưu cookie/key vào
  file trong repo hay memory.
- Không push/commit khi chưa có lệnh của user. Không tạo repo GitHub hộ user.

## Lệnh chuẩn làm 1 video

```bash
./venv/bin/python run_headless.py --url "<link Threads>" \
    --cookies ~/cookies/threads.json \
    --clean --bg-dir assets/yt_bg --music auto --voice-mode owner \
    --voices nam-ban-tin,nam-tu-tin,nho-ngot-ngao,review-phim,co-giao \
    --output <ten-file>.mp4
```

- `--clean`: luôn bật (bản sạch: không meme/SFX/video ngẫu nhiên).
- `--bg-dir assets/yt_bg`: nền video parkour đã QC, bốc ngẫu nhiên mỗi video.
- `--music auto`: nhạc synth theo mood của **bài gốc** (đã fix: chỉ detect trên
  root post, không detect trên toàn bộ comment).
- `--voice-mode owner`: chủ thớt cố định giọng đầu, bình luận xoay vòng.
- Abbrev mặc định BẬT (bung viết tắt cho lời đọc, thẻ hiển thị không đổi).
- Bài có comment tiếng Anh: thêm `--vietnamese-only`.
- Bài hook ngắn (root 1 câu, ít comment): tăng `--max-comments 12` (hoặc 16)
  — mặc định 6 chỉ ra video ~10s.
- **Không render 2 video cùng lúc** (máy yếu RAM/CPU). Render lần lượt.

## Quy trình làm 1 video

1. Tìm bài: `loop/fetch_feed.py` (feed mới) hoặc `loop/find_10k.py`
   (bài ≥10k like). Ưu tiên bài **tiếng Việt**, nhiều like/reply, 5–8 đoạn
   dùng được. Kiểm tra `loop/seen.json` để không làm trùng bài đã làm.
2. Render bằng lệnh chuẩn trên.
3. **QC bắt buộc trước khi giao**: `ffprobe` (đúng 1080×1920, có audio) +
   **xem thật 2–3 frame** dọc video (đầu/giữa/cuối): nền parkour **đang chạy**
   (2 frame khác cảnh nhau), thẻ đọc rõ, không meme, không comment tiếng Anh
   lọt vào (nếu đã bật `--vietnamese-only`), nhạc đúng mood. QC trượt thì
   sửa/rerender, **không giao video footage sai chủ đề** để user tự phát hiện.
4. Thêm bài đã làm vào `loop/seen.json` ngay sau mỗi video đạt.
5. Giao file `.mp4` trong cùng tin nhắn báo xong.

## Thêm nền video bằng link

```bash
# Chỉ thêm vào pool rồi thoát (không render):
./venv/bin/python run_headless.py --add-bg "<link YouTube>"
# Chỉ định đoạn: --add-bg "<link>" --bg-start 20:00 --bg-duration 60
# Dùng link làm nền cho video đang render:
./venv/bin/python run_headless.py --url "<link Threads>" --cookies ~/cookies/threads.json \
    --clean --bg-youtube "<link YouTube>" --music auto --voice-mode owner --voices ...
```

- Mặc định cắt **ngẫu nhiên** 60s trong video (trừ 5s đầu/cuối); `--bg-start`
  chỉ dùng khi user chỉ định timestamp.
- Tool tự QC đoạn cắt (chuyển động / frame đen / decode / thời lượng);
  trượt thì tự thử timestamp khác, tối đa 3 lần. Link đã có trong pool thì
  dùng lại, không tải lại.
- Pool nền: `assets/yt_bg/` (không commit — user tự thêm bằng `--add-bg`).

## Không làm

- Không dùng clip nền/meme/SFX ngẫu nhiên cũ (`assets/sample_media/bg_grid`,
  `sub_videos`, `bgm`, `sfx`) — đã bị thay bằng nền YouTube đã QC + nhạc mood.
- Không giao video chưa tự xem frame thật (xem ảnh tĩnh 1 frame không đủ cho
  cảnh chuyển động — lấy 2–3 frame cách nhau vài giây).
- Không chờ RAM hồi khi render (user cấm); OOM thì chạy lại.
- Không xóa code, chỉ dọn file rác/output khi được lệnh dọn.
- Không sửa card layout (căn giữa thẻ) khi chưa có lệnh — đang chờ user quyết.

## Cấu trúc cần nhớ

- `run_headless.py` — entrypoint headless. `HEADLESS.md` — tài liệu đầy đủ.
- `src/threadstudio/render/bg_library.py` — nền YouTube (`--add-bg`).
- `src/threadstudio/ai/music.py` — nhạc synth theo mood. `ai/abbrev.py` — bung viết tắt.
- `src/threadstudio/tts/voice_profiles.py` — profile giọng pitch + owner.
- `src/threadstudio/render/backgrounds.py` — preset nền tĩnh PIL.
- `loop/fetch_feed.py`, `loop/find_10k.py` — tìm bài. `loop/seen.json` — bài đã làm.
- `tests/` — chạy `./venv/bin/python tests/<tên>.py`, phải pass hết trước khi commit.
