# vidgen — Voice-over + text → video minh họa

Công cụ biến kịch bản + giọng đọc (voice-over) thành video có ảnh minh hoạ, hiệu ứng Ken Burns và chuyển cảnh, dành cho kênh YouTube dạng kể chuyện / tài liệu.

Yêu cầu: Python 3.10+ (`pip install requests pillow fastapi uvicorn python-multipart playwright`), ffmpeg/ffprobe trong PATH.
Copy `settings.example.json` thành `settings.json` (hoặc nhập key trong tab ⚙ là tự tạo file).

## Làm phim lịch sử trái cây

Mở project **Durian - Producer Cut** để thử bản tám phần. Project Durian gốc giữ nguyên. Bản thử có lời đọc và tám nguồn tham khảo, chưa có giọng hay hình.

1. Vào **⓪ Ý tưởng → Chọn quả → Nghiên cứu lịch sử và đối thủ**. Chọn ý tưởng rồi mở từng đường dẫn trong **Nguồn**. Chỉ đánh dấu **Đã đối chiếu** khi trang thực sự hỗ trợ thông tin. Có thể thêm nguồn thủ công. Các URL đề xuất chưa được phần mềm xác minh. Sửa câu hoặc URL sẽ bỏ dấu xác nhận.
2. Chọn thời lượng và lưu nguồn cho project hiện tại, hoặc tạo kịch bản mới để lưu cùng project. File `documentary/research.json` giữ các dẫn chứng. Chỉ các dòng đã đánh dấu được gửi kèm yêu cầu viết, sửa hoặc đánh giá nội dung. Nếu nhà cung cấp không duyệt web, kết quả nghiên cứu có thể trống.
3. Hộp **Biên tập** kiểm tra tại máy khi mở hoặc lưu. Thời lượng dự kiến dùng bản thu khớp trong kế hoạch hiện tại hoặc giọng Kokoro đã lưu, nhịp trung vị của những phần đó hoặc 143 từ/phút theo tốc độ cấu hình, cộng khoảng nghỉ và đệm đầu cuối. Chưa tính thẻ chương. **Đánh giá nội dung bằng AI** gửi kịch bản cho AI chat đã chọn. Xem góp ý, chọn phần cần sửa, kiểm tra thay đổi và bản dự phòng. Đổi kịch bản, thời lượng, tiêu đề hay nguồn có thể làm đánh giá hết hiệu lực.
4. **Giọng đọc · Clipchamp** là lựa chọn mặc định cho video dài. Bấm **Nghe thử vài giọng**, chọn giọng và tốc độ rồi bấm **Cập nhật giọng Clipchamp**. Lần đầu đăng nhập Clipchamp trong cửa sổ trình duyệt vừa mở nếu cần. Để trống **Chỉ part** cho cả bài hoặc nhập `2`, `2-5`. Nghe so sánh rồi bấm **Dùng bản mới cho tất cả các part** để thay giọng và căn lại cảnh. Kokoro nằm trong mục thu gọn bên dưới.
5. Trong **② Cảnh & Ảnh**, **Lập storyboard** mặc định chỉ chia ý. Mỗi part có cảnh cần viết dùng một yêu cầu AI. Chọn nguồn ảnh rồi chạy lại để lấp chỗ thiếu. Hệ thống dùng lại cảnh phù hợp, căn lại cảnh chỉ đổi thời gian và giữ cảnh có chỉnh sửa cần kiểm tra. Muốn thay hẳn, mở từng cảnh hoặc dùng tùy chọn lập lại toàn bộ part trong **Chia ý + Flow**. Bản cũ được lưu ở `pics/_old_script`.

Kiểm thử ngoại tuyến bằng `py -3.12 -B -m unittest discover -s tests -v`. Bộ kiểm thử dùng thư mục tạm và phản hồi giả lập, không gọi dịch vụ AI.

### Khi cập nhật Clipchamp

- Bấm vào tên giọng để xem danh sách. Gõ vào ô tìm kiếm, bấm Enter để chọn hoặc Esc để giữ nguyên. **Thử giọng đã chọn** đọc bằng một giọng. **Nghe thử vài giọng** dùng các tên trong ô bên cạnh.
- App có sẵn 89 giọng English (United States). **Đồng bộ giọng** đọc danh sách theo ngôn ngữ trong Clipchamp và lưu vào `data/clipchamp-voices.json` để dùng cho các project. Khi chưa kết nối được trình duyệt Flow, app dùng hồ sơ trình duyệt riêng `browser-profile-clipchamp/` và mở lại bản nháp của nó. Đồng bộ không tạo bản thu.
- Ứng dụng lưu giọng, tốc độ và lựa chọn nhấn nhá theo project sau lần chạy thành công. Lần tiếp theo chỉ gửi những phần mới hoặc đã đổi cho Clipchamp. Chỉnh âm lượng hay khoảng lặng đầu cuối chỉ cần xử lý lại MP3 gốc nếu còn file. Khi chạy lại sau lỗi, các part đã hoàn thành vẫn được giữ.
- Có thể sửa dấu câu trong `voices_clipchamp/texts/part N.txt`. Nếu lời sửa tay khác kịch bản hoặc file giọng đã sửa bên ngoài, ứng dụng dừng để giữ bản cũ. Để thay thế, chọn riêng part đó và bật **Đọc lại cả phần không đổi**. Bản sao lưu ở `voices_clipchamp/_old/`. Không đánh dấu tùy chọn này nếu vẫn muốn giữ bản sửa tay đang xung đột.
- File cũ chưa có thông tin đối chiếu có thể cần thu lại một lần. File đang dùng trong `voices/` chỉ đổi khi áp dụng bản mới. Muốn chỉnh khoảng lặng đầu cuối hoặc âm lượng chung, mở mục Kokoro bên dưới.

## GUI (khuyên dùng)

Chạy `start.bat` (hoặc `python app.py`) rồi mở http://127.0.0.1:18765

Trong **Kokoro**, chế độ **Kể chuyện** đọc chậm hơn ở câu có cụm đánh dấu như `**the seed**`. **Nghe thử** phát WAV trực tiếp từ Kokoro. Khi lưu M4A, app dùng một mức âm lượng cho cả phần. Tạo giọng cần `kokoro-onnx` và `soundfile`.

1. **① Dữ liệu**: tạo project, kéo thả file kịch bản `.md` + các file voice → kiểm tra bảng ghép part ↔ voice → **Phân cảnh**.
2. **② Cảnh & Ảnh**: mỗi cảnh có lời thoại, nút ▶ nghe đúng đoạn voice, từ khoá tìm ảnh, prompt AI.
   - **⚡ Auto-fill**: tự lấy ảnh ngang đầu tiên, chưa trùng, cho mọi cảnh còn thiếu, thử lần lượt các nguồn đã tick.
   - **🔍 Tìm ảnh**: tìm trên một hoặc tất cả nguồn, bấm vào ảnh để chọn · **✨ AI tạo** · **⬆ Tải ảnh lên** · **✕ Xoá**. Kéo thả hoặc Ctrl+V ảnh / link ảnh vào cảnh.
   - **＋** thêm nhiều ảnh cho 1 cảnh (chia đều thời lượng).
   - **✂ Khung hình**: kéo chọn vùng hiển thị, giữ nguyên ảnh + nền mờ, hoặc lia toàn ảnh; hiệu ứng riêng cho từng ảnh. Mặc định: ảnh dọc → nền mờ, ảnh gần vuông → giữ phần trên.
   - **⚡ Xem thử**: xem ngay cảnh đó trên trình duyệt (giọng + ảnh + hiệu ứng), không cần render.
3. **③ Render**: độ phân giải, chuyển cảnh / hiệu ứng (cố định, luân phiên hoặc ngẫu nhiên theo seed), zoom, tiêu đề…
   - **⚡ Xem tức thì** cả part, hoặc **🎬 Render nháp 480p** vài giây để xem đúng kiểu chuyển cảnh.
   - Render chỉ làm lại part có thay đổi; part không đổi giữ bản cũ.
   - **🔧 Nhờ agent sửa video theo nhận xét** (hiện khi đã có video): dán review YouTube / góp ý của anh, app ghép thêm lỗi tự kiểm tra (ảnh đứng lâu, thiếu nhãn, ảnh không rõ giấy phép, ảnh AI, kết thúc, thiếu đuôi end screen) + bảng mốc thời gian → ảnh → lời đọc thành `IMPROVE_PROMPT.md`. **▶ Gửi cho agent** (Codex chạy nền / mở Antigravity) hoặc **📋 Chỉ lấy prompt** để dán vào agent bất kỳ. Kết quả: `output/video_<agent>_v2.mp4` + `notes_<agent>_v2.md`, không đè video cũ.
   - **📺 YouTube**: tiêu đề, mô tả, timestamps chương (theo thời lượng thật), tags, credits ảnh → nút copy mô tả hoàn chỉnh (lưu ở `<project>/youtube.json`).
4. **⚙ Nguồn ảnh**: nhập API key (lưu trong `vidgen/settings.json`).

| Nguồn | Key | Ghi chú |
|---|---|---|
| Wikimedia Commons | không | ảnh thật, lịch sử, địa danh; license CC/PD |
| Openverse | không | tổng hợp Flickr + kho CC |
| Pexels / Pixabay / Unsplash | miễn phí, cần đăng ký | ảnh stock đẹp, license thoáng |
| Gemini / ChatGPT / Grok **web** | không (dùng tài khoản đăng nhập) | điều khiển Chrome thật qua CDP, giống google-flow-browser-mcp |
| OpenAI / Gemini API | trả phí / free tier | tạo ảnh AI từ prompt + style chung |

### AI qua web (Gemini / ChatGPT / Grok)
- Tab ⚙ → **Mở trình duyệt + 3 trang để đăng nhập**. Nếu đã có Chrome chạy CDP ở cổng 9222 (ví dụ Chrome của Flow MCP), vidgen dùng lại nó. Nếu chưa, vidgen mở Chrome với profile riêng `vidgen/browser-profile` (chỉ cần đăng nhập lần đầu).
- Mỗi lần tạo ảnh: mở tab mới → gõ prompt → chờ ảnh → lưu → đóng tab. Lỗi thì tab được giữ lại và ảnh chụp màn hình lưu ở `vidgen/data/`.
- Mỗi lần chỉ chạy 1 việc. Khi giao diện các trang đổi, sửa selector trong bảng `SITES` ở [browser_ai.py](browser_ai.py).

Thêm nguồn mới: viết 1 hàm trong `sources.py` và đăng ký vào `SOURCES`.


## Cấu trúc 1 project (mỗi video 1 thư mục)

```
<project>/
  texts/*.md          kịch bản: các mục "## Part 01. Tiêu đề (...)" + marker [pause 0.3s|0.5s|1s]
  voices/part 1.m4a   audio từng part (tên chứa "part N", đuôi m4a/mp3/wav...)
  pics/               ảnh từng cảnh: p01_s01.jpg/png/webp (tự tạo hoặc tự bỏ vào)
  prompts.json        (tự sinh) prompt ảnh cho từng cảnh — sửa thoải mái
  output/plan.json    (tự sinh) timing từng cảnh
  output/video.mp4    video cuối
```

## CLI

```bash
python vidgen.py plan   "monk fruit"     # tách cảnh + căn thời gian theo khoảng lặng trong audio
# (tuỳ chọn) sửa prompts.json cho ảnh đẹp hơn
python vidgen.py images "monk fruit"     # tạo ảnh còn thiếu trong pics/
python vidgen.py render "monk fruit" --titles
# hoặc tất cả 1 lần:
python vidgen.py all "monk fruit" --titles
```

### Cách chia cảnh
- Mỗi `[pause 1s]` = 1 cảnh mới (1 ảnh). Thời điểm đổi ảnh được dò từ khoảng lặng thật trong audio, crossfade rơi đúng vào lúc ngừng nói.
- Cảnh > 16s được tách thêm tại pause nhỏ hơn hoặc khoảng lặng ở cuối câu; cảnh < 3.5s gộp vào cảnh sau.

### Ảnh
- `--provider openai` (cần `OPENAI_API_KEY`) · `placeholder` (nền màu + chữ, để test). Tìm ảnh / AI web dùng GUI.
- Không thích ảnh nào: xoá file đó trong `pics/` (hoặc thay bằng ảnh của bạn cùng tên), sửa prompt, chạy lại `images`.
- `--force` tạo lại toàn bộ.

### Hiệu ứng / tuỳ chọn render
| Tuỳ chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--zoom` | 1.15 | Mức zoom Ken Burns (zoom in/out, pan trái/phải/lên luân phiên) |
| `--xfade` | 0.8 | Thời lượng crossfade giữa cảnh |
| `--transition` | fade | Kiểu chuyển cảnh ffmpeg xfade (`fade`, `dissolve`, `smoothleft`…) hoặc `random_soft` / `random_all` |
| `--effects` | cycle | Hiệu ứng trong cảnh: `cycle`, `random`, hoặc 1 hiệu ứng cố định (`zoom_in`, `pan_left`…) |
| `--seed` | 1 | Đổi seed = bộ hiệu ứng ngẫu nhiên khác |
| `--force` | tắt | Render lại mọi part kể cả không đổi |
| `--titles` | tắt | Hiện "Part N. Tiêu đề" 4s đầu mỗi part |
| `--gap` | 0.5 | Khoảng nghỉ cuối mỗi part (fade đen) |
| `--parts 3 5` | tất cả | Chỉ render lại part 3 và 5 (rồi ghép lại toàn bộ) |
| `--width/--height/--fps` | 1920/1080/30 | Kích thước video |
| `--preset/--crf` | medium/20 | Chất lượng encode (`veryfast` để render nhanh khi test) |
