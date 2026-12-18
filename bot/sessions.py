"""Sổ các phiên `claude -p` do bot mở (để đặt tên và thống kê token) và thống kê token thật từ nhật ký phiên Claude Code trên máy
(C:\\Users\\<tên>\\.claude\\projects\\*\\*.jsonl). Chỉ đọc nhật ký, không sửa, không xóa phiên."""
import json
import re
import time
from pathlib import Path

BASE = Path.home() / ".claude" / "projects"


LEDGER = Path(__file__).resolve().parent.parent / "claude_phien.jsonl"  # sổ các phiên do bot mở: mỗi dòng một phiên


def new_session(viec: str, ten: str = "") -> list:
    """Cờ cho `claude -p` mở MỘT phiên có ID biết trước và có tên («bot · <việc> · <tên>», hiện trong lịch sử Claude),
    đồng thời ghi vào sổ claude_phien.jsonl để thống kê token theo việc. ID phiên = phần tử [1]."""
    import uuid
    sid = str(uuid.uuid4())
    name = f"bot · {viec}" + (f" · {re.sub(r'\s+', ' ', ten).strip()[:50]}" if ten else "")
    log_session(sid, viec, name)
    return ["--session-id", sid, "--name", name]


def log_session(sid: str, viec: str, ten: str = ""):
    """Ghi một phiên do bot mở vào sổ."""
    try:
        with LEDGER.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "sid": sid, "viec": viec, "ten": ten}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def usage_stats(days: int = 21) -> dict:
    """Số token THẬT từ nhật ký các phiên Claude Code trên máy (chỉ đọc), làm cơ sở cho cảnh báo «tốn token hơn».
    Mỗi lượt trả lời dedupe theo message.id (một lượt nhiều khối bị ghi nhiều dòng cùng usage).
    «Tải» ≈ input + cache_creation + output + 0,1×cache_read (đọc bộ nhớ đệm rẻ ~10 lần) — ước lượng, không phải công thức hạn mức chính thức."""
    import json as _j
    from datetime import datetime, timedelta, timezone
    since = datetime.now(timezone.utc) - timedelta(days=days)
    turns, per = [], {}
    for f in BASE.glob("*/*.jsonl"):
        try:
            if datetime.fromtimestamp(f.stat().st_mtime, timezone.utc) < since:
                continue
            seen = set()
            with f.open(encoding="utf-8", errors="replace") as fh:
                for ln in fh:
                    if '"usage"' not in ln:
                        continue
                    try:
                        d = _j.loads(ln)
                        m, ts = d.get("message") or {}, d.get("timestamp")
                        u = m.get("usage")
                        if not u or not ts or m.get("id") in seen:
                            continue
                        seen.add(m.get("id"))
                        t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    except Exception:
                        continue
                    if t < since:
                        continue
                    i, cc, cr, o = (u.get("input_tokens") or 0), (u.get("cache_creation_input_tokens") or 0), \
                        (u.get("cache_read_input_tokens") or 0), (u.get("output_tokens") or 0)
                    load = i + cc + o + cr // 10
                    turns.append((t, load))
                    s = per.setdefault(f.parent.name, {"phien": set(), "luot": 0, "tai": 0, "ngu_canh_max": 0, "output": 0})
                    s["phien"].add(f.stem)
                    s["luot"] += 1
                    s["tai"] += load
                    s["output"] += o
                    s["ngu_canh_max"] = max(s["ngu_canh_max"], i + cc + cr)
        except OSError:
            continue
    turns.sort()
    best, j, run = 0, 0, 0
    for t, load in turns:  # cửa sổ trượt 5 giờ nặng nhất = «một phiên 5 giờ» thật của chủ
        run += load
        while turns[j][0] < t - timedelta(hours=5):
            run -= turns[j][1]
            j += 1
        best = max(best, run)
    proj = {k: {"phien": len(v["phien"]), "luot": v["luot"], "tai_tb_moi_luot": v["tai"] // max(v["luot"], 1),
                "ngu_canh_lon_nhat": v["ngu_canh_max"], "tai_tong": v["tai"]} for k, v in per.items()}
    return {"ngay": days, "luot": len(turns), "tai_tong": sum(x[1] for x in turns), "tai_5gio_max": best,
            "du_an": dict(sorted(proj.items(), key=lambda kv: -kv[1]["tai_tong"])[:8])}
