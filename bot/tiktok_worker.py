"""Máy tải TikTok (chạy ở Việt Nam, hoặc bất cứ máy nào xem được TikTok).

Không nhận tin Telegram (không gọi getUpdates, nên không tranh với bot chính ở Nga). Nó chỉ:
  1. vài giây một lần đọc tin đang ghim trong kênh hàng đợi (TIKTOK_QUEUE_CHAT) để lấy «phiếu việc». Telegram chỉ cho xem
     tin ghim mới nhất, nên máy gom hết: đọc, ghi vào hàng đợi trên máy (hang_doi_tiktok.json), bỏ ghim, đọc tiếp, rồi làm
     theo đúng thứ tự link được gửi (cũ trước, mới sau),
  2. tải clip bằng yt-dlp, nén nếu quá 50 MB,
  3. gửi video thẳng cho chủ bot (MY_TELEGRAM_ID), rồi xóa phiếu,
  4. mỗi phút ghi nhịp tim vào mô tả kênh để bot ở Nga biết máy này đang bật.

Chạy:  python bot/tiktok_worker.py   (cửa sổ dòng lệnh, để thử). Máy của người giúp dùng bản chạy nền dưới khay:
       bot/tiktok_tray.py, đóng gói thành MayTaiTikTok.exe bằng dong_goi_may_tai.bat.
Cần trong .env cạnh thư mục bot/: TELEGRAM_BOT_TOKEN, MY_TELEGRAM_ID, TIKTOK_QUEUE_CHAT; tùy chọn TIKTOK_WORKER_NAME.
Thư viện: xem requirements-tiktok.txt (requests, yt-dlp; ffmpeg để nén clip lớn).
"""
import json
import logging
import os
import threading
import sys
import tempfile
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tiktok  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
POLL = float(os.environ.get("TIKTOK_POLL", "3"))
BEAT_EVERY = 60
MAX_TRIES = 2
SETTLE = float(os.environ.get("TIKTOK_SETTLE", "5"))  # chờ link forward hàng loạt về đủ rồi mới bắt đầu, để đánh số đúng


def load_env(path: Path):
    """Đọc .env (dùng python-dotenv nếu có; không thì tự đọc dòng KEY=VALUE). Biến đã có sẵn trong môi trường được giữ."""
    try:
        from dotenv import load_dotenv
        load_dotenv(path)
        return
    except ImportError:
        pass
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.split(" #", 1)[0].strip().strip('"').strip("'")
        os.environ.setdefault(k.strip(), v)


class Api:
    """Gọi Bot API bằng requests. Không bao giờ in token ra log."""

    def __init__(self, token: str, base: str = "https://api.telegram.org"):
        self.url = f"{base}/bot{token}/"
        self.s = requests.Session()

    def call(self, method: str, data: dict | None = None, files: dict | None = None, timeout: float = 30):
        for _ in range(5):
            try:
                r = self.s.post(self.url + method, data=data, files=files, timeout=timeout)
            except requests.RequestException as e:
                raise ConnectionError(f"{method}: {type(e).__name__}") from None
            try:
                j = r.json()
            except ValueError:
                raise ConnectionError(f"{method}: HTTP {r.status_code}") from None
            if j.get("ok"):
                return j["result"]
            wait = (j.get("parameters") or {}).get("retry_after")
            if wait:  # Telegram bảo chậm lại
                time.sleep(min(int(wait), 60) + 1)
                if files:
                    for f in files.values():
                        f[1].seek(0)
                continue
            raise ApiError(method, j.get("error_code"), j.get("description", ""))
        raise ApiError(method, 429, "quá nhiều lần bị yêu cầu chờ")


class ApiError(Exception):
    def __init__(self, method, code, desc):
        super().__init__(f"{method}: {code} {desc}")
        self.code, self.desc = code, desc


class Worker:
    def __init__(self, api: Api, owner: int, queue: str, name: str, workdir: Path, on_state=None):
        self.api, self.owner, self.queue, self.name, self.dir = api, owner, queue, name, workdir
        self.last_beat = 0.0
        # hàng đợi trên máy, để ngoài thư mục tải (thư mục đó tự xóa file cũ); tắt máy giữa chừng vẫn còn
        self.qfile = Path(workdir).with_name("hang_doi_tiktok.json")
        self.pending: list[dict] = []
        self.batch: dict = {}  # "chat:chủ đề" → số clip đã xong trong đợt đang chạy (để ghi «Clip 3/12»)
        self._load()
        self.last_new = 0.0
        # on_state(kind, text): báo cho biểu tượng dưới khay. kind: ready | busy | done | fail | offline
        self.on_state = on_state or (lambda kind, text="": None)

    def _say(self, kind: str, text: str = ""):
        try:
            self.on_state(kind, text)
        except Exception:  # khay lỗi thì kệ, việc tải vẫn chạy
            logging.exception("on_state")

    # --- nhịp tim ---
    def beat(self, force: bool = False):
        if not force and time.time() - self.last_beat < BEAT_EVERY:
            return
        try:
            self.api.call("setChatDescription", {"chat_id": self.queue, "description": tiktok.make_beat(self.name)})
        except ApiError as e:
            if "not modified" not in e.desc:
                logging.warning("Không ghi được nhịp tim vào mô tả kênh (bot cần quyền «Đổi thông tin kênh»): %s", e.desc)
        self.last_beat = time.time()

    # --- hàng đợi trên máy ---
    def _load(self):
        try:
            d = json.loads(self.qfile.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(d, list):  # dạng cũ
            d = {"pending": d}
        if not isinstance(d, dict):
            return
        self.pending = sorted((x for x in d.get("pending", []) if isinstance(x, dict) and "message_id" in x),
                              key=lambda x: x["message_id"])
        self.batch = {k: v for k, v in (d.get("batch") or {}).items() if isinstance(v, int)}

    def _save(self):
        tmp = self.qfile.with_suffix(".tmp")
        tmp.write_text(json.dumps({"pending": self.pending, "batch": self.batch}, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.qfile)

    # --- đánh số theo từng nơi nhận (mỗi chủ đề trong nhóm clip, hoặc chat riêng) ---
    def target(self, job: dict) -> tuple:
        return job.get("chat") or self.owner, job.get("thread")

    def key(self, job: dict) -> str:
        chat, thread = self.target(job)
        return f"{chat}:{thread or 0}"

    def label(self, job: dict) -> str:
        """«Clip n/m»: n = thứ tự trong đợt, m = số link của đợt biết tới lúc này. Một đợt kéo dài đến khi nơi đó hết link chờ.
        Rỗng nếu không cần đánh số."""
        k = self.key(job)
        done = self.batch.get(k, 0)
        same = sum(1 for x in self.pending if (j := tiktok.parse_job(x.get("text") or "")) and self.key(j) == k)
        total = done + max(same, 1)
        if total == 1 and not job.get("chat"):
            return ""  # chat riêng, chỉ một link: không cần «Clip 1/1»
        return tiktok.clip_label(done + 1, total)

    def _forget(self, mid: int):
        self.pending = [x for x in self.pending if x["message_id"] != mid]
        self._save()

    def collect(self):
        """Gom mọi phiếu đang ghim về hàng đợi trên máy: ghi lại trước, rồi bỏ ghim để thấy phiếu ghim trước đó."""
        have = {x["message_id"] for x in self.pending}
        for _ in range(500):
            chat = self.api.call("getChat", {"chat_id": self.queue})
            msg = chat.get("pinned_message")
            if not msg or not tiktok.parse_job(msg.get("text") or ""):
                break  # hết phiếu (tin ghim khác không phải phiếu thì để yên; đừng ghim tin khác trong kênh này)
            mid = msg["message_id"]
            if mid not in have:
                self.last_new = time.time()
                self.pending.append({"message_id": mid, "text": msg["text"]})
                self.pending.sort(key=lambda x: x["message_id"])
                have.add(mid)
                self._save()
            try:
                self.api.call("unpinChatMessage", {"chat_id": self.queue, "message_id": mid})
            except ApiError as e:
                logging.error("Không bỏ ghim được phiếu %s (bot cần quyền sửa tin trong kênh): %s", mid, e.desc)
                break

    # --- một vòng ---
    def tick(self) -> bool:
        """Xử lý tối đa một phiếu, phiếu cũ nhất trước. Trả về True nếu vừa làm một phiếu (để vòng sau chạy ngay)."""
        self.beat()
        self.collect()
        if self.pending and time.time() - self.last_new < SETTLE:
            return False  # vừa có link mới: chờ thêm vài giây, có thể đang forward hàng loạt
        while self.pending:
            item = self.pending[0]
            job = tiktok.parse_job(item.get("text") or "")
            if job:
                self.handle(item, job)
                return True
            self._forget(item["message_id"])
        return False

    def handle(self, msg: dict, job: dict):
        mid = msg["message_id"]
        url = job["url"]
        label = self.label(job)
        if job["tries"] >= MAX_TRIES:
            self.reply_error(job, "Máy tải đã thử 2 lần mà chưa gửi được (mạng hoặc Telegram lỗi, hoặc máy bị tắt giữa chừng). "
                                  "Đã bỏ link này; gửi lại link nếu vẫn muốn xem.", label)
            self.drop(mid, job)
            self.clear_status(job)
            return
        note = f"⏳ {self.name} {time.strftime('%H:%M:%S')}"
        msg["text"] = msg["text"] + "\n" + note  # đếm số lần thử ngay trên máy, kể cả khi sửa tin trong kênh không được
        self._save()
        try:
            self.api.call("editMessageText", {"chat_id": self.queue, "message_id": mid, "text": msg["text"]})
        except ApiError as e:
            logging.warning("Không đánh dấu được phiếu: %s", e.desc)
        logging.info("Đang tải %s", url)
        self._say("busy", url)
        jobdir = Path(tempfile.mkdtemp(prefix="tt_", dir=self.dir))
        try:
            path, info = tiktok.download(url, jobdir)
            send = tiktok.fit_for_telegram(path, info.get("duration"))
            self.send_video(send, info, job, label)
            logging.info("Đã gửi %s (%.1f MB)", info.get("id"), send.stat().st_size / 1048576)
            self._say("done", f"gửi xong clip {info.get('id') or ''}".strip())
        except tiktok.TikTokError as e:
            logging.info("Không tải được %s: %s", url, e)
            self.reply_error(job, str(e), label)
            self._say("fail", str(e))
        except (ConnectionError, ApiError) as e:
            # mạng hoặc Telegram lỗi khi gửi: để phiếu lại, vòng sau thử tiếp (tối đa MAX_TRIES)
            logging.warning("Lỗi khi gửi, sẽ thử lại: %s", e)
            self._say("offline", f"lỗi khi gửi, sẽ thử lại: {e}")
            return
        except Exception as e:  # lỗi lạ (ffmpeg hỏng, ổ đầy…): báo chủ, bỏ phiếu, không để vòng chạy chết
            logging.exception("Lỗi lạ khi xử lý %s", url)
            self.reply_error(job, f"máy tải gặp lỗi lạ ({type(e).__name__}: {str(e)[:150]}). Gửi lại link để thử lại.", label)
            self._say("crash", f"{type(e).__name__}: {e}")
        finally:
            for p in jobdir.glob("*"):
                try:
                    p.unlink()
                except OSError:
                    pass
            try:
                jobdir.rmdir()
            except OSError:
                pass
        self.drop(mid, job)
        self.clear_status(job)

    def _where(self, job: dict) -> dict:
        chat, thread = self.target(job)
        data = {"chat_id": chat}
        if thread:
            data["message_thread_id"] = str(thread)
        if job.get("reply"):
            data["reply_parameters"] = '{"message_id": %d, "allow_sending_without_reply": true}' % job["reply"]
        return data

    def send_video(self, path: Path, info: dict, job: dict, label: str = ""):
        data = self._where(job)
        cap = tiktok.caption(info, job["url"], job.get("from", ""))
        if label:
            cap = (label + "\n" + cap)[:1024]
            chat, thread = self.target(job)
            link = tiktok.msg_link(chat, job["reply"], thread) if job.get("reply") else None
            if link:  # bấm «Clip 3/12» là về tin chứa link (tin forward); bot ở Nga cũng đọc link này để biết clip thuộc chủ đề nào
                data["caption_entities"] = json.dumps([{"type": "text_link", "offset": 0, "length": len(label), "url": link}])
        data.update(caption=cap, supports_streaming="true")
        for k in ("duration", "width", "height"):
            if info.get(k):
                data[k] = str(int(info[k]))
        with open(path, "rb") as f:
            self.api.call("sendVideo", data, files={"video": (path.name, f, "video/mp4")}, timeout=600)

    def reply_error(self, job: dict, text: str, label: str = ""):
        data = self._where(job)
        head = f"❌ TikTok ({label.lower()})" if label else "❌ TikTok"
        data.update(text=f"{head}: {text}\n{job['url']}", disable_web_page_preview="true")
        try:
            self.api.call("sendMessage", data)
        except (ConnectionError, ApiError) as e:
            logging.warning("Không báo lỗi được cho chủ: %s", e)
        self.clear_status(job)

    def clear_status(self, job: dict):
        """Xóa tin «⏳ Đang nhờ máy ở Việt Nam tải…» mà bot chính đã gửi cho chủ; trong nhóm clip thì gỡ 👀 trên tin forward."""
        if job.get("chat") and job.get("reply") and not job.get("status"):
            try:
                self.api.call("setMessageReaction", {"chat_id": job["chat"], "message_id": job["reply"], "reaction": "[]"})
            except (ConnectionError, ApiError):
                pass
        if job.get("status"):
            try:
                self.api.call("deleteMessage", {"chat_id": self.target(job)[0], "message_id": job["status"]})
            except (ConnectionError, ApiError):
                pass
            job["status"] = None

    def drop(self, mid: int, job: dict | None = None):
        """Xong phiếu: bỏ khỏi hàng đợi trên máy và xóa tin trong kênh (phiếu đã được bỏ ghim lúc gom)."""
        self.pending = [x for x in self.pending if x["message_id"] != mid]
        if job:  # đếm vào đợt; nơi đó hết link chờ thì đợt sau đánh số lại từ 1
            k = self.key(job)
            left = any((j := tiktok.parse_job(x.get("text") or "")) and self.key(j) == k for x in self.pending)
            if left:
                self.batch[k] = self.batch.get(k, 0) + 1
            else:
                self.batch.pop(k, None)
        self._save()
        try:
            self.api.call("deleteMessage", {"chat_id": self.queue, "message_id": mid})
        except (ConnectionError, ApiError) as e:
            logging.warning("Không xóa được phiếu %s trong kênh (bot cần quyền xóa tin): %s", mid, e)

    def run(self, stop: threading.Event | None = None, pause: threading.Event | None = None):
        """Chạy đến khi stop được bật. Khi pause bật thì không đọc kênh, không ghi nhịp tim (bot ở Nga sẽ báo máy tắt)."""
        stop = stop or threading.Event()
        pause = pause or threading.Event()
        tiktok.cleanup(self.dir)
        logging.info("Máy tải TikTok «%s» đang chạy, đọc kênh %s mỗi %.0f giây.", self.name, self.queue, POLL)
        fails, first, was_ready = 0, True, False
        while not stop.is_set():
            if pause.is_set():
                was_ready = False
                stop.wait(1)
                continue
            try:
                if first:
                    self.beat(force=True)
                    first = False
                busy = self.tick()
                fails = 0
                if not busy and not was_ready:
                    self._say("ready")
                was_ready = not busy
            except (ConnectionError, ApiError) as e:
                fails += 1
                was_ready = False
                logging.warning("Lỗi khi đọc kênh (%d): %s", fails, e)
                self._say("offline", str(e))
                busy = False
                stop.wait(min(60, 5 * fails))
            if not busy:
                stop.wait(POLL)


def main():
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    load_env(ROOT / ".env")
    missing = [k for k in ("TELEGRAM_BOT_TOKEN", "MY_TELEGRAM_ID", "TIKTOK_QUEUE_CHAT") if not os.environ.get(k)]
    if missing:
        print("Thiếu trong .env: " + ", ".join(missing) + ". Xem HUONG_DAN_TIKTOK.md.")
        sys.exit(1)
    if not tiktok.ffmpeg_ok():
        logging.warning("Chưa có ffmpeg: clip dưới 50 MB vẫn gửi được, clip to hơn sẽ báo lỗi thay vì nén.")
    workdir = tiktok.default_dir()
    workdir.mkdir(parents=True, exist_ok=True)
    w = Worker(Api(os.environ["TELEGRAM_BOT_TOKEN"], os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org")),
               int(os.environ["MY_TELEGRAM_ID"]), os.environ["TIKTOK_QUEUE_CHAT"].strip(),
               os.environ.get("TIKTOK_WORKER_NAME") or os.environ.get("COMPUTERNAME") or "may-VN", workdir)
    w.run()


if __name__ == "__main__":
    main()
