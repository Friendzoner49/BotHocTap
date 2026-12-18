"""Chọn đường tới Telegram: trạm chuyển tiếp Cloudflare (TELEGRAM_RELAY trong .env) hoặc thẳng api.telegram.org.
Không in token ra log."""
import logging
import os

import httpx

DIRECT = "https://api.telegram.org"


def relay() -> str:
    return os.environ.get("TELEGRAM_RELAY", "").strip().rstrip("/")


def bases() -> list:
    """Thứ tự thử: trạm (nếu có) rồi đường thẳng."""
    r = relay()
    return [r, DIRECT] if r and r != DIRECT else [DIRECT]


def probe(base: str, token: str, timeout: float = 8) -> bool:
    try:
        r = httpx.get(f"{base}/bot{token}/getMe", timeout=timeout)
        return r.status_code == 200 and r.json().get("ok") is True
    except Exception:
        return False


def choose(token: str) -> str:
    """Gọi MỘT lần lúc bot khởi động. Trạm chạy được → dùng trạm; trạm hỏng mà đường thẳng được → đường thẳng;
    cả hai hỏng (mất mạng hẳn) → vẫn dùng trạm (thường ổn định hơn khi VPN rớt)."""
    bs = bases()
    for b in bs:
        if probe(b, token):
            logging.info("Telegram: dùng %s", "trạm chuyển tiếp" if b != DIRECT else "đường thẳng api.telegram.org")
            return b
    logging.warning("Telegram: chưa thử được đường nào (mất mạng?), tạm dùng %s",
                    "trạm chuyển tiếp" if bs[0] != DIRECT else "đường thẳng")
    return bs[0]
