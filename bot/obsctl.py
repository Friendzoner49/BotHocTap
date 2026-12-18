"""Dừng ghi hình OBS từ xa qua obs-websocket v5 (có sẵn từ OBS 28). Không cần thư viện mới: dùng `websockets`.
Bật trong OBS: Tools → WebSocket Server Settings → Enable, đặt mật khẩu; chép mật khẩu vào .env: OBS_WS_PASSWORD (tùy chọn OBS_WS_HOST, OBS_WS_PORT).
Mọi lỗi trả về ObsError với câu tiếng Việt sẵn để hiện cho chủ."""
import asyncio
import base64
import hashlib
import json
import os
import uuid

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

TIMEOUT = 8  # giây cho cả một lượt (kết nối + hỏi + trả lời)
AUTH_FAILED = 4009  # WebSocketCloseCode::AuthenticationFailed
_lock = asyncio.Lock()  # hai lần bấm sát nhau chạy lần lượt, không đè nhau


class ObsError(Exception):
    """Lỗi đã viết sẵn cho người dùng."""


def _url() -> str:
    return f"ws://{os.environ.get('OBS_WS_HOST') or '127.0.0.1'}:{os.environ.get('OBS_WS_PORT') or 4455}"


def _auth(password: str, salt: str, challenge: str) -> str:
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


async def _rpc(ws, rtype: str) -> dict:
    rid = uuid.uuid4().hex[:8]
    await ws.send(json.dumps({"op": 6, "d": {"requestType": rtype, "requestId": rid}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("op") == 7 and m["d"].get("requestId") == rid:
            return m["d"]


async def _session(fn):
    """Kết nối, đăng nhập rồi chạy fn(ws). Đổi mọi sự cố thành ObsError."""
    pw = os.environ.get("OBS_WS_PASSWORD", "")
    try:
        async with asyncio.timeout(TIMEOUT):
            async with connect(_url(), open_timeout=TIMEOUT, ping_interval=None) as ws:
                hello = json.loads(await ws.recv())
                ident = {"rpcVersion": 1, "eventSubscriptions": 0}
                au = hello["d"].get("authentication")
                if au:
                    if not pw:
                        raise ObsError("OBS đòi mật khẩu nhưng .env chưa có OBS_WS_PASSWORD.")
                    ident["authentication"] = _auth(pw, au["salt"], au["challenge"])
                await ws.send(json.dumps({"op": 1, "d": ident}))
                m = json.loads(await ws.recv())
                if m.get("op") != 2:
                    raise ObsError("OBS không chấp nhận kết nối.")
                return await fn(ws)
    except ObsError:
        raise
    except ConnectionClosed as e:
        code = e.rcvd.code if e.rcvd else None
        if code == AUTH_FAILED:
            raise ObsError("Sai mật khẩu WebSocket của OBS (kiểm tra OBS_WS_PASSWORD trong .env).")
        raise ObsError("OBS đóng kết nối giữa chừng (có thể OBS vừa tắt). Thử lại.")
    except (TimeoutError, asyncio.TimeoutError):
        raise ObsError("OBS không trả lời kịp. Kiểm tra OBS có đang treo không.")
    except OSError:
        raise ObsError("Không nối được OBS: OBS chưa mở, hoặc chưa bật WebSocket (OBS → Tools → WebSocket Server Settings).")
    except (KeyError, ValueError):
        raise ObsError("OBS trả lời không đúng dạng mong đợi (bản OBS cũ hơn 28?).")


def _fmt_dur(ms) -> str:
    s = int((ms or 0) / 1000)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


async def status() -> str:
    """Câu mô tả OBS đang ghi hay không."""
    async def go(ws):
        d = await _rpc(ws, "GetRecordStatus")
        if not d["requestStatus"]["result"]:
            raise ObsError("OBS báo lỗi khi hỏi trạng thái: " + str(d["requestStatus"].get("comment") or d["requestStatus"].get("code")))
        r = d.get("responseData") or {}
        if not r.get("outputActive"):
            return "OBS đang mở, hiện KHÔNG ghi hình."
        return f"OBS đang ghi hình{' (tạm dừng)' if r.get('outputPaused') else ''}, đã {_fmt_dur(r.get('outputDuration'))}."
    async with _lock:
        return await _session(go)


async def stop_record() -> str:
    """Dừng ghi đúng cách (file được đóng trọn vẹn). Không có bản ghi nào đang chạy → ObsError."""
    async def go(ws):
        d = await _rpc(ws, "GetRecordStatus")
        if not d["requestStatus"]["result"]:
            raise ObsError("OBS báo lỗi khi hỏi trạng thái: " + str(d["requestStatus"].get("comment") or d["requestStatus"].get("code")))
        r = d.get("responseData") or {}
        if not r.get("outputActive"):
            raise ObsError("Không có bản ghi nào đang chạy (có thể đã dừng rồi, hoặc OBS chưa bắt đầu ghi).")
        dur = _fmt_dur(r.get("outputDuration"))
        s = await _rpc(ws, "StopRecord")
        if not s["requestStatus"]["result"]:
            raise ObsError("OBS không dừng được: " + str(s["requestStatus"].get("comment") or s["requestStatus"].get("code")))
        path = (s.get("responseData") or {}).get("outputPath") or ""
        return f"Đã dừng ghi hình (dài {dur})." + (f"\nFile: {path}" if path else "")
    async with _lock:
        return await _session(go)
