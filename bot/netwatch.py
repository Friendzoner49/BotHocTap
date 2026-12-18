"""Theo dõi kết nối tới Telegram: ghi lúc mất/có lại mạng vào net_state.json (khay hệ thống đọc file này để báo trên PC),
giải thích lỗi bằng tiếng Việt. Không dùng mạng, không dùng AI."""
import json
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "net_state.json"  # gitignore; bot tự ghi, không sửa tay
NOTIFY_MIN = 300  # mất kết nối ngắn hơn (giây) thì chỉ ghi lại, không nhắn (VPN chập chờn 25 giây–2 phút liên tục: nhắn hết thì spam cả đêm)
LIVE_MIN = 300  # đang mất kết nối lâu hơn mức này mới thử nhắn ngay «đang chập chờn»
BEAT = ROOT / "bot_alive.txt"  # nhịp sống: bot ghi giờ mỗi vòng net_loop, CẢ khi mất mạng (khác last_ok chỉ ghi khi có mạng)
OFF = ROOT / "bot_off.json"  # {"at": giờ}: chủ bấm ⏻ Tắt bot; bật máy/bot lại thì tự xóa
OFF_GAP = 45 * 60  # nhịp sống ngắt quãng lâu hơn mức này = máy tắt/ngủ → bỏ các tin gửi trong khoảng đó
_lock = threading.Lock()


def _load() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(d: dict):
    try:
        tmp = STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        tmp.replace(STATE)
    except Exception:
        pass


def is_network(err) -> bool:
    """Lỗi do mạng/máy chủ Telegram (không phải lỗi mã của bot)."""
    names = {c.__name__ for c in type(err).__mro__}
    if names & {"BadRequest", "Forbidden", "ChatMigrated", "RetryAfter", "InvalidToken"}:
        return False  # trong python-telegram-bot các lỗi này là lớp con của NetworkError nhưng KHÔNG phải mất mạng
    s = f"{type(err).__name__} {err}"
    return bool(names & {"NetworkError", "TimedOut", "ConnectError", "ConnectTimeout", "ReadTimeout", "ReadError",
                         "WriteError", "RemoteProtocolError", "ProxyError", "PoolTimeout", "ConnectionError"}) \
        or any(x in s for x in ("Bad Gateway", "Gateway Timeout", "Service Unavailable", "502", "504"))


def explain(err) -> str:
    s = f"{type(err).__name__} {err}" if not isinstance(err, str) else err
    if "Conflict" in s:
        return "Có 2 bản bot cùng chạy (run_bot.bat và khay cùng lúc?)"
    if "Bad Gateway" in s or "502" in s or "Service Unavailable" in s or "Gateway Timeout" in s:
        return "Máy chủ Telegram lỗi tạm thời (Bad Gateway), không phải lỗi máy bạn"
    if "Timeout" in s or "TimedOut" in s or "timed out" in s.lower():
        return "Telegram phản hồi quá lâu (mạng chậm/chập chờn)"
    if "Connect" in s or "NetworkError" in s or "Proxy" in s:
        return "Không kết nối được tới máy chủ Telegram (mạng hoặc VPN rớt, hoặc Telegram bị chặn)"
    return s.split(":")[0][:80]


def mark_fail(err):
    now = time.time()
    with _lock:
        d = _load()
        if not d.get("down_since"):
            d["down_since"] = now
            d["count"] = 0
        d["count"] = d.get("count", 0) + 1
        d["err"] = explain(err)
        d["err_raw"] = type(err).__name__ if not isinstance(err, str) else err[:60]
        d["last_fail"] = now
        _save(d)


def mark_ok():
    """Gọi khi vừa nói chuyện được với Telegram. Trả về đợt mất kết nối vừa kết thúc (dict) nếu có, không thì None."""
    now = time.time()
    with _lock:
        d = _load()
        closed = None
        if d.get("down_since"):
            closed = {"from": d["down_since"], "to": now, "err": d.get("err", ""), "count": d.get("count", 0)}
            d["last_outage"] = closed
            d["history"] = ([closed] + d.get("history", []))[:10]
            d["down_since"] = None
            d["count"] = 0
            _save(d | {"last_ok": now})
        elif now - d.get("last_ok", 0) >= 60:  # không ghi đĩa liên tục
            d["last_ok"] = now
            _save(d)
        return closed


def mark_start():
    with _lock:
        d = _load()
        d["started"] = time.time()
        _save(d)


def beat(now: float = None):
    try:
        BEAT.write_text(str(now or time.time()), encoding="utf-8")
    except Exception:
        pass


def last_beat() -> float:
    try:
        return float(BEAT.read_text(encoding="utf-8").strip())
    except Exception:
        return 0.0


def set_off(on: bool):
    try:
        if on:
            OFF.write_text(json.dumps({"at": time.time()}), encoding="utf-8")
        else:
            OFF.unlink(missing_ok=True)
    except Exception:
        pass


def off_at() -> float:
    try:
        return float(json.loads(OFF.read_text(encoding="utf-8"))["at"])
    except Exception:
        return 0.0


def startup_window(now: float = None):
    """Gọi MỘT lần lúc bot khởi động. Trả về {"from", "to", "why": "button"|"gap"} nếu bot đã tắt (chủ bấm ⏻, hoặc nhịp sống ngắt ≥ OFF_GAP),
    không thì None. Xóa cờ ⏻ (bật lại = muốn dùng bot). Đợt mất mạng còn treo từ trước khi tắt máy được đóng ở nhịp sống cuối,
    để không báo nhầm «mất kết nối 9 giờ» lúc sáng."""
    now = now or time.time()
    btn, hb = off_at(), last_beat()
    set_off(False)
    beat(now)  # ghi nhịp mới NGAY, để vòng net_loop đầu tiên không thấy nhịp cũ rồi mở lại cửa sổ «máy ngủ» lần nữa
    if btn:
        win = {"from": btn, "to": now, "why": "button"}
    elif hb and now - hb >= OFF_GAP:
        win = {"from": hb, "to": now, "why": "gap"}
    else:
        return None
    with _lock:
        d = _load()
        if d.get("down_since"):
            end = max(d["down_since"], min(hb or win["from"], win["from"]))  # đóng đợt mất mạng ở lúc bot ngừng chạy, không kéo qua đêm
            closed = {"from": d["down_since"], "to": end, "err": d.get("err", ""), "count": d.get("count", 0)}
            d["history"] = ([closed] + d.get("history", []))[:10]
            d["down_since"] = None
            d["count"] = 0
            _save(d)
    return win


def off_msg(w: dict, skipped: int) -> str:
    how = "bạn bấm ⏻ Tắt bot" if w["why"] == "button" else "máy tắt hoặc ngủ"
    return (f"🟢 Bot đã bật lại. Bot đã tắt {dur(w['to'] - w['from'])} (từ {hm(w['from'])} đến {hm(w['to'])}, {how}).\n"
            + (f"Đã bỏ qua {skipped} tin/lệnh gửi trong lúc tắt, không làm bù: cần thì gửi lại." if skipped
               else "Không có tin/lệnh nào gửi trong lúc tắt."))


def hm(ts: float) -> str:
    t = time.localtime(ts)
    return time.strftime("%H:%M" if time.strftime("%d%m") == time.strftime("%d%m", t) else "%H:%M %d/%m", t)


def dur(secs: float) -> str:
    m = int(secs // 60)
    return f"{m // 60} giờ {m % 60} phút" if m >= 60 else (f"{m} phút" if m else f"{int(secs)} giây")


def outage_msg(o: dict) -> str:
    return (f"⚠ Bot vừa MẤT KẾT NỐI Telegram từ {hm(o['from'])} đến {hm(o['to'])} ({dur(o['to'] - o['from'])}).\n"
            f"Lý do: {o['err']}.\n"
            "Tin bạn gửi trong lúc mất mạng (máy vẫn bật): Telegram giữ lại và bot đang trả lời bù ngay bây giờ (nếu chưa thấy trả lời, gửi lại). "
            "Nhắc việc bị lỡ sẽ được gửi bù.")


def back_msg(o: dict) -> str:
    return f"🟢 Kết nối Telegram ổn lại lúc {hm(o['to'])} (chập chờn {dur(o['to'] - o['from'])})."


def live_msg(err: str) -> str:
    return (f"🔴 Kết nối Telegram đang chập chờn từ {hm(time.time())}.\nLý do: {err}.\n"
            "Bot vẫn chạy và tự nối lại; khi ổn định sẽ báo lại tổng thời gian.")


def summary() -> str:
    d, now = _load(), time.time()
    out = []
    if d.get("down_since"):
        out.append(f"🔴 Đang mất kết nối Telegram từ {hm(d['down_since'])} ({dur(now - d['down_since'])}): {d.get('err', '')}")
    else:
        out.append("🟢 Kết nối Telegram: tốt" + (f" (kiểm tra gần nhất {hm(d['last_ok'])})" if d.get("last_ok") else ""))
    if d.get("started"):
        out.append(f"Bot chạy từ: {hm(d['started'])}")
    for o in d.get("history", [])[:3]:
        out.append(f"• Mất kết nối {hm(o['from'])} → {hm(o['to'])} ({dur(o['to'] - o['from'])}): {o['err']}")
    return "\n".join(out)
