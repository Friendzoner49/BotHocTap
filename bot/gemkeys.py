"""Nhiều key Gemini: GEMINI_API_KEY + GEMINI_API_KEYS (thêm key, cách nhau dấu phẩy).

Gặp 429 (hết lượt) ở một key → key đó nghỉ với đúng mô hình vừa gọi, thử ngay key kế tiếp.
Mọi key đều hết lượt → ném lỗi 429 cuối cùng như cũ (gem_ask vẫn hạ xuống mô hình nhẹ).
Chỉ một key thì hành vi y hệt genai.Client thường.
Lượt miễn phí tính theo DỰ ÁN Google, nên mỗi key phải thuộc một dự án khác nhau.
Gemini hết lượt mọi key / quá tải / chặn vùng → hỏi Groq (GROQ_API_KEY), rồi từng model OPENROUTER_MODEL
(chỉ tin chữ; có ảnh/file hoặc dự phòng cũng lỗi thì báo lỗi Gemini như cũ)."""
import json
import logging
import os
import threading
import time
import urllib.request

from google import genai
from google.genai import types

GROQ_DEFAULT = "openai/gpt-oss-120b"
COOL = 60 # giây nghỉ của cặp (key, mô hình) sau 429; hết lượt ngày thì lần thử lại chỉ tốn 1 lỗi nhanh


def keys() -> list[str]:
    out = []
    for k in (os.environ.get("GEMINI_API_KEY", "") + "," + os.environ.get("GEMINI_API_KEYS", "")).split(","):  # cả hai biến đều nhận nhiều key cách dấu phẩy
        k = k.strip()
        if k and k not in out:
            out.append(k)
    return out


def is_quota(e: Exception) -> bool:
    return "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e)


def is_fallback(e: Exception) -> bool:
    """Lỗi mà Groq gánh thay được: hết lượt ở mọi key, quá tải tạm thời, bị chặn theo vùng (VPN)."""
    s = str(e)
    return is_quota(e) or any(x in s for x in ("503", "UNAVAILABLE", "504", "DEADLINE", "overloaded", "location is not supported"))


class _Reply:
    def __init__(self, text):
        self.text = text


def _text_of(parts):
    out = []
    for p in parts:
        if isinstance(p, str):
            out.append(p)
        elif getattr(p, "inline_data", None) or getattr(p, "file_data", None):
            return None
        elif getattr(p, "text", None):
            out.append(p.text)
    return "\n".join(out)


def to_messages(contents, cfg):
    """contents/config của Gemini → messages kiểu OpenAI. Có ảnh/file → None."""
    msgs = []
    sys_ = getattr(cfg, "system_instruction", None) if cfg else None
    if sys_:
        msgs.append({"role": "system", "content": sys_ if isinstance(sys_, str) else (_text_of(getattr(sys_, "parts", [sys_])) or "")})
    for c in contents if isinstance(contents, list) else [contents]:
        if isinstance(c, str):
            msgs.append({"role": "user", "content": c})
            continue
        t = _text_of(getattr(c, "parts", None) or [c])
        if t is None:
            return None
        msgs.append({"role": "assistant" if getattr(c, "role", "user") == "model" else "user", "content": t})
    return msgs


def backups() -> list[tuple[str, str, str, str]]:
    """(tên, url, key, model) theo thứ tự thử: Groq (nhanh ~1 s) rồi từng model OpenRouter (chậm ~8 s)."""
    out = []
    if os.environ.get("GROQ_API_KEY"):
        out.append(("Groq", "https://api.groq.com/openai/v1/chat/completions", os.environ["GROQ_API_KEY"],
                    os.environ.get("GROQ_MODEL") or GROQ_DEFAULT))
    if os.environ.get("OPENROUTER_API_KEY"):
        for m in os.environ.get("OPENROUTER_MODEL", "").split(","):
            if m.strip():
                out.append(("OpenRouter", "https://openrouter.ai/api/v1/chat/completions", os.environ["OPENROUTER_API_KEY"], m.strip()))
    return out


def chat(url, key, model, msgs, cfg=None, timeout=90) -> str:
    body = {"model": model, "messages": msgs}
    if cfg is not None and getattr(cfg, "response_mime_type", None) == "application/json":
        body["response_format"] = {"type": "json_object"}
    if cfg is not None and getattr(cfg, "temperature", None) is not None:
        body["temperature"] = cfg.temperature
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "bot"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        t = json.loads(r.read())["choices"][0]["message"]["content"] or ""
    if not t.strip():
        raise ValueError("trả lời rỗng")
    return t


class _Models:
    def __init__(self, pool):
        self._pool = pool

    def generate_content(self, *args, **kw):
        return self._pool.call("generate_content", *args, **kw)


class Pool:
    def __init__(self, timeout_ms: int):
        ks = keys()
        if not ks:
            raise KeyError("GEMINI_API_KEY")
        self.clients = [genai.Client(api_key=k, http_options=types.HttpOptions(timeout=timeout_ms)) for k in ks]
        self.cur = 0
        self.cool: dict[tuple[int, str], float] = {}
        self.lock = threading.Lock()
        self.models = _Models(self)

    def call(self, name, *args, **kw):
        try:
            return self._gemini(name, *args, **kw)
        except Exception as e:
            bk = backups()
            if not bk or not is_fallback(e):
                raise
            msgs = to_messages(kw.get("contents", args[1] if len(args) > 1 else ""), kw.get("config"))
            if msgs is None:  # có ảnh/file: dự phòng chỉ đọc chữ
                raise
            for who, url, key, model in bk:
                try:
                    t = chat(url, key, model, msgs, kw.get("config"))
                except Exception as g:
                    logging.warning("%s %s dự phòng lỗi: %s", who, model, getattr(g, "code", None) or type(g).__name__)
                    continue
                logging.info("Gemini lỗi (%s) → %s %s trả lời thay", type(e).__name__, who, model)
                return _Reply(t)
            raise e

    def _gemini(self, name, *args, **kw):
        model = str(kw.get("model") or (args[0] if args else ""))
        n = len(self.clients)
        with self.lock:
            order = [(self.cur + s) % n for s in range(n)]
            now = time.time()
            ready = [i for i in order if self.cool.get((i, model), 0) <= now]
            order = ready or order[:1]  # tất cả đang nghỉ → vẫn thử key hiện tại
        last = None
        for i in order:
            try:
                r = getattr(self.clients[i].models, name)(*args, **kw)
                if i != self.cur:
                    with self.lock:
                        self.cur = i
                    logging.info("Gemini: chuyển sang key số %d/%d", i + 1, n)
                return r
            except Exception as e:
                if not is_quota(e) or n == 1:
                    raise
                last = e
                with self.lock:
                    self.cool[(i, model)] = time.time() + COOL
                logging.warning("Gemini: key số %d/%d hết lượt với %s", i + 1, n, model)
        raise last
