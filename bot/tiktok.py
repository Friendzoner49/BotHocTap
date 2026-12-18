"""Tải clip TikTok bằng yt-dlp, nén cho vừa giới hạn gửi file của bot Telegram, và định dạng «phiếu việc» trao giữa
bot ở Nga và máy tải ở Việt Nam. Dùng chung cho bot/main.py (chế độ tải tại chỗ) và bot/tiktok_worker.py (máy ở VN).

Chỉ dùng thư viện chuẩn + yt_dlp (nạp khi cần) + ffmpeg (nếu có, để nén clip quá to). Không đọc .env ở đây.

Cách hai máy nói chuyện (không cần mở cổng, không cần dịch vụ ngoài):
  - Chỉ bot ở Nga gọi getUpdates (hai nơi cùng gọi getUpdates bằng một token sẽ tranh nhau, báo lỗi Conflict).
  - Bot ở Nga đăng một tin «phiếu việc» vào một kênh Telegram riêng tư (TIKTOK_QUEUE_CHAT) rồi ghim tin đó.
  - Máy ở VN cứ vài giây gọi getChat(kênh): pinned_message là phiếu ghim mới nhất. Nó ghi phiếu vào hàng đợi trên máy rồi
    bỏ ghim, lặp đến hết, nên gom được mọi phiếu; sau đó làm theo thứ tự link được gửi (cũ trước). Tải xong, nó gửi video
    thẳng cho chủ (sendVideo không tranh với getUpdates), rồi xóa phiếu.
  - Máy ở VN ghi «nhịp tim» vào mô tả kênh mỗi phút, để bot ở Nga biết máy đó đang bật hay tắt.
"""
import json
import math
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

# Bot thường gửi được file tới 50 MB; chừa khoảng an toàn.
TG_LIMIT = 50 * 1024 * 1024
TARGET = 47 * 1024 * 1024

LINK_RE = re.compile(
    r"https?://(?:(?:www|m|vm|vt)\.)?tiktok\.com/[^\s<>\"']+",
    re.I,
)
JOB_HEAD = "TIKTOK_JOB v1"
BEAT_HEAD = "BotHocTap TikTok worker"


def find_links(text: str) -> list[str]:
    """Các link TikTok trong một tin (giữ thứ tự, bỏ trùng, bỏ dấu câu dính cuối)."""
    out = []
    for m in LINK_RE.finditer(text or ""):
        u = m.group(0).rstrip(").,;!?]}»”")
        if u not in out:
            out.append(u)
    return out


# ---------- phiếu việc ----------
def make_job(url: str, reply_to: int | None = None, status_id: int | None = None, sender: str = "",
             chat: int | None = None, thread: int | None = None) -> str:
    """chat/thread: gửi clip về đâu (bỏ trống = chat riêng với chủ; nhóm clip thì kèm mã chủ đề)."""
    d = {"url": url, "ts": int(time.time())}
    if chat:
        d["chat"] = int(chat)
    if thread:
        d["thread"] = int(thread)
    if reply_to:
        d["reply"] = int(reply_to)
    if status_id:
        d["status"] = int(status_id)
    if sender:
        d["from"] = sender[:64]
    return JOB_HEAD + "\n" + json.dumps(d, ensure_ascii=False)


def parse_job(text: str) -> dict | None:
    """Trả về dict phiếu, hoặc None nếu tin không phải phiếu hợp lệ. Dòng thứ 3 trở đi (nếu có) là ghi chú của máy VN."""
    if not text or not text.startswith(JOB_HEAD + "\n"):
        return None
    lines = text.split("\n")
    try:
        d = json.loads(lines[1])
    except (ValueError, IndexError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("url"), str) or find_links(d["url"]) != [d["url"]]:
        return None  # chỉ nhận đúng một link TikTok, không gì khác
    for k in ("chat", "thread", "reply", "status"):
        if k in d and (not isinstance(d[k], int) or isinstance(d[k], bool)):
            return None
    d["notes"] = lines[2:]
    d["tries"] = sum(1 for x in lines[2:] if x.startswith("⏳"))
    return d


CLIP_RE = re.compile(r"^Clip (\d+)/(\d+)")
TME_RE = re.compile(r"^https://t\.me/c/(\d+)/(\d+)(?:/(\d+))?$")


def clip_label(n: int, total: int) -> str:
    return f"Clip {n}/{total}"


def parse_clip_label(caption: str | None) -> tuple[int, int] | None:
    m = CLIP_RE.match(caption or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def msg_link(chat: int, mid: int, thread: int | None = None) -> str | None:
    """Link mở đúng tin trong nhóm riêng (chỉ thành viên mở được). Chat riêng với bot không có kiểu link này."""
    s = str(chat)
    if not s.startswith("-100"):
        return None
    return f"https://t.me/c/{s[4:]}/{thread}/{mid}" if thread else f"https://t.me/c/{s[4:]}/{mid}"


def parse_msg_link(url: str | None) -> tuple[int, int | None, int] | None:
    """Ngược lại của msg_link: (chat, thread hoặc None, mã tin)."""
    m = TME_RE.match(url or "")
    if not m:
        return None
    chat = int("-100" + m.group(1))
    return (chat, int(m.group(2)), int(m.group(3))) if m.group(3) else (chat, None, int(m.group(2)))


BEAT_VER = 2  # 2: máy tải biết gửi clip vào nhóm có chủ đề. Bản cũ hơn không ghi số này.


def make_beat(name: str) -> str:
    return f"{BEAT_HEAD}: {int(time.time())} v{BEAT_VER} {name[:40]}"


def parse_beat(desc: str | None) -> tuple[int, str] | None:
    """(thời điểm Unix, tên máy) của nhịp tim cuối, hoặc None."""
    b = parse_beat_full(desc)
    return (b[0], b[1]) if b else None


def parse_beat_full(desc: str | None) -> tuple[int, str, int] | None:
    """(thời điểm Unix, tên máy, phiên bản máy tải); nhịp tim của bản cũ không có phiên bản thì coi là 1."""
    m = re.match(re.escape(BEAT_HEAD) + r": (\d+) ?(?:v(\d+) )?(.*)", desc or "")
    return (int(m.group(1)), m.group(3), int(m.group(2) or 1)) if m else None


# ---------- tải và nén ----------
class TikTokError(Exception):
    """Lỗi có câu tiếng Việt dễ hiểu để báo thẳng cho người dùng."""


def _plain_error(e: Exception) -> str:
    s = str(e)
    low = s.lower()
    if "photo" in low or "unsupported url" in low:
        return "Bài này có vẻ là bài ảnh (slideshow) hoặc link lạ, bot chỉ tải được video."
    if "private" in low or "login" in low or "log in" in low:
        return "Clip này để riêng tư hoặc cần đăng nhập TikTok, không tải được."
    if "not available" in low or "region" in low or "geo" in low or "10204" in s or "10216" in s:
        return "TikTok báo clip không xem được từ máy này (bị chặn theo vùng, hoặc đã bị xóa)."
    if "timed out" in low or "connection" in low or "network" in low:
        return "Mạng của máy tải đang chập chờn, thử lại sau."
    return "yt-dlp không tải được clip này. Nếu nhiều clip cùng lỗi, cập nhật yt-dlp trên máy tải."


def download(url: str, outdir: Path) -> tuple[Path, dict]:
    """Tải một clip vào outdir. Bỏ bản có logo TikTok (yt-dlp ghi chú «watermarked»), ưu tiên H.264 vì Telegram trên
    iPhone phát H.265 không ổn định. Cài yt-dlp kèm curl-cffi (requirements-tiktok.txt): TikTok cần giả trình duyệt."""
    import yt_dlp
    outdir.mkdir(parents=True, exist_ok=True)
    opts = {
        "outtmpl": str(outdir / "%(id)s.%(ext)s"),
        "format": "b[vcodec^=h264][format_note!*=?atermark]/b[vcodec^=avc][format_note!*=?atermark]/b[format_note!*=?atermark]/b",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "socket_timeout": 30,
        "retries": 3,
        "max_filesize": 1024 * 1024 * 1024,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info.get("_type") == "playlist":
                raise TikTokError("Link này là một danh sách, gửi link của từng clip nhé.")
            path = Path(ydl.prepare_filename(info))
    except TikTokError:
        raise
    except Exception as e:
        raise TikTokError(_plain_error(e)) from e
    if not path.exists():  # sau khi ghép tiếng/hình, đuôi có thể đổi sang .mp4
        cands = sorted(outdir.glob(f"{info.get('id', '*')}.*"), key=lambda p: p.stat().st_size, reverse=True)
        if not cands:
            raise TikTokError("yt-dlp báo xong nhưng không thấy file video.")
        path = cands[0]
    keep = {k: info.get(k) for k in ("id", "title", "description", "uploader", "duration", "width", "height", "webpage_url")}
    return path, keep


def ffmpeg_ok() -> bool:
    return bool(shutil.which("ffmpeg"))


def fit_for_telegram(path: Path, duration: float | None, limit: int = TARGET) -> Path:
    """Trả về file nhỏ hơn giới hạn: nguyên bản nếu đã vừa, không thì nén lại bằng ffmpeg (tối đa 3 lần, mỗi lần nhỏ hơn)."""
    if path.stat().st_size <= limit:
        return path
    if not ffmpeg_ok():
        raise TikTokError(f"Clip nặng {path.stat().st_size / 1048576:.0f} MB, quá 50 MB bot gửi được, và máy tải chưa cài ffmpeg để nén.")
    dur = duration or _probe_duration(path)
    if not dur:
        raise TikTokError("Clip quá 50 MB và không đọc được độ dài để nén.")
    factor = 0.92
    for attempt in range(3):
        total_kbps = limit * 8 / 1024 / dur * factor
        audio = 96 if total_kbps > 400 else 64
        video = max(int(total_kbps - audio), 80)
        height = 1280 if video >= 1500 else 960 if video >= 900 else 720 if video >= 500 else 480
        out = path.with_name(f"{path.stem}.tg{attempt}.mp4")
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(path),
               "-vf", f"scale=-2:'min({height},ih)'", "-c:v", "libx264", "-preset", "veryfast",
               "-b:v", f"{video}k", "-maxrate", f"{int(video * 1.2)}k", "-bufsize", f"{video * 2}k",
               "-c:a", "aac", "-b:a", f"{audio}k", "-movflags", "+faststart", str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=max(600, int(dur * 4)))
        if r.returncode == 0 and out.exists() and out.stat().st_size <= limit:
            return out
        factor *= 0.8
    raise TikTokError("Đã nén 3 lần mà clip vẫn quá 50 MB (clip quá dài).")


def _probe_duration(path: Path) -> float | None:
    probe = shutil.which("ffprobe")
    if not probe:
        return None
    try:
        r = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                           capture_output=True, text=True, timeout=60)
        v = float(r.stdout.strip())
        return v if math.isfinite(v) and v > 0 else None
    except (ValueError, OSError, subprocess.SubprocessError):
        return None


def caption(info: dict, url: str, sender: str = "") -> str:
    """Chú thích dưới video: tên clip, người đăng, ai gửi, link gốc. Telegram cho tối đa 1024 ký tự."""
    title = (info.get("title") or info.get("description") or "").strip().replace("\n", " ")
    parts = []
    if title:
        parts.append(title[:600])
    if info.get("uploader"):
        parts.append("@" + str(info["uploader"]).lstrip("@"))
    if sender:
        parts.append(f"Gửi từ: {sender}")
    parts.append(info.get("webpage_url") or url)
    return "\n".join(parts)[:1024]


def cleanup(outdir: Path, older_than: int = 3600):
    """Xóa file tạm cũ hơn 1 giờ trong thư mục tải (phòng khi lần trước bị tắt ngang)."""
    now = time.time()
    for p in outdir.glob("*"):
        try:
            if p.is_file() and now - p.stat().st_mtime > older_than:
                p.unlink()
        except OSError:
            pass


def default_dir() -> Path:
    base = os.environ.get("TIKTOK_TMP") or str(Path(__file__).resolve().parent.parent / "tiktok_tmp")
    return Path(base)
