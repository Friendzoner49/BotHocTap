"""«Tôi ra ngoài» = bật Remote Control của Claude Code: bot chạy `claude remote-control` ở thư mục RemoteControl (cạnh thư mục bot, hoặc RC_DIR trong .env) rồi gửi link; chủ điều khiển từ app Claude.
Phiên chạy NGAY TRÊN MÁY này (Claude Code thật, xin quyền thì hiện trên app). Trạng thái ở rc_state.json (pid + giờ tạo tiến trình + hạn),
nên bot khởi động lại vẫn tìm và tắt được tiến trình cũ. Chỉ chủ gọi được (kiểm quyền và mật khẩu nằm ở main.py)."""
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "rc_state.json"
LOG = ROOT / "rc.log"  # chứa link phiên (riêng tư): không đưa lên Git
SETTINGS = ROOT / "rc_settings.json"  # luật chặn file bí mật/dữ liệu đóng băng cho phiên từ xa; phiên không ghi được vào đây (Edit/Write bị chặn)
RC_DIR = Path(os.environ.get("RC_DIR") or ROOT.parent / "RemoteControl")
NAME = "RemoteControl"
URL_RE = re.compile(r"https://claude\.ai/code/[\w-]+")
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
START_WAIT = 30  # giây chờ link xuất hiện
NEVER = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN",  # có mấy biến này Remote Control từ chối chạy
         "CLAUDE_NOTIFY_OFF")  # main.py đặt cờ này cho claude -p của bot; phiên từ xa thì CẦN hook báo Telegram khi Claude chờ bạn


class RcError(Exception):
    """Lỗi đã viết sẵn bằng tiếng Việt cho người dùng."""


def _clean_env() -> dict:
    """Phiên từ xa có công cụ chạy lệnh, nên KHÔNG được thừa hưởng khóa/token trong .env của bot (Telegram, Gemini, Groq, OBS…)."""
    env = dict(os.environ)
    try:
        for ln in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                env.pop(ln.split("=", 1)[0].strip().removeprefix("export ").strip(), None)
    except OSError:
        pass
    for k in NEVER:
        env.pop(k, None)
    return env


def _load() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _alive(st: dict) -> bool:
    """Đúng tiến trình mình đã bật (khớp pid VÀ giờ tạo, tránh trúng tiến trình khác dùng lại pid)."""
    try:
        return abs(psutil.Process(st["pid"]).create_time() - st["ctime"]) < 2
    except (KeyError, TypeError, psutil.Error):
        return False


def _kill(pid: int) -> bool:
    try:
        root = psutil.Process(pid)
        procs = root.children(recursive=True) + [root]
    except psutil.NoSuchProcess:
        return True
    for p in procs:
        try:
            p.kill()
        except psutil.NoSuchProcess:
            pass
    _, alive = psutil.wait_procs(procs, timeout=10)
    return not alive


def status() -> dict | None:
    """{"until","url","pid"} nếu Remote Control đang chạy và còn hạn; ngược lại None."""
    st = _load()
    if st and _alive(st) and time.time() < st.get("until", 0):
        return st
    return None


def left_text(st: dict) -> str:
    m = int((st["until"] - time.time()) / 60)
    return f"{m // 60} giờ {m % 60} phút" if m >= 60 else f"{max(m, 0)} phút"


def _log_text() -> str:
    try:
        return ANSI_RE.sub("", LOG.read_bytes().decode("utf-8", "replace"))
    except OSError:
        return ""


def start(hours: float) -> dict:
    """Bật (hoặc trả cái đang chạy). Chặn vài giây tới khi có link; gọi bằng asyncio.to_thread."""
    st = status()
    if st:
        return st
    stop()  # dọn tiến trình/dấu cũ nếu còn
    exe = shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude.exe")
    if not Path(exe).exists():
        raise RcError("không thấy chương trình claude trên máy.")
    if not RC_DIR.is_dir():
        raise RcError(f"không thấy thư mục {RC_DIR}.")
    cmd = [exe, "remote-control", "--name", NAME, "--permission-mode", "default", "--capacity", "4"]
    if SETTINGS.exists():
        cmd += ["--settings", str(SETTINGS)]
    with open(LOG, "wb") as lf:
        p = subprocess.Popen(cmd, cwd=RC_DIR, stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT, env=_clean_env(),
                             creationflags=0x08000000)  # CREATE_NO_WINDOW
    url, t0 = "", time.time()
    while time.time() - t0 < START_WAIT:
        m = URL_RE.search(_log_text())
        if m:
            url = m.group(0)
            break
        if p.poll() is not None:
            break
        time.sleep(0.5)
    if not url:
        _kill(p.pid)
        low = _log_text().lower()
        if "log in" in low or "login" in low or "not logged" in low:
            raise RcError("Claude chưa đăng nhập bằng tài khoản Pro. Trên máy gõ: claude auth login")
        if "trust" in low:
            raise RcError(f"thư mục {RC_DIR} chưa được tin cậy. Trên máy mở `claude` một lần ở đó và chọn Yes.")
        tail = " | ".join(x.strip() for x in _log_text().splitlines() if x.strip())[-200:]
        raise RcError("Claude không bật được Remote Control" + (f" ({tail})" if tail else " (không có thông báo)") + ".")
    st = {"pid": p.pid, "ctime": psutil.Process(p.pid).create_time(), "until": time.time() + hours * 3600, "url": url, "since": time.time()}
    STATE.write_text(json.dumps(st), encoding="utf-8")
    return st


def stop() -> bool:
    """Tắt Remote Control (cả tiến trình con) và xóa dấu. True nếu có gì để tắt."""
    st = _load()
    STATE.unlink(missing_ok=True)
    was = bool(st) and _alive(st)
    if was:
        _kill(st["pid"])
    try:
        LOG.unlink(missing_ok=True)  # xóa sau khi tiến trình tắt (Windows không xóa được file đang mở)
    except OSError:
        pass
    return was


def check() -> str | None:
    """Gọi định kỳ: "expired" (hết hạn, đã tắt), "died" (tiến trình tự chết), hoặc None."""
    st = _load()
    if not st:
        return None
    if not _alive(st):
        stop()
        return "died"
    if time.time() >= st.get("until", 0):
        stop()
        return "expired"
    return None
