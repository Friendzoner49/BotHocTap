# Hướng dẫn sử dụng BotHocTap

Tài liệu này đi từ lúc cài xong tới cách dùng từng tính năng. Phần giới thiệu và cấu hình đầy đủ nằm trong [README.vi.md](README.vi.md).

## Mục lục

1. [Bắt đầu](#1-bắt-đầu)
2. [Menu và cách gõ lệnh](#2-menu-và-cách-gõ-lệnh)
3. [Hỏi đáp từ tài liệu](#3-hỏi-đáp-từ-tài-liệu)
4. [Tìm, gửi và mở file](#4-tìm-gửi-và-mở-file)
5. [Conspect](#5-conspect)
6. [Nghiên cứu và cùng đọc: /nghiencuu](#6-nghiên-cứu-và-cùng-đọc-nghiencuu)
7. [NotebookLM: /notebook](#7-notebooklm-notebook)
8. [Wiki: /capnhat](#8-wiki-capnhat)
9. [Việc cần làm: /viec](#9-việc-cần-làm-viec)
10. [Sổ nợ: /no](#10-sổ-nợ-no)
11. [Nhờ Claude tìm file: /agent](#11-nhờ-claude-tìm-file-agent)
12. [Khi ra ngoài: /dira và /obs](#12-khi-ra-ngoài-dira-và-obs)
13. [Máy tính: /screen, /status, /tatbot](#13-máy-tính-screen-status-tatbot)
14. [Clip TikTok](#14-clip-tiktok)
15. [Google Drive](#15-google-drive)
16. [Số liệu YouTube](#16-số-liệu-youtube)
17. [Tin nhắn tự động và việc hằng tuần](#17-tin-nhắn-tự-động-và-việc-hằng-tuần)
18. [Bộ nhớ, đăng xuất, xóa đoạn chat](#18-bộ-nhớ-đăng-xuất-xóa-đoạn-chat)
19. [Khi gặp lỗi](#19-khi-gặp-lỗi)

## 1. Bắt đầu

1. Làm xong phần **Cài đặt** trong README: có `.venv`, file `.env` đã điền 4 dòng bắt buộc, đã chạy `set_password.bat` và `index_course.bat`.
2. Bật bot:
   - `run_bot.bat`: cửa sổ đen, bot tự chạy lại sau 10 giây nếu dừng.
   - Hoặc chạy ngầm dưới khay: `.venv\Scripts\pythonw bot\tray.py`. Bấm vào biểu tượng để xem nhật ký. Muốn bot tự bật cùng Windows, đặt lối tắt tới lệnh này vào thư mục Startup (`Win + R`, gõ `shell:startup`).
3. Mở Telegram, nhắn `/menu` cho bot.

Khi bot mất kết nối tới Telegram (mạng hoặc VPN rớt), biểu tượng khay hiện thông báo và ghi «mất kết nối Telegram từ …» khi bạn rê chuột vào. Có lại kết nối thì bot nhắn cho bạn biết đã mất bao lâu. Ở nơi Telegram bị chặn, đặt `TELEGRAM_RELAY` để đi qua trạm chuyển tiếp Cloudflare.

**Chủ bot** là tài khoản có mã ở `MY_TELEGRAM_ID`, không cần đăng nhập. **Người khác** (hoặc chính bạn trên một tài khoản khác) gõ `/login <mật khẩu>`. Tin chứa mật khẩu bị xóa ngay. Đăng nhập tự hết sau 30 phút không dùng. Sai 3 lần thì bị khóa 1 giờ. Người lạ nhắn gì bot cũng im lặng.

## 2. Menu và cách gõ lệnh

- `/menu` hoặc `/start`: nút theo nhóm (Học tập, Việc và sổ nợ, Ra ngoài, Trợ lý và máy tính, Hệ thống). Mỗi người chỉ thấy lệnh mình được dùng.
- Nút **▶** chạy ngay. Nút **✍** cần thêm chữ: bấm rồi gõ phần còn lại, không phải gõ lại tên lệnh.
- `/hoc`, `/cong_viec`, `/ra_ngoai`, `/tro_ly`, `/he_thong` mở thẳng một nhóm.
- `/help`: hướng dẫn chữ, sinh từ chính menu.
- Khi đang ở một chế độ (notebook, cùng đọc, phiên `/capnhat`), mọi tin thường gửi thẳng vào chế độ đó. Bấm nút ⏹ để thoát.
- Nút của tính năng cũ đã bỏ (chế độ Claude, hóa đơn) chỉ hiện «Nút này thuộc tính năng đã bỏ».

## 3. Hỏi đáp từ tài liệu

- Cứ nhắn câu hỏi. Bot tìm trong chỉ mục tài liệu môn học (và wiki nếu có `WIKI_DIR`), rồi Gemini trả lời chỉ từ các đoạn tìm được.
- Cuối câu trả lời có dòng **🔎**: số đoạn dùng, file gần nhất và độ khớp cao, vừa hay thấp. Độ khớp thấp nghĩa là tài liệu có thể không có câu trả lời.
- `/subject`: chọn môn để chỉ tìm trong môn đó.
- Câu hỏi lặp lại được trả lời ngay từ bộ nhớ đệm. Bấm **🔄 Hỏi lại cho mới** nếu muốn trả lời lại.
- Chủ thấy thêm nút **📥 Thêm vào wiki**: hỏi đáp được lưu vào inbox của wiki, nạp ở lần cập nhật thứ Hai.
- Gemini hết lượt thì bot tự dùng khóa Gemini kế tiếp (`GEMINI_API_KEYS`), rồi Groq, rồi OpenRouter.
- Gửi **ảnh** (trang sách, đề bài) kèm câu hỏi ở chú thích: bot đọc ảnh rồi trả lời.
- Có file mới trong thư mục môn: chạy lại `index_course.bat` (chỉ làm file mới hoặc đã đổi), hoặc để việc hằng tuần tự làm.
- PDF dạng ảnh scan: chạy `.venv\Scripts\python bot\ocr_scans.py` (cần Ollama với mô hình qwen2.5vl, khoảng 18 giây một trang), rồi chạy lại `index_course.bat`.

## 4. Tìm, gửi và mở file

- `/find <từ khóa>`: tìm theo tên file, không phân biệt hoa thường và dấu («tu duy he thong» ra «tư duy hệ thống»). Không có kết quả đúng thì bot gợi ý tên gần giống.
- Bấm số trong kết quả để nhận file. File trên 50 MB Telegram không gửi được: bấm **☁** để đưa lên Google Drive (xem mục 15).
- Người đăng nhập thường chỉ thấy thư mục môn học. Chủ thấy cả ổ chứa bot, trừ thư mục ghi ở `FIND_SKIP_DIRS`.
- Chủ có thể nhắn tự nhiên, ví dụ «tìm cho tôi file slide tuần 3».
- `/open <tên file>` (chủ): mở file trên máy tính. File chạy được (.exe, .bat, .ps1, .lnk…) bị từ chối.
- Nút **Gần đây** cho `/find` và `/open` mở lại những file vừa dùng.
- File bí mật (`.env`, `password.json`, token) không bao giờ hiện.

## 5. Conspect

- `/conspect <đề bài>`: bot giải thích bằng tiếng Việt và viết conspect tiếng Nga.
- Nguồn lấy từ file đính kèm, hoặc các mục sách nêu trong đề (ví dụ «8.6, 8.7»), hoặc đoạn tìm được trong tài liệu.
- Gửi file (PDF, DOCX, PPTX, TXT, MD, tối đa 20 MB) kèm đề bài ở chú thích cũng được.
- Mô hình chạy theo thứ tự trong `CONSPECT_ORDER` (mặc định Gemini, OpenRouter, rồi Ollama trên máy). Tải mô hình Ollama bằng `tai_gemma.bat`.

## 6. Nghiên cứu và cùng đọc: /nghiencuu

Chỉ chủ dùng.

- `/nghiencuu <link YouTube>`: bot lấy thông tin và phụ đề, đề xuất tóm tắt bằng Gemini, NotebookLM hay Claude kèm lý do. Bản tóm tắt có ý chính, mục **💎 điểm độc, lạ** và điểm mới so với wiki.
- `/nghiencuu <link bài viết>` hoặc gửi file kèm chú thích `/nghiencuu`: vào chế độ **cùng đọc**. Bot hỏi từ khóa rồi giải thích kèm ví dụ; nút **📋 Phân tích** cho bản phân tích cả tài liệu. Mọi tin sau đó là câu hỏi về tài liệu, tới khi bấm ⏹.
- Gõ thêm câu hỏi cạnh link thì bot trả lời luôn.
- `/nghiencuu <link GitHub>`: tạo thẻ đánh giá nháp một hệ thống AI Agent trong `wiki/agent/` (chỉ đọc thông tin công khai và README, không chạy mã của họ).
  - **🆓** đọc mã repo và chấm 12 chiều, 1 đến 4 phút. Mặc định Claude đọc (`AGENT_CODE_ENGINE=claude`); đặt `AGENT_CODE_ENGINE=gemini` để dùng AI miễn phí.
  - **🤖** Claude soát và gộp thẻ, cần mật khẩu.
  - Đặt `GITHUB_TOKEN` nếu hay bị giới hạn lượt gọi GitHub.
- Nội dung về AI (thẻ repo hoặc video, bài viết nói về AI) có nút **🛠 Đã áp dụng chưa?**: đối chiếu từng ý với các dự án của bạn trong wiki. Tiếp theo là **🚀 Triển khai**: bot lập kế hoạch theo số token Claude thật bạn đã dùng, có thể thử trước bằng nút ✍. Kế hoạch lớn được ghi thành file `raw/inbox/trienkhai-*.md` trong wiki.
- Muốn bot biết dự án nào nằm ở thư mục nào trên máy: chép `du_an_thu_muc.example.json` thành `du_an_thu_muc.json` rồi điền tên dự án trong wiki và đường dẫn thư mục.

## 7. NotebookLM: /notebook

- Cần công cụ `nlm` trên máy và đã chạy `nlm login`.
- `/notebook`: chọn một notebook. Sau đó mọi tin thường được gửi nguyên văn vào notebook đó, nên bạn đối chiếu được với giao diện web.
- Nút dưới khung chat: xem nguồn của notebook, **➕ Thêm file** (gõ tên file trên máy hoặc gửi file từ điện thoại), thoát chế độ.
- Việc hằng tuần tự đưa file mới của từng môn lên notebook ghi trong `notebook_mon.json` (chỉ thêm, không xóa).

## 8. Wiki: /capnhat

Cần `WIKI_DIR` (vault Obsidian) và công cụ `claude`.

- `/capnhat`: mở một phiên. Claude nạp bài trong inbox của wiki, kiểm tra wiki sau mỗi 10 nguồn, hỏi bạn ngay trong chat và nhớ câu trả lời. Nhắn **Xong** (hoặc bấm nút) để lưu và lập lại chỉ mục.
- `/capnhat <nội dung>`: lưu nhanh một ghi chú.
- Khi Claude thấy hai ý mâu thuẫn trong wiki, bot hỏi bằng nút để bạn chọn, rồi tự sửa.
- Câu trả lời từ AI web (ChatGPT, Gemini…) muốn đưa vào wiki: lưu thành file trong `raw/ai-web/` của wiki. Phiên `/capnhat` hoặc việc hằng tuần chuyển chúng vào inbox với nhãn «AI, chưa kiểm chứng» rồi nạp.

## 9. Việc cần làm: /viec

Chỉ chủ dùng. Danh sách lưu trong một file Markdown trong wiki, sửa tay bằng Obsidian cũng được.

- `/viec`: xem việc hôm nay. Bấm ô ☑ để tích xong, ✏ để sửa.
- Thêm việc, viết tự nhiên:
  - `/viec nộp lab 5 thứ sáu tuần sau`: có hạn. Còn 2 ngày trở xuống vào **Gấp**, xa hơn vào **Quan trọng** và tự lên Gấp khi gần hạn.
  - `/viec gọi thầy | thứ bảy tuần tới`: dùng dấu `|` để tách hạn.
  - `/viec dọn wiki`: không hạn, vào **Để sau**, một tuần sau bot hỏi lại.
- Hạn hiểu được: 7/11, mai, mốt, thứ sáu, thứ bảy tuần sau, chủ nhật, mùng 10, 2 tuần nữa, cuối tuần…
- `/viec hạn 5 | thứ sáu tuần sau`: đặt hoặc đổi hạn việc số 5.
- `/viec tuần`: xem báo cáo 7 ngày.
- Việc còn 1 ngày trở xuống có nút **⏩** để dời hạn thêm 3 ngày, trong danh sách và trong tin hỏi buổi tối.
- Dán cả đề bài dài, hoặc gửi ảnh hay file kèm chú thích `/viec`: Gemini rút các việc và hạn, bạn bấm **Thêm**.
- Có `wikilink_mon.json` (chép từ `wikilink_mon.example.json`) thì việc được tự gắn liên kết tới trang wiki của môn.

## 10. Sổ nợ: /no

Chỉ chủ dùng. Lưu trong `cong_no.json` trên máy, không ghi vào wiki hay Git.

- Nhắn tự nhiên:
  - «Bình nợ 13k»: Bình nợ bạn 13.000.
  - «nợ Bình 13k» hoặc «tôi nợ Bình 13k»: bạn nợ Bình.
  - «Bình trả 5k»: trừ nợ.
- `/no`: xem sổ. Bấm tên để sửa số tiền, hạn, ghi chú, đổi tiền tệ (VND, USD, RUB), hoặc tạo việc trả nợ.

## 11. Nhờ Claude tìm file: /agent

Cần công cụ `claude` đã đăng nhập. Chủ dùng được; người đăng nhập bằng mật khẩu cũng dùng được khi `TRUSTED_LOGIN=1`.

- `/agent <yêu cầu bằng lời>`, ví dụ `/agent file nào nói về trigger trong lab 6, gửi cho tôi` hoặc `/agent tìm video img 2308 rồi đưa lên Drive`.
- Claude chỉ được đọc và tìm trong thư mục môn học, không sửa file, không chạy lệnh.
- Claude chọn tối đa 3 file để gửi hoặc đưa lên Drive. Bot kiểm tra lại từng đường dẫn trước khi làm; file ngoài phạm vi được phép bị bỏ qua.
- File trên 50 MB không gửi qua Telegram được: nhờ `/agent … đưa lên Drive`.

## 12. Khi ra ngoài: /dira và /obs

Chỉ chủ dùng. Hai tính năng này mới, chưa thử thật trên Telegram.

- **Chuẩn bị một lần:** trên máy cài công cụ `claude` và chạy `claude auth login` bằng tài khoản gói Claude của bạn.
- `/dira`: chọn 2, 4, 8 hoặc 12 giờ, rồi gõ mật khẩu (tin chứa mật khẩu bị xóa). Bot mở một phiên Claude Code Remote Control trên máy, trong thư mục `RC_DIR` (mặc định thư mục RemoteControl cạnh thư mục bot), và gửi link. Mở app Claude trên điện thoại để điều khiển phiên đó; Claude xin phép gì thì bạn duyệt ngay trên app.
- Phiên dùng chung hạn mức gói Claude của bạn, chạy quyền mặc định của Claude Code và không dùng khóa trong `.env` của bot.
- Hết giờ bot tự tắt và nhắn «Hết giờ». Phiên tự dừng giữa chừng (Claude thoát, mạng rớt lâu) thì bot báo. Gõ `/dira` khi đang bật để xem link và nút tắt. `/tatbot` cũng tắt luôn phiên này.
- `/obs`: nút **⏹** dừng ghi hình OBS đúng cách, nút **🔴** xem OBS có đang ghi không. Nút này cũng có sẵn trong `/dira`.
- Cho `/obs`: trong OBS (28 trở lên) vào Công cụ, WebSocket Server Settings, bật máy chủ, đặt mật khẩu, rồi ghi `OBS_WS_PASSWORD` vào `.env` (đổi `OBS_WS_HOST`, `OBS_WS_PORT` nếu không dùng 127.0.0.1:4455).

## 13. Máy tính: /screen, /status, /tatbot

- `/screen`: chụp màn hình máy tính gửi về.
- `/status`: tình trạng kết nối Telegram, dung lượng ổ đĩa, GPU, OCR, chỉ mục.
- `/tatbot`: dùng trước khi tắt máy qua đêm. Bấm **⏻ Tắt**: bot ngừng nhận lệnh và nhắc việc, tắt luôn Remote Control. Bật máy lại thì bot tự bật và báo đã tắt bao lâu; bấm **▶ Bật lại** nếu muốn bật ngay.
- Lệnh gửi trong lúc bot tắt bằng `/tatbot`, hoặc lúc máy tắt hay ngủ từ 45 phút trở lên, **không được làm bù**. Bot chỉ báo một lần đã bỏ bao nhiêu tin.

## 14. Clip TikTok

Bot ở Nga không xem được TikTok, nên một máy ở Việt Nam tải hộ. Cách dựng hai máy, kênh hàng đợi và nhóm clip có trong [HUONG_DAN_TIKTOK.md](HUONG_DAN_TIKTOK.md). Khi đã dựng xong:

- **Trong chat riêng với bot:** dán hoặc forward tin có link TikTok (hoặc `/tiktok <link>`). Link trong chú thích ảnh, video, hay ẩn sau chữ đều được. Clip về đúng thứ tự gửi, trả lời vào chính tin chứa link. Một tin tối đa 5 link.
- **Forward cùng lúc vào Tin nhắn đã lưu và chat riêng với bot:** nếu đã có nhóm clip, bot thả 👌 rồi chuyển tin sang chủ đề của người gửi gốc (chưa có thì tạo), clip về trong chủ đề đó. Link bạn tự dán (không phải forward) thì clip về chat riêng.
- **Trong nhóm clip** (mỗi người bạn một chủ đề): forward link vào đúng chủ đề của người bạn đó. Bot thả 👀, rồi clip về ngay trong chủ đề, trả lời vào tin forward, dòng đầu ghi **«Clip 3/12»**.
- **Nhớ chỗ đã rep:** rep bạn tới clip nào thì **thả tim ❤** vào clip đó (hoặc trả lời clip đó). Thả tim nhiều clip thì clip thả sau cùng là mốc. Bot thả 👌 lên clip đang là mốc.
- **Tiếp tục lần sau:** gõ `/tiep` trong chủ đề để nhảy về mốc; gõ `/tiep` trong chat riêng để xem mốc của mọi chủ đề.
- **Dọn nhóm clip:** gõ `/reset` trong một chủ đề để xóa sạch chủ đề đó (bot tạo lại chủ đề trống cùng tên), hoặc trong mục Chung để xóa hết tin cả nhóm mà vẫn giữ các chủ đề. Bot hỏi lại bằng nút trước khi xóa. Chi tiết ở HUONG_DAN_TIKTOK.md, mục 4.1.
- `/tiktok` không kèm link: xem máy tải ở Việt Nam đang bật hay tắt, và dòng «Nhóm clip» cho biết nhóm đã cài đúng chưa.
- Khi bạn thêm bot vào nhóm, bot nhắn riêng mã nhóm để ghi vào `.env`. Lúc khởi động, nhóm còn thiếu gì (bot chưa là quản trị, chưa bật Chủ đề) thì bot nhắn danh sách cần sửa. Máy tải ở Việt Nam là bản cũ thì bot báo ngay trong chủ đề.
- Lỗi nào cũng có tin «❌ TikTok: …» kèm link (clip riêng tư, bài ảnh, quá 50 MB, máy tải tắt…).

## 15. Google Drive

- **Nút ☁ sau /find** (và dòng «đưa lên Drive» của `/agent`): làm một lần theo [HUONG_DAN_DRIVE.md](HUONG_DAN_DRIVE.md) (tạo `credentials.json`, chạy `dang_nhap_drive.bat`). File lên thư mục **BotHocTap** hoặc thư mục ghi ở `DRIVE_FOLDER_ID`. Khi bot báo «Cần đăng nhập Google lại», chạy lại `dang_nhap_drive.bat`.

## 16. Số liệu YouTube

- Ghi các kênh vào `YT_CHANNELS` (ví dụ `kenhA,kenhB`). Lúc 10:00 mỗi ngày bot gửi số người đăng ký, lượt xem từng video, mức tăng giảm và ba câu nhận xét. Phần này lấy số công khai bằng `yt-dlp`, không cần đăng nhập.
- Muốn có giờ xem và số người đăng ký ròng (YouTube Analytics): trong ứng dụng Google Cloud đã dùng cho Drive, bật **YouTube Analytics API** và **YouTube Data API v3**, rồi đăng nhập từng kênh một lần:

  ```bat
  .venv\Scripts\python -X utf8 bot\ytanalytics.py login <tên kênh>
  ```

  Chọn đúng kênh khi trình duyệt hỏi. Ứng dụng Google ở chế độ thử nghiệm thì đăng nhập hết hạn sau khoảng 7 ngày; bot sẽ nhắc. (Tin nhắc của bot ghi `dang_nhap_youtube.bat`, file này chưa có trong repo; dùng lệnh trên thay thế.)

## 17. Tin nhắn tự động và việc hằng tuần

| Khi nào | Bot gửi |
|---|---|
| 09:00 mỗi ngày | Việc hôm nay, việc vừa lên Gấp, bài tiếng Nga ngắn (thứ Tư, thứ Sáu lấy thuật ngữ từ bài giảng của bạn, Chủ nhật ôn tuần) |
| 10:00 mỗi ngày | Số liệu YouTube |
| 23:59 mỗi ngày | Hỏi từng việc gấp đã xong chưa |
| 20:00 Chủ nhật | Báo cáo tuần: việc và giờ học |
| 12:00 thứ Hai | Kế hoạch cả tuần |
| 11:00 ngày 28 | Báo cáo dọn file tạm và rác chắc chắn (không đụng tài liệu, wiki, chỉ mục, dữ liệu của bạn) |

Đổi giờ bằng `NHAC_SANG`, `NHAC_TOI`, `NHAC_TUAN`, `NHAC_KEHOACH`, `NHAC_YT` trong `.env`. Máy tắt lúc đến giờ thì bot gửi bù khi bật lại.

**Việc hằng tuần** (`bot/weekly.py`) không tự chạy theo bot; đặt bằng Task Scheduler, ví dụ thứ Hai 15:00. Mở Command Prompt trong thư mục bot rồi chạy:

```bat
schtasks /Create /SC WEEKLY /D MON /ST 15:00 /TN "BotHocTap-CapNhatTuan" /TR "\"%CD%\.venv\Scripts\python.exe\" -X utf8 \"%CD%\bot\weekly.py\""
```

Việc này lần lượt:

1. Tách video bài giảng OBS mới (tên kiểu `2026-12-15 09-00-00.mkv` trong thư mục môn) thành `slides\<ngày>\`, `pdfs\<ngày>.pdf` và `audio\<ngày>.m4a`, không dùng AI. Cần `ffmpeg`. Video gốc giữ nguyên.
2. Lập chỉ mục file mới, so với tuần trước.
3. Đưa file mới và âm thanh bài giảng lên notebook của từng môn (`notebook_mon.json`).
4. Chuyển file trong `raw/ai-web/` vào inbox, gọi Claude nạp wiki (gồm cả file mới trong `WIKI_EXTRA_DIRS`).
5. Ghi báo cáo vào `reports\` (có câu hỏi tài liệu chưa trả lời được) và nhắn Telegram.

## 18. Bộ nhớ, đăng xuất, xóa đoạn chat

- `/memory` (chủ): xem và dọn bộ nhớ dài hạn. Bot chỉ nhớ hội thoại của chủ, tự tóm tắt khi tới 10 MB, hỏi bạn ở 13 MB, ngừng ghi ở 15 MB.
- `/logout`: đăng xuất ngay.
- `/reset`: nhập mật khẩu để xóa toàn bộ đoạn chat 48 giờ gần nhất (tin của bạn và của bot) và bắt đầu hỏi lại từ đầu. Không nhập trong 2 phút thì tự hủy.

## 19. Khi gặp lỗi

| Thấy | Làm |
|---|---|
| Bot không trả lời gì | Xem bot có đang chạy (biểu tượng khay hoặc cửa sổ `run_bot.bat`), mạng hoặc VPN có thông không. Người lạ nhắn thì bot im lặng là đúng. |
| «Chưa có chỉ mục tài liệu» | Chạy `index_course.bat`. |
| Gemini báo giới hạn | Gói miễn phí hết lượt. Thêm khóa vào `GEMINI_API_KEYS` hoặc đặt `GROQ_API_KEY`, hoặc chờ sang ngày. |
| «Cần đăng nhập Google lại» | Chạy `dang_nhap_drive.bat`. |
| «Không lấy được danh sách notebook» | Chạy `nlm login` trên máy tính. |
| «Chưa cấu hình WIKI_DIR» | Thêm `WIKI_DIR` vào `.env`, bật lại bot. |
| `/dira` báo Claude chưa đăng nhập | Trên máy gõ `claude auth login`. |
| `/obs` báo không nối được | Bật OBS, bật WebSocket Server trong OBS, kiểm tra `OBS_WS_PASSWORD`. |
| Khay báo «mất kết nối Telegram» | Kiểm tra mạng, VPN, hoặc đặt `TELEGRAM_RELAY`. |
| Forward link vào nhóm clip mà bot không thả 👀 | Tin chưa tới bot ở Nga: bot chưa chạy code mới, chưa là quản trị nhóm, hoặc `TIKTOK_GROUP_CHAT` sai. Nhắn `/tiktok` trong chat riêng để xem dòng «Nhóm clip». Danh sách kiểm tra đầy đủ ở [HUONG_DAN_TIKTOK.md](HUONG_DAN_TIKTOK.md). |
| TikTok báo «máy tải … có vẻ đang tắt» | Nhờ bạn ở Việt Nam bật máy. Link vẫn chờ trong hàng đợi, máy bật lại thì clip tự về. Các lỗi TikTok khác: bảng lỗi trong [HUONG_DAN_TIKTOK.md](HUONG_DAN_TIKTOK.md). |

Sửa `.env` xong luôn phải bật lại bot.
