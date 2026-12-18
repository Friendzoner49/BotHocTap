"""Bài test mục 4 (Groq): gửi N câu hỏi chữ tới Groq và Gemini, so thời gian trả lời (ms).

Chạy: .venv\\Scripts\\python.exe -X utf8 bot\\do_groq.py [N=50] [--chi-groq]
Cần GROQ_API_KEY trong .env (console.groq.com, gói miễn phí). GROQ_MODEL tùy chọn.
Câu hỏi lấy từ answer_cache.json (chỉ đọc), thiếu thì lặp lại. Không ghi gì vào dữ liệu bot."""
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bot"))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")
GROQ_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = os.environ.get("GROQ_MODEL") or "openai/gpt-oss-120b"
GEM_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK = ["Giải thích ngắn gọn khái niệm RAG là gì", "Liệt kê 3 cách tiết kiệm token khi dùng AI",
            "Phân biệt TCP và UDP trong 3 câu", "Đệ quy là gì, cho ví dụ ngắn", "Tóm tắt định luật Ohm"]


def questions(n: int) -> list[str]:
    qs = []
    try:
        d = json.loads((ROOT / "answer_cache.json").read_text(encoding="utf-8"))
        qs = [v["q"] for v in d.values() if v.get("q")]
    except Exception:
        pass
    qs = qs or FALLBACK
    return [qs[i % len(qs)] for i in range(n)]


def groq(q: str) -> str:
    body = {"model": GROQ_MODEL, "messages": [{"role": "user", "content": q}], "max_tokens": 400}
    req = urllib.request.Request(GROQ_URL + "/chat/completions", json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + os.environ["GROQ_API_KEY"],
                                  "Content-Type": "application/json", "User-Agent": "bot-test"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"]


def groq_models() -> str:
    req = urllib.request.Request(GROQ_URL + "/models", headers={"Authorization": "Bearer " + os.environ["GROQ_API_KEY"],
                                                                "User-Agent": "bot-test"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return ", ".join(sorted(m["id"] for m in json.loads(r.read())["data"]))


def bench(name, fn, qs, pause):
    ms, errs = [], {}
    for i, q in enumerate(qs, 1):
        t = time.perf_counter()
        try:
            fn(q)
            ms.append((time.perf_counter() - t) * 1000)
        except Exception as e:
            code = getattr(e, "code", None) or type(e).__name__
            errs[str(code)] = errs.get(str(code), 0) + 1
            if code == 404 and name == "Groq":
                print("Model", GROQ_MODEL, "không có. Đặt GROQ_MODEL bằng một trong:", groq_models())
                break
        print(f"\r{name}: {i}/{len(qs)}", end="", flush=True)
        time.sleep(pause)
    print()
    if ms:
        print(f"{name}: {len(ms)} đạt, TB {statistics.mean(ms):.0f} ms, trung vị {statistics.median(ms):.0f} ms, "
              f"chậm nhất {max(ms):.0f} ms; lỗi {errs or 0}")
    else:
        print(f"{name}: không câu nào đạt; lỗi {errs}")
    return ms


def main():
    n = int(next((a for a in sys.argv[1:] if a.isdigit()), 50))
    if not os.environ.get("GROQ_API_KEY"):
        sys.exit("Chưa có GROQ_API_KEY trong .env (tạo miễn phí ở console.groq.com).")
    qs = questions(n)
    g = bench("Groq", groq, qs, 2.1)  # gói miễn phí ~30 lượt/phút
    if "--chi-groq" in sys.argv:
        return
    import gemkeys
    pool = gemkeys.Pool(90_000)
    m = bench("Gemini", lambda q: pool.models.generate_content(model=GEM_MODEL, contents=q).text, qs, 4.1)
    if g and m:
        print(f"Groq nhanh hơn Gemini {statistics.median(m) / statistics.median(g):.1f} lần (theo trung vị).")


if __name__ == "__main__":
    main()
