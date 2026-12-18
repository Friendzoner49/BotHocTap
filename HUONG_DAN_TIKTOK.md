# Tải clip TikTok qua máy ở Việt Nam

Kết quả: bạn (hoặc bạn bè được cho phép) dán link TikTok vào bot. Bot ở Nga nhờ một máy ở Việt Nam tải clip, khoảng vài giây đến nửa phút sau video về ngay trong chat Telegram, xem được ở Nga mà không cần VPN. Clip TikTok không lưu lên Drive.

## Cách hai máy làm việc với nhau

```
Bạn dán link ──► bot ở Nga (vẫn là bot cũ, vẫn nhận mọi tin như trước)
                   │ đăng một «phiếu việc» vào kênh Telegram riêng tư rồi ghim
                   ▼
           kênh hàng đợi (chỉ bạn và bot)
                   ▲ vài giây đọc tin ghim một lần
                   │
             máy ở Việt Nam ── tải bằng yt-dlp ── nén nếu quá 50 MB ──► gửi video thẳng cho bạn ──► xóa phiếu
```

- Chỉ bot ở Nga nhận tin Telegram. Hai máy cùng nhận tin bằng một bot sẽ tranh nhau và báo lỗi, nên máy ở Việt Nam chỉ đọc tin ghim trong kênh và gửi video.
- Clip về **đúng thứ tự** bạn gửi hoặc forward link (cũ trước, mới sau), kể cả khi forward hàng loạt. Mỗi clip trả lời vào chính tin chứa link, nên bấm vào phần trích là nhảy về tin đó.
- Không cần mở cổng mạng, không cần IP riêng, không cần dịch vụ nào khác ngoài Telegram.
- Máy ở Việt Nam ghi «nhịp tim» vào mô tả kênh mỗi phút. Nếu máy đó đang tắt, bot ở Nga báo ngay, và link vẫn nằm chờ trong kênh: máy bật lên là tự tải.
- Bot gửi được file tới 50 MB. Clip lớn hơn được nén lại trước khi gửi (cần ffmpeg ở máy Việt Nam).
- Video tải bản không có logo TikTok, ưu tiên mã H.264 để xem mượt trên cả iPhone.

Máy ở Việt Nam có thể là máy của bạn bè (miễn phí, nhưng phải bật thì mới tải) hoặc máy chủ thuê ở Việt Nam/Singapore (khoảng 3 đến 5 USD một tháng, chạy cả ngày).

> Lưu ý an toàn: máy tải cần mã bot (TELEGRAM_BOT_TOKEN). Ai có mã này có thể điều khiển bot. Chỉ đặt ở máy bạn tin tưởng; nếu nghi bị lộ, vào @BotFather → /revoke để đổi mã, rồi sửa .env ở cả hai máy.

## Phần 1. Tạo kênh hàng đợi (làm trên điện thoại, 3 phút)

1. Telegram → bút chì (tin mới) → **Kênh mới** (New Channel). Đặt tên, ví dụ `BotHocTap hàng đợi`. Chọn **Riêng tư** (Private).
2. Mở kênh → bấm tên kênh → **Quản trị viên** (Administrators) → **Thêm quản trị viên** → tìm tên bot của bạn → bật các quyền:
   - Đăng tin (Post messages)
   - Sửa tin của người khác (Edit messages of others), cần để ghim
   - Xóa tin của người khác (Delete messages of others)
   - Đổi thông tin kênh (Change channel info), cần cho nhịp tim
3. Đăng một tin bất kỳ vào kênh, ví dụ `xin chào`. Bot ở Nga (đang chạy) sẽ nhắn riêng cho bạn: «mã kênh là -100…» kèm dòng `TIKTOK_QUEUE_CHAT=-100…`. Xóa tin `xin chào` đi.
4. Tắt thông báo của kênh cho đỡ phiền. Đừng ghim tin nào khác trong kênh này.

## Phần 2. Máy ở Việt Nam: một file MayTaiTikTok.exe, không cần cài gì

Máy của bạn bè chỉ cần chạy một file. Nó chạy ngầm, không có cửa sổ đen, có biểu tượng dưới khay và tự bật cùng Windows. Không cần cài Python.

### 2.1 Bạn đóng gói (một lần, trên máy Windows đang chạy bot chính)

1. Làm xong phần 1 và điền `TIKTOK_QUEUE_CHAT` vào `.env` của bot (phần 3).
2. Bấm đúp `dong_goi_may_tai.bat` trong thư mục bot. Lần đầu mất vài phút (tải PyInstaller và yt-dlp vào một môi trường riêng `.venv-donggoi`, không đụng tới bot).
3. Xong, nó báo đường dẫn `may_tai_dong_goi\MayTaiTikTok.zip` (khoảng 40 MB). Trong đó có `MayTaiTikTok.exe`, file `.env` **chỉ chứa 3 dòng máy tải cần** (mã bot, mã Telegram của bạn, mã kênh; các khóa khác của bot không bị chép sang), và `DOC_TRUOC.txt` hướng dẫn ngắn cho bạn bè.
4. Gửi file zip đó **riêng** cho bạn bè (có mã bot bên trong).

Muốn nén được clip trên 50 MB (hiếm với TikTok): cài ffmpeg trên máy bạn (`winget install Gyan.FFmpeg`) rồi chạy `dong_goi_may_tai.bat ffmpeg`, gói nặng thêm khoảng 100 MB.

### 2.2 Bạn bè cài (một phút)

1. Giải nén cả thư mục `MayTaiTikTok` vào chỗ cố định, ví dụ `Documents\MayTaiTikTok`.
2. Bấm đúp `MayTaiTikTok.exe`. Hết.

Lần đầu Windows có thể hiện «Windows protected your PC»: bấm **More info** → **Run anyway** (file tự đóng gói nên chưa có chữ ký). Phần mềm diệt virus đôi khi chặn file đóng gói bằng PyInstaller; khi đó chọn cho phép file này.

Biểu tượng tròn có nút phát ở góc phải dưới màn hình (nếu nằm trong mũi tên `^`, kéo nó ra thanh tác vụ để luôn thấy):

| Màu | Nghĩa |
|---|---|
| Xanh lá | Đang chạy, chờ link |
| Xanh dương | Đang tải một clip |
| Đỏ | Có vấn đề: mất mạng, thiếu hoặc sai cài đặt. Rê chuột lên để xem |
| Xám | Đang tạm dừng |

Rê chuột lên biểu tượng để xem trạng thái và clip gần nhất. Bấm chuột phải: **Tạm dừng / Chạy tiếp**, **Xem nhật ký**, **Mở cài đặt** (mở `.env` bằng Notepad, lưu xong tự nạp lại), **Tự bật cùng Windows** (có dấu tick là đang bật), **Thoát**. Bấm đúp file .exe lần nữa khi nó đang chạy thì chỉ hiện thông báo, không mở thêm bản thứ hai.

- Lần đầu chạy, nó tự thêm vào danh sách khởi động của Windows (mục Run của tài khoản đang dùng, không cần quyền quản trị). Chuyển thư mục sang chỗ khác rồi mở lại thì nó tự sửa đường dẫn.
- Mỗi ngày nó tự xem có bản yt-dlp mới không (TikTok hay đổi, bản cũ sẽ hỏng). Có bản mới thì tải từ PyPI, kiểm tra mã sha256, rồi tự chạy lại khi rảnh. Tắt bằng dòng `TIKTOK_AUTO_UPDATE=0` trong `.env`.
- Khi tạm dừng, máy không ghi nhịp tim, nên bot ở Nga báo «máy tải đang tắt» và link nằm chờ trong kênh.
- Gỡ bỏ: chuột phải → bỏ tick **Tự bật cùng Windows** → **Thoát**, rồi xóa thư mục.
- Nhật ký nằm ở `may_tai.log` trong thư mục đó (tự xoay vòng, tối đa khoảng 3 MB).

Thử trên máy có Python thay vì file .exe: `pip install -r requirements-tiktok.txt`, rồi `pythonw bot\tiktok_tray.py` (dưới khay) hoặc `python bot\tiktok_worker.py` (cửa sổ dòng lệnh, để xem lỗi).

## Phần 3. File .env

**Máy ở Việt Nam**: `dong_goi_may_tai.bat` đã tạo sẵn. Nếu cần sửa tay (chuột phải biểu tượng → **Mở cài đặt**):

```
TELEGRAM_BOT_TOKEN=<mã bot, giống máy ở Nga>
MY_TELEGRAM_ID=<mã Telegram của bạn, giống máy ở Nga>
TIKTOK_QUEUE_CHAT=<mã kênh ở phần 1, dạng -100…>
TIKTOK_WORKER_NAME=PC-VN      # tùy chọn, để trống thì dùng tên máy tính
```

**Máy ở Nga** (bot chính): thêm vào `.env` có sẵn:

```
TIKTOK_QUEUE_CHAT=<mã kênh, giống trên>
TIKTOK_FRIEND_IDS=            # tùy chọn: mã Telegram của bạn bè được dán link thẳng vào bot, cách nhau dấu phẩy
TIKTOK_GROUP_CHAT=            # tùy chọn: mã nhóm clip có chủ đề (phần 4.1), dạng -100…
```

Rồi khởi động lại bot (thoát ở khay hệ thống, mở lại). Máy ở Nga **không cần** cài yt-dlp.

## Phần 4. Chạy và dùng

- Máy ở Việt Nam: chỉ cần bật máy. Biểu tượng xanh lá dưới khay là sẵn sàng.
- Trên Telegram: dán link TikTok vào chat với bot (hoặc `/tiktok <link>`). Bot trả lời «⏳ Đang nhờ máy ở Việt Nam tải…», rồi video thay vào chỗ đó. Một tin có thể chứa tới 5 link.
- Link ở đâu trong tin cũng được: tin forward từ chat khác, chú thích của ảnh hay video được forward, hoặc link ẩn sau chữ (bấm vào chữ mới mở). Chú thích bắt đầu bằng lệnh, ví dụ `/viec`, thì vẫn chạy tính năng của lệnh đó. Clip gửi về được gắn trả lời vào chính tin bạn gửi.
- Lỗi nào cũng có tin báo «❌ TikTok: …» kèm link: clip riêng tư hoặc bị xóa, bài ảnh, clip quá 50 MB, gửi 2 lần không được (máy tải bỏ link đó), hay lỗi lạ trên máy tải (ví dụ ổ đầy). Máy tải tắt thì bot báo ngay lúc bạn dán link.
- Gõ `/tiktok` không kèm link để xem máy ở Việt Nam đang bật hay tắt.
- Bạn bè có mã trong `TIKTOK_FRIEND_IDS` dán link vào bot thì clip được gửi về **cho bạn** (ghi «Gửi từ: tên họ»), họ chỉ nhận câu «Đã nhận link». Họ không dùng được tính năng nào khác của bot.
- Khi bot của bạn chạy ở nơi xem được TikTok (ví dụ máy chủ thuê ở Singapore), đặt `TIKTOK_MODE=local` trong .env của bot và cài `pip install -r requirements-tiktok.txt` trên máy đó: bot tự tải, không cần máy thứ hai. `TIKTOK_MODE=off` tắt hẳn tính năng.

### 4.1 Nhóm clip: mỗi người bạn một chủ đề, đánh số, nhớ chỗ đã rep

Dùng khi bạn hay để dồn clip của bạn bè, cuối tuần xem một lượt rồi rep theo thứ tự. Nhóm này chỉ có bạn và bot; các tính năng khác của bot vẫn dùng trong chat riêng như cũ.

**Tạo nhóm (một lần, trên điện thoại):**

1. Telegram → **Nhóm mới**, thêm bot của bạn, đặt tên ví dụ «Clip bạn bè». Bot nhắn riêng cho bạn mã nhóm, dạng `TIKTOK_GROUP_CHAT=-100…`.
2. Mở nhóm → bấm tên nhóm → **Sửa** → bật **Chủ đề** (Topics).
3. Vào **Quản trị viên** → **Thêm quản trị viên** → chọn bot, để các quyền **Xóa tin nhắn** và **Quản lý chủ đề** bật. Bot cần là quản trị để thấy mọi tin trong nhóm (Telegram mặc định chỉ cho bot thấy lệnh), để nhận biết khi bạn thả cảm xúc, và để dọn tin của chính nó. Bot sẽ nhắn lại «Bot đã là quản trị nhóm clip ✅».
4. Thêm dòng `TIKTOK_GROUP_CHAT=…` vào `.env` của bot ở Nga rồi bật lại bot. Nếu nhóm còn thiếu gì (bot chưa là quản trị, chưa bật Chủ đề), lúc bật lên bot nhắn riêng cho bạn danh sách cần sửa.
5. Tạo mỗi người bạn một chủ đề, đặt tên theo tên bạn đó (bấm **Tạo chủ đề** ở đầu nhóm).
6. Nhắn `/tiktok` trong chat riêng với bot: hai dòng «Máy tải ở Việt Nam: đang bật ✅» và «Nhóm clip: sẵn sàng ✅» là xong.

Bạn là chủ nhóm nhưng đừng bật **Ẩn danh** (Remain anonymous) cho chính mình: tin ẩn danh không cho bot biết ai gửi, nên bot bỏ qua (và nhắn bạn một lần để báo).

**Dùng:**

- **Cách tiện nhất: forward cùng lúc vào Tin nhắn đã lưu và chat riêng với bot.** Trên điện thoại, chọn nhiều nơi một lúc thì không chọn được chủ đề của nhóm, nên chọn chat với bot thay cho nhóm. Bot thả 👌 vào tin trong chat riêng (không nhắn thêm gì), forward tin đó sang chủ đề của người gửi gốc trong nhóm clip (chưa có thì bot tạo chủ đề mang tên người đó), rồi clip về trong chủ đề như thường. Bản trong Tin nhắn đã lưu (bật «Xem dạng chat») còn mũi tên về tin gốc để bạn rep.
  - Đã có chủ đề trùng tên người bạn thì bot dùng chủ đề đó. Bot tạo nhầm chủ đề mới thì forward một link của người đó thẳng vào chủ đề cũ một lần; bot nhớ và lần sau chuyển vào đó.
  - Chỉ tin **forward từ người khác** mới được chuyển. Link bạn tự dán vào chat riêng thì clip vẫn về chat riêng như trước.
  - Bot không chuyển được (chưa là quản trị nhóm, thiếu quyền Quản lý chủ đề) thì nhắn bạn lý do một lần và clip về chat riêng.
- Forward tin có link TikTok của bạn nào thẳng vào đúng chủ đề của bạn đó cũng được. Bot thả 👀 vào tin forward, rồi clip về **ngay trong chủ đề đó**, trả lời vào chính tin forward. Bấm phần trích trên clip là nhảy về tin forward, và từ tin forward bấm tên người gửi (nếu bạn đó không ẩn) là về đoạn chat với bạn đó để rep.
- Mỗi clip có dòng đầu **«Clip 3/12»**: số thứ tự trong đợt của chủ đề đó, theo đúng thứ tự bạn forward. Một đợt kéo dài tới khi chủ đề hết link chờ tải; forward thêm khi đợt đang chạy thì con số sau dấu / tăng lên. Máy tải chờ khoảng 5 giây sau link mới nhất rồi mới bắt đầu, nên forward cả loạt sẽ được đánh số đủ ngay từ clip 1. Bấm vào chữ «Clip 3/12» cũng là nhảy về tin forward.
- **Đánh dấu chỗ đã rep:** rep bạn tới clip nào thì **thả tim ❤** vào clip đó (hoặc trả lời clip đó, gõ gì cũng được). Thả tim nhiều clip thì clip thả **sau cùng** là mốc. Bot thả 👌 của nó lên clip đang là mốc (gỡ ở mốc cũ), nên nhìn 👌 là biết đang dừng ở đâu. Cảm xúc khác như 😂 không đổi mốc.
- **Tiếp tục lần sau:** gõ `/tiep` trong chủ đề, bot trả lời vào đúng clip đã đánh dấu, bấm vào là tới. Gõ `/tiep` trong chat riêng với bot để xem mốc của mọi chủ đề, bấm tên bạn là mở đúng clip. Mốc lưu trong file `tiktok_marks.json` cạnh bot, bật lại bot vẫn còn.
- **Dọn nhóm cho đỡ rối: `/reset`.** Bot hỏi lại bằng nút «🗑 Xóa hết» / «Thôi» (2 phút không bấm thì thôi), vì xóa rồi không lấy lại được. Chỉ bạn bấm nút mới chạy. Cần bot có quyền **Xóa tin nhắn** và **Quản lý chủ đề** (bước 3 ở trên); có quyền này thì bot xóa được cả tin cũ hơn 48 giờ, cả tin của bạn.
  - Gõ trong **một chủ đề**: bot xóa chủ đề đó (mất hết tin bên trong) rồi tạo lại chủ đề trống cùng tên, cùng màu. Mốc ❤ của chủ đề đó mất theo; chủ đề mới không còn ghim, muốn thì ghim lại. Link forward vào chat riêng với bot sau đó vẫn về đúng chủ đề mới.
  - Gõ trong **mục Chung** (General): bot xóa hết tin trong cả nhóm, các chủ đề vẫn giữ nguyên, mốc ❤ của mọi chủ đề mất theo. Nhóm lâu ngày có thể mất vài phút; xong bot nhắn riêng cho bạn.
  - Đừng `/reset` khi chủ đề còn clip đang chờ tải: clip đó sẽ không về được.
  - `/reset` trong chat riêng với bot vẫn là lệnh cũ: xóa đoạn chat riêng trong 48 giờ gần nhất, cần mật khẩu.
- Trong nhóm, bot chỉ nghe bạn: tin của người khác, lệnh khác (ngoài `/tiep`, `/reset`) và nhóm khác đều bị bỏ qua. Dán link trong chat riêng với bot vẫn chạy như cũ (clip về chat riêng).

### Khi gặp lỗi

| Thấy | Làm |
|---|---|
| «máy tải … có vẻ đang tắt» | Nhờ bạn bè bật máy, hoặc xem biểu tượng có đang xám (tạm dừng) không. Link vẫn chờ trong kênh. |
| «Không đăng được vào kênh hàng đợi» | Kiểm tra bot là quản trị kênh, đủ 4 quyền ở phần 1, và `TIKTOK_QUEUE_CHAT` đúng. |
| «yt-dlp không tải được clip này» với nhiều clip | Máy tự cập nhật yt-dlp mỗi ngày. Muốn nhanh hơn: chuột phải biểu tượng → Thoát, rồi mở lại `MayTaiTikTok.exe` (nó xem bản mới sau 1 phút). |
| Forward link vào nhóm mà bot không thả 👀, không nói gì | Tin chưa tới được bot ở Nga. Nhắn `/tiktok` trong chat riêng xem dòng «Nhóm clip»; kiểm tra bot là quản trị nhóm, `TIKTOK_GROUP_CHAT` đúng mã nhóm (sửa .env xong phải bật lại bot), và bạn không gửi Ẩn danh. Máy ở Việt Nam không liên quan tới 👀. |
| Có 👀 nhưng clip không về | Lúc đó mới là máy ở Việt Nam: máy tắt, là bản cũ (bot báo «máy tải … là bản cũ» trong chủ đề, cần đóng gói lại exe theo phần 2.1), hoặc lỗi tải (bot báo «❌ TikTok»). |
| Thả tim mà không thấy 👌 của bot | Bot chưa là quản trị nhóm, hoặc clip đó về trước khi có tính năng đánh số (không có dòng «Clip n/m»). Trả lời clip đó cũng đánh dấu được. |
| «bài ảnh (slideshow)» | Bot chỉ tải video, chưa tải bài ảnh. |
| Biểu tượng đỏ, rê chuột thấy «Thiếu cài đặt» | Chuột phải → Mở cài đặt, điền 3 dòng ở phần 3, lưu. |
| «Clip … quá 50 MB … chưa cài ffmpeg» | Đóng gói lại bằng `dong_goi_may_tai.bat ffmpeg`, hoặc chép `ffmpeg.exe` và `ffprobe.exe` vào cạnh `MayTaiTikTok.exe`. |

Máy chủ Linux thay cho Windows: `python3 -m venv .venv && .venv/bin/pip install -r requirements-tiktok.txt`, cài ffmpeg (`apt install ffmpeg`), rồi chạy `.venv/bin/python bot/tiktok_worker.py` bằng systemd hoặc `tmux`.

