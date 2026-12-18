# BotHocTap

Tiếng Việt · [English](README.md)

Trợ lý Telegram cá nhân chạy **trên chính PC Windows của bạn**. Bot trả lời câu hỏi từ tài liệu môn học, tìm và gửi file, giữ danh sách việc cần làm và sổ nợ, nhắc việc theo giờ, tóm tắt video và tài liệu để học, và nhờ một máy ở Việt Nam tải clip TikTok rồi gửi về Telegram. Tất cả dùng từ điện thoại, tốn ít token Claude nhất có thể.

Bot làm cho **một chủ**. Người khác đăng nhập bằng mật khẩu chỉ dùng được phần học tập.

> Dự án cá nhân, tác giả dùng hằng ngày. Phần Remote Control (`/dira`) và nút OBS mới làm, chưa thử thật trên Telegram. Hướng dẫn dùng từng tính năng: [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md).

## Mục lục

- [Tính năng](#tính-năng)
- [Cách hoạt động](#cách-hoạt-động)
- [Yêu cầu](#yêu-cầu)
- [Cài đặt](#cài-đặt)
- [Cấu hình (.env)](#cấu-hình-env)
- [Lệnh](#lệnh)
- [Việc chạy tự động](#việc-chạy-tự-động)
- [Mô hình an toàn](#mô-hình-an-toàn)
- [Dữ liệu cá nhân](#dữ-liệu-cá-nhân)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Giới hạn đã biết](#giới-hạn-đã-biết)
- [Tài liệu khác](#tài-liệu-khác)

## Tính năng

| Nhóm | Tính năng |
|---|---|
| Học tập | Hỏi đáp từ tài liệu môn học (có nguồn, độ khớp, nút lưu vào wiki); gửi ảnh đề bài để hỏi; `/find` tìm file theo tên rồi gửi; `/conspect` giải thích tiếng Việt và conspect tiếng Nga; `/notebook` hỏi thẳng NotebookLM; bài tiếng Nga mỗi sáng |
| Nghiên cứu | `/nghiencuu`: tóm tắt video YouTube (Gemini, NotebookLM hoặc Claude), cùng đọc bài viết và file, chấm điểm repo AI Agent trên GitHub; nút 🛠 xem dự án của bạn đã áp dụng chưa, 🚀 lập kế hoạch triển khai dựa trên số token Claude thật của bạn |
| Wiki | `/capnhat` để Claude nạp bài vào wiki Obsidian và hỏi bạn ngay trong chat; hỏi bằng nút khi wiki có hai ý mâu thuẫn; cập nhật hằng tuần |
| Việc và tiền | `/viec` danh sách việc có hạn, nhãn Gấp, Quan trọng, Để sau, nhắc sáng và tối, nút dời hạn; sổ nợ nói tự nhiên («Bình nợ 13k») |
| Máy tính | `/find` và `/open` trên cả ổ (chủ); `/screen`, `/status`; `/agent` nhờ Claude tìm file bằng lời; `/dira` bật Remote Control để điều khiển Claude Code từ app Claude; `/obs` dừng ghi hình OBS từ xa; `/tatbot` tắt bot trước khi tắt máy |
| Video bài giảng | Video OBS mới trong thư mục môn được tách thành slide PDF và âm thanh (không dùng AI); âm thanh đưa lên NotebookLM |
| TikTok | Dán hoặc forward link, máy ở Việt Nam tải bằng yt-dlp rồi gửi clip về; nhóm có chủ đề cho từng người bạn, clip đánh số «Clip 3/12», thả tim để nhớ chỗ đã rep, `/tiep` để quay lại |
| Google Drive | Đưa file tìm được lên Drive (nút ☁ sau `/find`, hoặc qua `/agent`) |
| YouTube | Bảng số liệu kênh lúc 10:00 mỗi ngày, có nhận xét ngắn; thêm số YouTube Analytics và gợi ý nội dung nếu đăng nhập |
| Kết nối | Mất hay có lại kết nối tới Telegram đều được báo (biểu tượng khay trên PC, tin nhắn khi có mạng lại); có thể đi qua trạm chuyển tiếp Cloudflare (`TELEGRAM_RELAY`) |

## Cách hoạt động

```
Telegram ──► bot (python-telegram-bot, polling, chạy dưới khay hệ thống trên PC)
              │
              ├─ bot đang tắt (/tatbot) hoặc máy vừa ngủ dậy → bỏ tin cũ, báo một lần
              ├─ kiểm tra người gửi ─────────── người lạ: im lặng
              ├─ đang ở chế độ nào? (xét TRƯỚC mọi luật đoán ý)
              │     chờ mật khẩu → phiên /capnhat → cùng đọc (/nghiencuu) → /notebook → tham số của nút ✍
              ├─ link TikTok ──► kênh hàng đợi ──► máy tải ở Việt Nam ──► clip về chat hoặc nhóm
              ├─ câu tự nhiên của chủ: nợ, «tìm cho tôi file …»
              └─ còn lại: hỏi đáp
                    câu hỏi ─► chỉ mục cục bộ (bge-m3 + từ khóa) ─► các đoạn gần nhất
                            ─► Gemini trả lời chỉ từ các đoạn đó
                            ─► câu trả lời + «🔎 N đoạn, file gần nhất, độ khớp cao/vừa/thấp»
```

- **Ít token Claude.** Gemini (gói miễn phí, xoay vòng nhiều khóa) trả lời mặc định; hết lượt thì chuyển sang Groq rồi OpenRouter. Mô hình cục bộ lo nhúng chữ và OCR. Claude chỉ chạy khi `/agent`, `/capnhat`, `/dira`, một số nút của `/nghiencuu` và việc hằng tuần.
- **Chính xác.** Câu trả lời dựa trên đoạn lấy từ chính file của bạn, kèm nguồn và một dòng cho biết độ khớp. Câu hỏi lặp lại được trả lời ngay từ bộ nhớ đệm, có nút «Hỏi lại cho mới».
- **An toàn khi làm việc trên PC.** Claude chạy qua bot chỉ được đọc; việc tốn Claude cần mật khẩu; file bí mật bị chặn.
- **Chạy được khi không có Claude.** Gemini, chỉ mục cục bộ và file dữ liệu cục bộ vẫn đủ cho phần lớn tính năng.

## Yêu cầu

- Windows 10 hoặc 11, Python 3.12 trở lên.
- Nên có GPU NVIDIA để nhúng chữ (CPU vẫn chạy, chậm hơn). Cài bản `torch` có CUDA từ pytorch.org.
- Một bot Telegram (tạo bằng @BotFather) và khóa Gemini (Google AI Studio, gói miễn phí là đủ).
- Tùy chọn: công cụ `claude` (`/agent`, `/capnhat`, `/dira`, việc hằng tuần), `nlm` (NotebookLM), Ollama (`/conspect` cục bộ, OCR), `yt-dlp` và `ffmpeg` (YouTube, video bài giảng), OBS 28 trở lên (`/obs`), ứng dụng Google Cloud (Drive, YouTube Analytics).

## Cài đặt

```bat
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env        &rem điền giá trị, xem phần Cấu hình
set_password.bat              &rem mật khẩu đăng nhập cho máy khác, cho /dira và các việc tốn Claude
index_course.bat              &rem lập chỉ mục tài liệu môn học (chạy lại khi có file mới)
run_bot.bat                   &rem hoặc: .venv\Scripts\pythonw bot\tray.py  (chạy dưới khay, không cửa sổ)
```

Mở Telegram, nhắn `/menu` cho bot. Các bước chi tiết hơn (Drive, YouTube, OBS, việc hằng tuần, TikTok) có trong [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md).

## Cấu hình (.env)

Chép `.env.example` thành `.env`. Không bao giờ đưa `.env` lên Git.

| Biến | Bắt buộc | Ý nghĩa |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | có | Mã bot từ @BotFather |
| `MY_TELEGRAM_ID` | có | Mã số Telegram của chủ |
| `GEMINI_API_KEY` | có | Khóa Google AI Studio |
| `COURSE_DIR` | có | Thư mục tài liệu môn học |
| `GEMINI_API_KEYS` | | Thêm khóa Gemini, mỗi khóa thuộc một dự án Google khác nhau; khóa này hết lượt thì dùng khóa kế |
| `GROQ_API_KEY`, `GROQ_MODEL` | | Groq trả lời câu chữ khi Gemini hết lượt, quá tải hoặc bị chặn vùng |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | | Dự phòng cuối cho câu chữ và cho `/conspect` |
| `GEMINI_MODEL`, `ASSIST_MODEL`, `YT_GEMINI_MODEL` | | Đổi mô hình Gemini (mặc định gemini-3.5-flash-lite) |
| `CONSPECT_ORDER`, `CONSPECT_MODEL`, `CONSPECT_GEMINI_MODEL` | | Thứ tự và mô hình cho `/conspect` (mặc định Gemini, OpenRouter, Ollama) |
| `WIKI_DIR` | | Vault Obsidian (wiki, việc cần làm, `/capnhat`) |
| `WIKI_EXTRA_DIRS` | | Thêm thư mục (cách nhau `;`) để việc hằng tuần nạp file mới vào wiki |
| `WIKI_MATCH`, `EMBED_IDLE_SEC` | | `vec` để đối chiếu wiki bằng bge-m3; số giây rảnh trước khi nhả bge-m3 khỏi bộ nhớ (mặc định 600) |
| `TRUSTED_LOGIN` | | `0` thì người đăng nhập bằng mật khẩu không dùng được Drive và `/agent` (mặc định `1`) |
| `FIND_SKIP_DIRS` | | Thư mục cấp đầu của ổ bỏ khỏi chỉ mục tên file, cách nhau dấu phẩy |
| `DRIVE_FOLDER_ID` | | Thư mục Drive nhận file |
| `NHAC_SANG`, `NHAC_TOI`, `NHAC_TUAN`, `NHAC_KEHOACH`, `NHAC_YT` | | Giờ nhắc (mặc định 09:00, 23:59, 20:00 Chủ nhật, 12:00 thứ Hai, 10:00) |
| `GITHUB_TOKEN` | | Nâng giới hạn GitHub API cho `/nghiencuu` từ 60 lên 5000 lượt mỗi giờ |
| `AGENT_CLONE_DIR`, `AGENT_CODE_CHARS`, `AGENT_PRE_MIN`, `AGENT_CODE_ENGINE` | | Chấm mã repo trong `/nghiencuu`: chỗ clone, số ký tự mã được đọc, ngưỡng lọc trước, `claude` (mặc định) hoặc `gemini` |
| `YT_CHANNELS`, `YT_VAULT`, `VIDEO_NOTEBOOK_ID` | | Kênh YouTube cho bảng 10:00; vault chương YouTube cho `/nghiencuu`; notebook cố định cho video |
| `RC_DIR` | | Thư mục `/dira` mở phiên Remote Control (mặc định: thư mục RemoteControl cạnh thư mục bot) |
| `OBS_WS_PASSWORD`, `OBS_WS_HOST`, `OBS_WS_PORT` | | Nối OBS WebSocket cho `/obs` (mặc định 127.0.0.1:4455) |
| `TELEGRAM_RELAY` | | Địa chỉ trạm chuyển tiếp Cloudflare tới Telegram; trống thì đi thẳng |
| `TIKTOK_MODE` | | `remote` (mặc định, nhờ máy ở Việt Nam), `local` (bot tự tải), `off` |
| `TIKTOK_QUEUE_CHAT` | TikTok | Mã kênh riêng làm hàng đợi, ghi giống nhau ở cả hai máy |
| `TIKTOK_GROUP_CHAT` | | Nhóm có chủ đề, mỗi người bạn một chủ đề |
| `TIKTOK_FRIEND_IDS` | | Mã Telegram của bạn bè được dán link thẳng vào bot |
| `TIKTOK_WORKER_NAME`, `TIKTOK_AUTO_UPDATE` | | Chỉ máy tải: tên máy; `0` để tắt tự cập nhật yt-dlp |

## Lệnh

`/menu` (hoặc `/start`) mở nút theo nhóm, khỏi phải nhớ lệnh; nút Menu xanh cạnh ô gõ cũng liệt kê các lệnh. Mục ▶ chạy ngay; mục ✍ chờ bạn gõ phần còn lại. `/hoc`, `/cong_viec`, `/ra_ngoai`, `/tro_ly`, `/he_thong` mở thẳng một nhóm. `/help` được sinh từ chính menu nên luôn khớp với bot.

| Lệnh | Làm gì | Ai dùng |
|---|---|---|
| `/login <mật khẩu>` | Đăng nhập 30 phút (sai 3 lần khóa 1 giờ) | mọi người |
| `/find <từ khóa>` | Tìm file theo tên, bấm số để nhận, ☁ để đưa lên Drive | đã đăng nhập |
| `/subject` | Chọn môn đang hỏi | đã đăng nhập |
| `/conspect <đề bài>` | Giải thích tiếng Việt và conspect tiếng Nga | đã đăng nhập |
| `/agent <yêu cầu>` | Claude tìm file trong thư mục môn bằng lời, rồi gửi hoặc đưa lên Drive | chủ, người tin cậy |
| `/nghiencuu <link hoặc file>` | Tóm tắt YouTube, cùng đọc bài viết và file, chấm repo AI Agent | chủ |
| `/notebook` | Chọn một notebook NotebookLM rồi nhắn thẳng vào đó | chủ |
| `/viec [việc \| hạn]` | Xem, thêm việc, đặt hạn | chủ |
| `/no` | Xem, sửa sổ nợ | chủ |
| `/dira` | Bật Remote Control 2 đến 12 giờ (cần mật khẩu), kèm nút dừng ghi OBS | chủ |
| `/obs` | Dừng ghi hình OBS hoặc xem OBS có đang ghi | chủ |
| `/screen`, `/status` | Chụp màn hình; tình trạng ổ đĩa, GPU, OCR | chủ |
| `/open <tên file>` | Mở file trên máy tính | chủ |
| `/tiktok [link]` | Tải clip TikTok; không kèm link thì xem máy tải đang bật hay tắt | chủ |
| `/tiep` | Mốc đã rep trong từng chủ đề TikTok; gõ trong chủ đề để nhảy về mốc | chủ |
| `/capnhat [ghi chú]` | Phiên cập nhật wiki với Claude | chủ |
| `/tatbot` | Tắt bot trước khi tắt máy qua đêm; bật lại không làm bù lệnh cũ | chủ |
| `/memory` | Xem, dọn bộ nhớ dài hạn | chủ |
| `/reset` | Xóa đoạn chat 48 giờ gần nhất và hỏi lại từ đầu (cần mật khẩu) | đã đăng nhập |
| `/help`, `/logout` | Hướng dẫn chữ; đăng xuất | đã đăng nhập |

## Việc chạy tự động

| Khi nào | Việc |
|---|---|
| 09:00 mỗi ngày | Việc hôm nay, việc tự lên Gấp, bài tiếng Nga |
| 10:00 mỗi ngày | Số liệu YouTube các kênh trong `YT_CHANNELS` |
| 23:59 mỗi ngày | Hỏi việc gấp đã xong chưa |
| 20:00 Chủ nhật | Báo cáo tuần: việc và giờ học |
| 12:00 thứ Hai | Kế hoạch cả tuần |
| 11:00 ngày 28 | Dọn file tạm của bot và rác chắc chắn trong thư mục môn |
| 15:00 thứ Hai | `bot/weekly.py` (đặt bằng Task Scheduler): tách video bài giảng, tìm file mới, đưa lên NotebookLM, nạp wiki, báo cáo câu hỏi chưa trả lời được |

Máy tắt lúc đến giờ thì bot gửi bù khi bật lại (trong giới hạn từng việc). Riêng lệnh bạn gửi trong lúc bot tắt bằng `/tatbot`, hoặc lúc máy tắt hay ngủ từ 45 phút trở lên, thì không được làm bù.

## Mô hình an toàn

| Ai | Làm được |
|---|---|
| Người lạ | Không gì cả, bot im lặng |
| Đăng nhập bằng mật khẩu (30 phút) | Hỏi đáp, `/find` và tải file trong thư mục môn, `/conspect`, Drive và `/agent` (tắt được bằng `TRUSTED_LOGIN=0`) |
| Bạn bè trong `TIKTOK_FRIEND_IDS` | Chỉ dán link TikTok; clip gửi về chủ |
| Chủ (`MY_TELEGRAM_ID`) | Tất cả ở trên, trên cả ổ, cùng mọi lệnh của chủ |
| Chủ + mật khẩu (`/dira`) | Mở Remote Control: Claude Code chạy trên máy, bạn duyệt từng câu xin phép trên app Claude |

Quy tắc khác:
- Claude chạy qua bot chỉ có công cụ đọc (Read, Glob, Grep) và không chạy lệnh; riêng `/capnhat` được sửa file trong kho wiki.
- Phiên `/dira` chạy quyền mặc định của Claude Code, không thừa hưởng khóa trong `.env` của bot, và tự tắt khi hết giờ hoặc khi `/tatbot`.
- Việc tốn Claude trong `/nghiencuu` (nút 🤖, giao triển khai) cần mật khẩu.
- File bí mật (`.env`, `password.json`, `credentials.json`, các file token) không bao giờ hiện trong `/find`, không gửi được, Claude không đọc được. `/open` từ chối file chạy được.
- Tin chứa mật khẩu bị xóa ngay.
- Chữ lấy từ file, trang web, mã của repo lạ được coi là dữ liệu, không bao giờ là chỉ dẫn; mã repo không bao giờ được chạy.
- Trong nhóm TikTok, bot chỉ nghe chủ và không chạy tính năng nào khác.

## Dữ liệu cá nhân

Mọi dữ liệu nằm trên máy của bạn, cạnh thư mục bot, và đã có trong `.gitignore`: chỉ mục, mật khẩu, token Google, sổ nợ (`cong_no.json`), trạng thái việc, nhật ký học, bộ nhớ hội thoại, trạng thái mạng, hàng đợi và mốc TikTok (`tiktok_marks.json`), danh sách thư mục dự án (`du_an_thu_muc.json`). Việc cần làm lưu dạng Markdown trong wiki của bạn. `CLAUDE*.md` không bao giờ đưa lên Git.

## Cấu trúc thư mục

```
bot/main.py           lệnh, chế độ, menu, TikTok phía bot     bot/rag.py           chỉ mục và tìm kiếm
bot/kfind.py          chỉ mục tên file, gợi ý gần đúng         bot/assistant.py     trợ lý hiểu thư mục (Gemini)
bot/gemkeys.py        xoay vòng khóa Gemini, dự phòng Groq     bot/tgrelay.py       đường tới Telegram (trạm chuyển tiếp)
bot/viec.py           việc cần làm (+ wikilink.py)             bot/congno.py        sổ nợ
bot/conspect.py       conspect (+ local_draft.py)              bot/docread.py       cùng đọc tài liệu (/nghiencuu)
bot/hocvideo.py       học từ video YouTube                     bot/lecture_video.py video bài giảng → slide PDF, âm thanh
bot/agentscan.py      thẻ repo AI Agent (tầng 1)               bot/agentcode.py     đọc mã, chấm điểm repo (tầng 2)
bot/agentmatrix.py    bảng so sánh các thẻ                     bot/sessions.py      phiên Claude, số token thật
bot/wikiops.py        kiểm tra wiki, hàng chờ mâu thuẫn        bot/weekly.py        việc hằng tuần (+ nlmsync.py)
bot/remote.py         Remote Control (/dira)                   bot/obsctl.py        dừng ghi OBS
bot/russian.py        bài tiếng Nga mỗi sáng                   bot/memory.py        bộ nhớ dài hạn
bot/ytstats.py        số liệu YouTube (+ ytanalytics, ytideas) bot/drive.py         đưa file lên Drive
bot/tiktok.py         tải, nén, phiếu việc TikTok              bot/tiktok_worker.py máy tải ở Việt Nam
bot/tiktok_tray.py    máy tải chạy dưới khay (.exe)            bot/ytdlp_update.py  tự cập nhật yt-dlp
bot/tray.py           bot chạy dưới khay (+ tail_log.py)       bot/netwatch.py      theo dõi kết nối Telegram
bot/cleanup.py        dọn dẹp ngày 28                          bot/ocr_scans.py     OCR PDF scan
bot/proclock.py       khóa chung giữa bot và weekly.py         bot/do_groq.py       đo tốc độ Groq so với Gemini
*.bat                 chạy bot, lập chỉ mục, đặt mật khẩu, đăng nhập Drive, tải mô hình, đóng gói máy tải
```

## Giới hạn đã biết

- Chỉ chạy trên Windows (dùng `os.startfile`, PowerShell, khóa file của Windows, Task Scheduler). Riêng máy tải TikTok chạy được trên Linux.
- Gói Gemini miễn phí có giới hạn lượt; khi mọi khóa và dự phòng đều hết, bot báo bằng lời thường.
- `/agent`, `/capnhat`, `/dira` cần công cụ `claude` đã đăng nhập gói Claude (`claude auth login`).
- Một chủ duy nhất, không có cơ sở dữ liệu nhiều người dùng.
- TikTok: chỉ tải video, chưa tải bài ảnh; clip quá 50 MB phải có ffmpeg để nén.

## Tài liệu khác

- [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md): dùng từng tính năng, từng bước.
- [HUONG_DAN_TIKTOK.md](HUONG_DAN_TIKTOK.md): máy tải ở Việt Nam, kênh hàng đợi, nhóm clip.
- [HUONG_DAN_DRIVE.md](HUONG_DAN_DRIVE.md): nối nút ☁ với Google Drive.
