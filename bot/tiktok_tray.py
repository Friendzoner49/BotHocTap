"""Máy tải TikTok chạy nền dưới khay Windows (không cửa sổ đen), tự bật cùng Windows.

Biểu tượng dưới khay (góc phải dưới màn hình):
  xanh lá  = đang chạy, chờ link          xanh dương = đang tải một clip
  đỏ       = có vấn đề (thiếu cài đặt, mất mạng, Telegram từ chối)      xám = đang tạm dừng
Rê chuột lên biểu tượng để xem trạng thái và việc gần nhất. Bấm chuột phải để: tạm dừng/chạy tiếp, xem nhật ký,
mở cài đặt, bật/tắt tự chạy cùng Windows, thoát.

Đóng gói thành MayTaiTikTok.exe bằng dong_goi_may_tai.bat (trên máy Windows có Python, ví dụ máy chạy bot chính).
Người giúp chỉ cần giải nén và bấm đúp MayTaiTikTok.exe. Lần đầu chạy, nó tự thêm vào danh sách chạy cùng Windows.

Cài đặt đọc từ file .env cạnh MayTaiTikTok.exe (TELEGRAM_BOT_TOKEN, MY_TELEGRAM_ID, TIKTOK_QUEUE_CHAT; tùy chọn
TIKTOK_WORKER_NAME, TIKTOK_AUTO_UPDATE=0 để tắt tự cập nhật yt-dlp). Sửa .env xong không cần làm gì, nó tự nạp lại.
Chạy không đóng gói (để thử): pythonw bot/tiktok_tray.py
"""
import logging
import logging.handlers
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

APP = "MayTaiTikTok"
TITLE = "Máy tải TikTok"
FROZEN = getattr(sys, "frozen", False)
HERE = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent.parent
NEED = ("TELEGRAM_BOT_TOKEN", "MY_TELEGRAM_ID", "TIKTOK_QUEUE_CHAT")
UPDATE_EVERY = 24 * 3600
OFFLINE_NOTIFY_AFTER = 120
ENV_TEMPLATE = """# Cài đặt cho Máy tải TikTok. Điền 3 dòng dưới (lấy từ người nhờ bạn chạy máy này), lưu file là xong.
TELEGRAM_BOT_TOKEN=
MY_TELEGRAM_ID=
TIKTOK_QUEUE_CHAT=
# Tên máy hiện trong Telegram (để trống thì dùng tên máy tính)
TIKTOK_WORKER_NAME=
"""

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _writable(d: Path) -> bool:
    try:
        d.mkdir(parents=True, exist_ok=True)
        t = d / ".thu_ghi"
        t.write_text("x", encoding="utf-8")
        t.unlink()
        return True
    except OSError:
        return False


def data_dir() -> Path:
    """Để mọi thứ cạnh file .exe cho dễ tìm; thư mục đó không ghi được (vd Program Files) thì dùng %LOCALAPPDATA%."""
    if os.environ.get("MAYTAI_DATA"):
        return Path(os.environ["MAYTAI_DATA"])
    if _writable(HERE):
        return HERE
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / APP


def read_env(path: Path) -> dict:
    out = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.split(" #", 1)[0].strip().strip('"').strip("'")
        out[k.strip()] = v
    return out


def setup_logging(log: Path):
    h = logging.handlers.RotatingFileHandler(log, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%d/%m %H:%M:%S"))
    root = logging.getLogger()
    root.handlers[:] = [h]
    root.setLevel(logging.INFO)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    # chạy không cửa sổ thì không có stdout/stderr; yt-dlp và ffmpeg vẫn có thể ghi ra đó
    if sys.stdout is None or sys.stderr is None:
        f = open(log.with_suffix(".out.txt"), "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or f
        sys.stderr = sys.stderr or f


# ---------------- tự chạy cùng Windows ----------------
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def start_command() -> str:
    if FROZEN:
        return f'"{sys.executable}"'
    exe = Path(sys.executable)
    w = exe.with_name("pythonw.exe")
    return f'"{w if w.exists() else exe}" "{Path(__file__).resolve()}"'


def autostart_value() -> str | None:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return winreg.QueryValueEx(k, APP)[0]
    except (OSError, ImportError):
        return None


def autostart_on() -> bool:
    return autostart_value() == start_command()


def set_autostart(on: bool):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, start_command())
        else:
            try:
                winreg.DeleteValue(k, APP)
            except FileNotFoundError:
                pass


# ---------------- phần lõi (không phụ thuộc khay, để thử được) ----------------
class App:
    def __init__(self, data: Path):
        self.data = data
        self.env_file = data / ".env"
        self.log_file = data / "may_tai.log"
        self.stop = threading.Event()  # thoát hẳn
        self.pause = threading.Event()  # tạm dừng
        self.cycle = threading.Event()  # nạp lại cài đặt / chạy lại vòng làm việc
        self.kind, self.text = "start", "Đang khởi động"
        self.last_job, self.offline_since = "", None
        self.restart_wanted = False
        self.error_until = 0.0  # lỗi lạ: giữ màu đỏ một lúc để người giúp kịp thấy
        self.on_change = lambda: None  # khay gắn vào để vẽ lại biểu tượng
        self.notify = lambda msg, title=TITLE: None
        self._told_offline = False
        self._told_config = False
        self._lock = threading.Lock()

    # --- trạng thái ---
    def set_state(self, kind: str, text: str = ""):
        with self._lock:
            now = time.strftime("%H:%M")
            if kind == "done":
                self.last_job = f"{now} {text}"
                kind, text = "ready", ""
            elif kind == "fail":
                self.last_job = f"{now} không tải được: {text}"[:90]
                kind, text = "ready", ""
            elif kind == "crash":
                self.last_job = f"{now} lỗi: {text}"[:90]
                self.error_until = time.time() + 600
                kind, text = "ready", ""
                self.notify("Máy tải gặp lỗi khi xử lý một clip (đã báo cho chủ bot). Chi tiết trong nhật ký.")
            if kind == "offline":
                if self.offline_since is None:
                    self.offline_since = time.time()
                elif not self._told_offline and time.time() - self.offline_since > OFFLINE_NOTIFY_AFTER:
                    self._told_offline = True
                    self.notify("Không nối được Telegram. Máy sẽ tự thử lại, không cần làm gì.")
            elif kind in ("ready", "busy"):
                self.offline_since, self._told_offline = None, False
            self.kind, self.text = kind, text
        self.on_change()

    def color(self) -> str:
        if self.pause.is_set():
            return "grey"
        if self.kind == "ready" and time.time() < self.error_until:
            return "red"
        return {"ready": "green", "busy": "blue", "start": "grey"}.get(self.kind, "red")

    def status_line(self) -> str:
        if self.pause.is_set():
            return "Đang tạm dừng"
        if self.kind == "ready" and time.time() < self.error_until:
            return "Vừa gặp lỗi, vẫn chạy tiếp. Xem nhật ký"
        return {
            "start": "Đang khởi động",
            "ready": "Đang chạy, chờ link",
            "busy": "Đang tải một clip",
            "offline": "Mất kết nối Telegram, đang thử lại",
            "config": "Thiếu cài đặt: bấm chuột phải, chọn Mở cài đặt",
            "error": "Lỗi: " + self.text,
        }.get(self.kind, self.text)

    def tooltip(self) -> str:
        t = f"{TITLE}: {self.status_line()}"
        if self.last_job:
            t += f"\nGần nhất: {self.last_job}"
        return t[:127]  # Windows cắt ở 127 ký tự

    # --- vòng làm việc ---
    def env_mtime(self) -> float:
        try:
            return self.env_file.stat().st_mtime
        except OSError:
            return 0.0

    def ensure_env(self):
        if not self.env_file.exists():
            self.env_file.write_text(ENV_TEMPLATE, encoding="utf-8")

    def make_worker(self, cfg: dict):
        import tiktok
        import tiktok_worker as tw
        if not cfg["MY_TELEGRAM_ID"].strip().lstrip("-").isdigit():
            raise ValueError("MY_TELEGRAM_ID phải là một dãy số")
        api = tw.Api(cfg["TELEGRAM_BOT_TOKEN"], cfg.get("TELEGRAM_API_BASE") or "https://api.telegram.org")
        name = cfg.get("TIKTOK_WORKER_NAME") or os.environ.get("COMPUTERNAME") or "may-VN"
        work = self.data / "tmp"
        work.mkdir(parents=True, exist_ok=True)
        if not tiktok.ffmpeg_ok():
            logging.info("Chưa có ffmpeg: clip trên 50 MB sẽ báo lỗi thay vì được nén. Đặt ffmpeg.exe cạnh file này để nén.")
        return tw.Worker(api, int(cfg["MY_TELEGRAM_ID"]), cfg["TIKTOK_QUEUE_CHAT"].strip(), name, work,
                         on_state=self.set_state)

    def work_loop(self):
        while not self.stop.is_set():
            self.cycle.clear()
            cfg = read_env(self.env_file)
            missing = [k for k in NEED if not cfg.get(k)]
            if missing:
                logging.warning("Thiếu trong %s: %s", self.env_file, ", ".join(missing))
                self.set_state("config", ", ".join(missing))
                if not self._told_config:
                    self._told_config = True
                    self.notify("Chưa có cài đặt. Bấm chuột phải vào biểu tượng, chọn «Mở cài đặt», điền rồi lưu.")
                self.cycle.wait(5)
                continue
            try:
                w = self.make_worker(cfg)
            except (ValueError, ImportError) as e:
                logging.error("Không khởi động được: %s", e)
                self.set_state("error", str(e)[:80])
                self.notify(f"Cài đặt chưa đúng: {e}. Bấm chuột phải, chọn «Mở cài đặt».")
                self.cycle.wait(30)
                continue
            self._told_config = False
            try:
                w.run(stop=self.cycle, pause=self.pause)
            except Exception as e:  # không để lỗi lạ làm chết luôn
                logging.exception("Vòng làm việc dừng vì lỗi")
                self.set_state("error", str(e)[:80])
                self.cycle.wait(30)

    def watch_env(self):
        """Người giúp sửa .env xong thì nạp lại ngay, không cần thoát mở lại."""
        seen = self.env_mtime()
        while not self.stop.wait(3):
            m = self.env_mtime()
            if m != seen:
                seen = m
                logging.info("Cài đặt vừa đổi, nạp lại")
                self.cycle.set()

    def update_loop(self, first_delay: float = 60):
        """Mỗi ngày xem có yt-dlp mới không (TikTok hay đổi, bản cũ sẽ hỏng). Có thì tải, rảnh thì tự chạy lại."""
        import ytdlp_update as yu
        if read_env(self.env_file).get("TIKTOK_AUTO_UPDATE", "1") == "0":
            return
        delay = first_delay
        while not self.stop.wait(delay):
            delay = UPDATE_EVERY
            try:
                new = yu.check_and_download(self.data / "capnhat", yu.current_version())
            except Exception as e:
                logging.info("Chưa xem được bản yt-dlp mới: %s", e)
                delay = 3600
                continue
            if new:
                self.restart_wanted = True
                while not self.stop.is_set() and self.kind == "busy":
                    self.stop.wait(5)
                if not self.stop.is_set():
                    self.restart()
                return

    def restart(self):
        """Chạy lại chính nó (để dùng bản yt-dlp mới), rồi thoát bản này."""
        logging.info("Chạy lại để dùng bản yt-dlp mới")
        release_single_instance()
        env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
        cmd = [sys.executable] if FROZEN else [sys.executable, str(Path(__file__).resolve())]
        try:
            subprocess.Popen(cmd, env=env, cwd=str(HERE), creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        except OSError as e:
            logging.error("Không chạy lại được: %s", e)
            return
        self.quit()

    def quit(self):
        self.stop.set()
        self.cycle.set()
        self.on_quit()

    def on_quit(self):
        pass

    def start_threads(self):
        for f in (self.work_loop, self.watch_env, self.update_loop):
            threading.Thread(target=f, daemon=True, name=f.__name__).start()


# ---------------- chỉ chạy một bản ----------------
_mutex = None


def single_instance() -> bool:
    global _mutex
    if os.name != "nt":
        return True
    import ctypes
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\" + APP)
    return ctypes.windll.kernel32.GetLastError() != 183


def release_single_instance():
    global _mutex
    if _mutex and os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.CloseHandle(_mutex)
        _mutex = None


def message_box(text: str):
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, TITLE, 0x40)


# ---------------- khay ----------------
COLORS = {"green": (46, 158, 68), "blue": (30, 136, 229), "red": (211, 47, 47), "grey": (130, 130, 130)}


def draw_icon(color: str):
    from PIL import Image, ImageDraw
    s = 64
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, s - 2, s - 2), fill=COLORS[color] + (255,))
    d.polygon([(24, 17), (24, 47), (48, 32)], fill=(255, 255, 255, 255))  # nút phát
    return img


def open_file(p: Path):
    if os.name == "nt":
        subprocess.Popen(["notepad.exe", str(p)])
    else:
        subprocess.Popen(["xdg-open", str(p)])


def run_tray(app: App, first_run: bool):
    import pystray
    icons = {c: draw_icon(c) for c in COLORS}

    def label_pause(_):
        return "Chạy tiếp" if app.pause.is_set() else "Tạm dừng"

    def toggle_pause(icon, _):
        if app.pause.is_set():
            app.pause.clear()
            logging.info("Chạy tiếp")
        else:
            app.pause.set()
            logging.info("Tạm dừng theo yêu cầu")
        refresh()

    def show_status(icon, _):
        icon.notify(app.tooltip().split(": ", 1)[1], TITLE)

    def open_settings(icon, _):
        app.ensure_env()
        open_file(app.env_file)

    def open_log(icon, _):
        if not app.log_file.exists():
            app.log_file.write_text("", encoding="utf-8")
        open_file(app.log_file)

    def toggle_autostart(icon, _):
        try:
            set_autostart(not autostart_on())
        except OSError as e:
            icon.notify(f"Không đổi được: {e}", TITLE)
        icon.update_menu()

    def do_quit(icon, _):
        logging.info("Thoát theo yêu cầu")
        app.quit()

    menu = pystray.Menu(
        pystray.MenuItem(lambda _: app.status_line(), show_status, default=True),
        pystray.MenuItem(lambda _: "Gần nhất: " + (app.last_job or "chưa có"), None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(label_pause, toggle_pause),
        pystray.MenuItem("Xem nhật ký", open_log),
        pystray.MenuItem("Mở cài đặt", open_settings),
        pystray.MenuItem("Tự bật cùng Windows", toggle_autostart, checked=lambda _: autostart_on()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Thoát", do_quit),
    )
    icon = pystray.Icon(APP, icons["grey"], app.tooltip(), menu)

    def refresh():
        try:
            icon.icon = icons[app.color()]
            icon.title = app.tooltip()
            icon.update_menu()
        except Exception:
            pass

    def notify(msg, title=TITLE):
        try:
            icon.notify(msg, title)
        except Exception:
            pass

    app.on_change = refresh
    app.notify = notify
    app.on_quit = icon.stop

    def setup(ic):
        ic.visible = True
        app.start_threads()
        if first_run:
            notify("Đang chạy dưới khay (góc phải dưới màn hình) và sẽ tự bật cùng Windows. Không cần mở lại.")

    icon.run(setup=setup)


def main():
    data = data_dir()
    data.mkdir(parents=True, exist_ok=True)
    if not single_instance():
        message_box("Máy tải TikTok đang chạy rồi. Xem biểu tượng tròn có nút phát ở góc phải dưới màn hình "
                    "(có thể nằm trong mũi tên ^).")
        return
    setup_logging(data / "may_tai.log")
    # ffmpeg.exe đặt cạnh file .exe cũng dùng được
    os.environ["PATH"] = os.pathsep.join([str(HERE), str(data), os.environ.get("PATH", "")])
    os.environ["TIKTOK_TMP"] = str(data / "tmp")
    import ytdlp_update as yu
    used = yu.use_newest(data / "capnhat")
    logging.info("Khởi động %s, yt-dlp %s%s, dữ liệu ở %s", TITLE, used or yu.bundled_version(),
                 " (bản cập nhật)" if used else "", data)
    app = App(data)
    app.ensure_env()
    marker = data / ".da_bat_tu_chay"
    first_run = not marker.exists()
    if first_run and os.name == "nt":
        try:
            set_autostart(True)
            logging.info("Đã thêm vào danh sách chạy cùng Windows")
        except OSError as e:
            logging.warning("Không thêm được vào danh sách chạy cùng Windows: %s", e)
        marker.write_text(time.strftime("%Y-%m-%d %H:%M"), encoding="utf-8")
    elif os.name == "nt" and autostart_value() not in (None, start_command()):
        try:  # thư mục bị chuyển chỗ: sửa lại đường dẫn tự chạy
            set_autostart(True)
        except OSError:
            pass
    try:
        run_tray(app, first_run)
    except Exception:
        logging.exception("Biểu tượng khay bị lỗi, thoát")
    finally:
        app.stop.set()
        app.cycle.set()
        logging.info("Đã thoát")
        logging.shutdown()
        os._exit(0)  # đang tải dở thì không chờ


if __name__ == "__main__":
    main()
