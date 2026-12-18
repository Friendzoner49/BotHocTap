"""Dựng wiki/agent/_so-sanh.md từ frontmatter các thẻ trong wiki/agent/: điểm chung, điểm «hợp với tôi» (trọng số ở wiki/concepts/danh-gia-he-thong-agent.md),
độ cũ (quá 90 ngày). Chạy: python bot\\agentmatrix.py"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentscan as A  # noqa: E402

STALE_DAYS = 90
NL = chr(10)


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def weights() -> dict:
    p = A.WIKI / "wiki" / "concepts" / "danh-gia-he-thong-agent.md"
    fm = A.frontmatter(p.read_text(encoding="utf-8")) if p.exists() else {}
    return {k: (_num(v) if _num(v) is not None else 1.0) for k, v in (fm.get("trong-so") or {}).items()}


def load_cards() -> list:
    w, rows = weights(), []
    for f in sorted(A.CARD_DIR.glob("*.md")):
        if f.name.startswith("_"):
            continue
        fm = A.frontmatter(A.read_retry(f))
        if fm.get("type") != "agent-system":
            continue
        d = {k: _num(v) for k, v in (fm.get("diem") or {}).items() if _num(v) is not None}
        chung = sum(d.values()) / len(d) if d else None
        wsum = sum(w.get(k, 1.0) for k in d)
        hop = sum(w.get(k, 1.0) * v for k, v in d.items()) / wsum if d and wsum else None
        try:
            days = (date.today() - date.fromisoformat(fm.get("ngay-danh-gia") or "")).days
        except ValueError:
            days = None
        rows.append({"slug": f.stem, "fm": fm, "d": d, "chung": chung, "hop": hop, "days": days})
    rows.sort(key=lambda r: (r["hop"] is None, -(r["hop"] or 0), r["slug"]))
    return rows


def who(fm: dict) -> str:
    """Ai chấm: mô hình ghi ở thẻ (đường Gemini), thẻ tầng 2 không ghi gì = Claude (skill), tầng 1 = chưa chấm."""
    return fm.get("mo-hinh") or ("claude" if int(fm.get("tang") or 1) >= 2 else "-")


def build() -> Path:
    rows = load_cards()
    f = lambda x: "-" if x is None else f"{x:.1f}"  # noqa: E731
    out = ["---", "type: synthesis", f"updated: {date.today().isoformat()}", "tags: [agent, so-sanh]", "---",
           "# So sánh hệ thống AI Agent", "",
           "> Bảng này do script `bot\\agentmatrix.py` tạo, **đừng sửa tay** (sửa ở từng thẻ rồi chạy lại). Thước đo: [[danh-gia-he-thong-agent]]. "
           "«Chung» = trung bình các chiều đã chấm; «Hợp tôi» = trung bình có trọng số; «n/12» = số chiều đã có điểm. Tầng 1 = mới quét nhanh, chưa chấm. «Chấm bởi» gemini = điểm do Gemini chấm, script đã kiểm câu trích (độ tin thấp hơn claude). ⏰ = đánh giá cũ hơn 90 ngày. **Chỉ so điểm giữa các thẻ cùng «Chấm bởi» và cùng n/12**; khác nguồn hoặc khác số chiều thì điểm chung không so công bằng được. Số đo chạy thật (nếu có) nằm ở trường `kiem-chung-that` của thẻ, tách khỏi điểm.", "",
           "| Hệ thống | Loại | Tầng | Chấm bởi | Sao | Phiên bản | Đã chấm | Chung | Hợp tôi | Khuyến nghị | |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        fm = r["fm"]
        old = "⏰" if r["days"] is not None and r["days"] > STALE_DAYS else ""
        out.append(f"| [[{r['slug']}]] | {fm.get('loai') or '-'} | {fm.get('tang') or '1'} | {who(fm)} | {fm.get('sao') or '-'} | {fm.get('phien-ban') or '-'} | "
                   f"{len(r['d'])}/{len(A.DIMS)} | {f(r['chung'])} | {f(r['hop'])} | {fm.get('khuyen-nghi') or '-'} | {old} |")
    if not rows:
        out.append("| (chưa có thẻ nào) | | | | | | | | | | |")
    scored = [r for r in rows if r["d"]]
    out += ["", "## Điểm từng chiều", "", "| Hệ thống | " + " | ".join(n for _, n in A.DIMS) + " |", "|---|" + "---|" * len(A.DIMS)]
    for r in scored:
        out.append(f"| [[{r['slug']}]] | " + " | ".join(f(r["d"].get(k)) for k, _ in A.DIMS) + " |")
    if not scored:
        out.append("| (chưa có thẻ nào được chấm điểm) |" + " |" * len(A.DIMS))
    p = A.CARD_DIR / "_so-sanh.md"
    A.CARD_DIR.mkdir(parents=True, exist_ok=True)
    A.write_atomic(p, NL.join(out) + NL)
    return p


def summary(n: int = 8) -> str:
    rows = load_cards()
    if not rows:
        return "Chưa có thẻ nào. Dùng /nghiencuu <link GitHub>."
    lines = []
    for r in rows[:n]:
        fm = r["fm"]
        lines.append(f"• {fm.get('ten') or r['slug']} (tầng {fm.get('tang') or 1}): " + (f"chung {r['chung']:.1f}, hợp tôi {r['hop']:.1f}, {len(r['d'])}/12 chiều" if r["d"] else "chưa chấm điểm"))
    return "\n".join(lines)


REC = {"dung": "Nên dùng", "hoc-y-tuong": "Học ý tưởng, không dùng nguyên", "bo": "Bỏ qua", "chua-ro": "Chưa rõ"}


def rubric_rows() -> dict:
    """Bảng «12 chiều (thang 0–5)» của trang thước đo → {tên chiều: (mức 0, mức 3, mức 5)}."""
    p = A.WIKI / "wiki" / "concepts" / "danh-gia-he-thong-agent.md"
    out = {}
    for ln in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []):
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) == 4 and c[0] not in ("Chiều", "---") and not c[0].startswith("-"):
            out[c[0].split(" (")[0].lower()] = tuple(c[1:])
    return out


PROFILE = [("Mã thực sự làm gì", "Repo này làm gì"), ("Ưu và nhược cho trường hợp của tôi", "Hợp / không hợp với bạn"),
           ("Điểm mạnh", "Điểm mạnh"), ("Điểm yếu", "Điểm yếu"), ("Ý tưởng đáng học", "Ý tưởng đáng học"), ("Rủi ro", "Rủi ro"),
           ("Khuyến nghị", "Khuyến nghị"), ("Claude soát", "Claude đã soát lại")]


def card_parts(slug: str) -> tuple:
    """Thẻ → ({tên mục: nội dung}, {tên chiều: (lý do, [bằng chứng])}) để trang HTML có lời giải thích, không chỉ con số."""
    import re
    p = A.CARD_DIR / f"{slug}.md"
    text = A.read_retry(p).replace("\r\n", NL) if p.exists() else ""
    secs = {}
    for blk in text.split(NL + "## ")[1:]:
        title, _, body = blk.partition(NL)
        secs[title.strip()] = body.strip()
    why = {}
    for ln in secs.get("Chấm điểm và bằng chứng", "").splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) == 3 and c[0] not in ("Chiều",) and not c[0].startswith("-"):
            m = re.search(r" \[(?:code|docs)\] ", " " + c[2])
            reason, ev = (c[2][:m.start()].strip(), c[2][m.start():]) if m else (c[2], "")
            evs = [x.strip() for x in re.split(r"; (?=\[(?:code|docs)\])", ev) if x.strip()]
            why[c[0].split(" (")[0].lower()] = (reason, evs)
    return secs, why


def md_inline(s: str, e) -> str:
    import re
    s = e(s.replace("¦", "|"))
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    return re.sub(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]", r"\1", s)


def md_block(s: str, e) -> str:
    out, ul = [], False
    for ln in s.splitlines():
        if ln.startswith("- "):
            if not ul:
                out.append("<ul>")
                ul = True
            out.append(f"<li>{md_inline(ln[2:], e)}</li>")
        elif ln.strip():
            if ul:
                out.append("</ul>")
                ul = False
            out.append(f"<p>{md_inline(ln, e)}</p>")
    return "".join(out) + ("</ul>" if ul else "")


def profiles_html(rows: list, e) -> str:
    out = []
    for r in [r for r in rows if r["d"]]:
        secs, _ = card_parts(r["slug"])
        parts = [f"<h3>{lab}</h3>{md_block(secs[k], e)}" for k, lab in PROFILE if secs.get(k)]
        fm = r["fm"]
        meta = (f'<p class="meta">Chấm bởi {e(who(fm))} · ngày {e(str(fm.get("ngay-danh-gia") or "?"))} · {e(str(fm.get("phien-ban") or "chưa rõ phiên bản"))}'
                f' · <a href="{e(fm.get("url") or "")}">GitHub</a> · thẻ wiki/agent/{e(r["slug"])}.md</p>')
        out.append(f'<details class="pf" open id="pf-{e(r["slug"])}"><summary>{e(fm.get("ten") or r["slug"])}</summary>{meta}{"".join(parts)}</details>')
    return "".join(out)


def quick_html(rows: list, e) -> str:
    """Khuyến nghị nhanh: gom hệ thống đã chấm theo Dùng / Học ý tưởng / Bỏ, kèm điểm «hợp tôi» và «chung»."""
    f = lambda x: "–" if x is None else f"{x:.1f}"  # noqa: E731
    groups = {}
    for r in [r for r in rows if r["d"]]:
        groups.setdefault(r["fm"].get("khuyen-nghi") or "chua-ro", []).append(r)
    out = []
    for k in ("dung", "hoc-y-tuong", "bo", "chua-ro"):
        if k in groups:
            items = "; ".join(f'<a href="#pf-{e(r["slug"])}">{e(r["fm"].get("ten") or r["slug"])}</a> (hợp tôi {f(r["hop"])}, chung {f(r["chung"])})' for r in groups[k])
            out.append(f'<p class="grp"><b>{e(REC[k])}:</b> {items}</p>')
    chua = [r for r in rows if not r["d"]]
    if chua:
        out.append('<p class="grp"><b>Mới quét nhanh, chưa chấm:</b> ' + ", ".join(e(r["fm"].get("ten") or r["slug"]) for r in chua) + "</p>")
    return "".join(out) or "<p>Chưa có hệ thống nào.</p>"


def ideas_html(rows: list, e) -> str:
    """Mọi mục «Ý tưởng đáng học» của các thẻ gom vào một chỗ, để đọc một lượt khi nghiên cứu."""
    out = []
    for r in [r for r in rows if r["d"]]:
        secs, _ = card_parts(r["slug"])
        if secs.get("Ý tưởng đáng học"):
            out.append(f'<details class="pf" open><summary>{e(r["fm"].get("ten") or r["slug"])}</summary>{md_block(secs["Ý tưởng đáng học"], e)}</details>')
    return "".join(out) or "<p>Chưa có ý tưởng nào được ghi.</p>"


def chart_html(rows: list, e) -> str:
    """Biểu đồ thanh ngang: mỗi chiều một khối, mỗi hệ thống một thanh dài theo điểm/5, kèm tiêu chí mức 0/3/5;
    cột phải là lý do chấm + bằng chứng (file:dòng) lấy từ thẻ."""
    rb, scored, out = rubric_rows(), [r for r in rows if r["d"]], []
    whys = {r["slug"]: card_parts(r["slug"])[1] for r in scored}
    for k, n in A.DIMS:
        bars, notes = [], []
        for r in scored:
            reason, evs = whys[r["slug"]].get(n.split(" (")[0].lower(), ("", []))
            if reason or evs:
                ev = "".join(f"<li>{md_inline(x, e)}</li>" for x in evs)
                notes.append(f'<div class="why"><b>{e(r["fm"].get("ten") or r["slug"])}:</b> {md_inline(reason, e)}'
                             + (f'<details><summary>Bằng chứng trong mã ({len(evs)})</summary><ul>{ev}</ul></details>' if evs else "") + "</div>")
        for r in scored:
            name = e(r["fm"].get("ten") or r["slug"])
            v = r["d"].get(k)
            if v is None:
                bars.append(f'<div class="br"><span class="bn">{name}</span><span class="miss">chưa đủ bằng chứng để chấm</span></div>')
            else:
                bars.append(f'<div class="br"><span class="bn">{name}</span><span class="bt"><span class="bf s{int(v)}" style="width:{v / 5 * 100:.0f}%"></span></span>'
                            f'<b class="bv">{v:g}/5</b></div>')
        c = rb.get(n.split(" (")[0].lower())
        crit = f'<div class="cr">0: {e(c[0])} · 3: {e(c[1])} · 5: {e(c[2])}</div>' if c else ""
        out.append(f'<div class="dim"><div class="dl"><div class="dn">{e(n)}</div>{"".join(bars)}{crit}</div>'
                   f'<div class="dr">{"".join(notes) or "<i>(thẻ chưa ghi lý do)</i>"}</div></div>')
    return "".join(out) if scored else "<p>Chưa có hệ thống nào được chấm điểm.</p>"


def build_html() -> Path:
    """Bảng so sánh đầy đủ (12 chiều, Telegram không hiện nổi) thành một file HTML tự chứa để mở trên điện thoại/laptop."""
    import html
    e = html.escape
    rows = load_cards()
    f = lambda x: "–" if x is None else f"{x:.1f}"  # noqa: E731
    head = "".join(f"<th>{e(n.split(' (')[0])}</th>" for _, n in A.DIMS)
    body = []
    for r in rows:
        fm = r["fm"]
        cells = "".join(f'<td class="n s{int(r["d"][k])}">{int(r["d"][k])}</td>' if k in r["d"] else '<td class="n">–</td>' for k, _ in A.DIMS)
        old = " ⏰" if r["days"] is not None and r["days"] > STALE_DAYS else ""
        body.append(f'<tr><td><a href="{e(fm.get("url") or "")}">{e(fm.get("ten") or r["slug"])}</a>{old}<br><small>{e(fm.get("loai") or "-")} · tầng '
                    f'{e(fm.get("tang") or "1")} · {e(who(fm))}</small></td><td class="n"><b>{f(r["hop"])}</b></td><td class="n">{f(r["chung"])}</td>'
                    f'<td>{e(REC.get(fm.get("khuyen-nghi") or "", fm.get("khuyen-nghi") or "-"))}</td>{cells}</tr>')
    page = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>So sánh AI Agent</title><style>
:root{{--bg:#fff;--fg:#1d2330;--mut:#667085;--line:#e4e7ec;--soft:#eef2f8;--acc:#2f6fdb}}
@media (prefers-color-scheme:dark){{:root{{--bg:#14171c;--fg:#e6e8eb;--mut:#98a2b3;--line:#2a2f37;--soft:#1e232b;--acc:#6ea0ff}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
main{{padding:16px}} h1{{font-size:20px}} .tw{{overflow-x:auto}} table{{border-collapse:collapse;font-size:13px}}
td,th{{border-top:1px solid var(--line);padding:6px;text-align:left;vertical-align:top}} th{{font-weight:600;font-size:12px}}
td.n{{text-align:center}} a{{color:var(--acc)}} small,p{{color:var(--mut)}}
.s0,.s1{{background:#f3d6d6;color:#1d2330}} .s2{{background:#f6e7c8;color:#1d2330}} .s3{{background:#e9eef6;color:#1d2330}}
.s4{{background:#d3e6d6;color:#1d2330}} .s5{{background:#b9dcc0;color:#1d2330}}
h2{{font-size:16px;margin-top:28px}} .lg span{{display:inline-block;padding:2px 8px;margin:2px;border-radius:4px;font-size:12px}}
.dim{{border-top:1px solid var(--line);padding:12px 0;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:24px}}
@media (max-width:760px){{.dim{{grid-template-columns:1fr;gap:8px}}}}
.dn{{font-weight:600;margin-bottom:4px}} .dr{{font-size:13px}} .why{{margin-bottom:8px;overflow-wrap:anywhere}} .why details{{color:var(--mut);font-size:12px}}
code{{background:var(--soft);padding:0 3px;border-radius:3px;font-size:12px;overflow-wrap:anywhere}}
.pf{{border:1px solid var(--line);border-radius:8px;padding:8px 14px;margin:8px 0;max-width:1100px}} .pf summary{{font-weight:600;font-size:15px;cursor:pointer}}
.pf h3{{font-size:14px;margin:12px 0 2px}} .pf p,.pf li{{color:var(--fg);overflow-wrap:anywhere}} .pf ul{{margin:4px 0;padding-left:20px}}
.br{{display:flex;align-items:center;gap:8px;margin:3px 0}} .bn{{width:150px;flex:none;font-size:12px;color:var(--mut);overflow-wrap:anywhere}}
.bt{{flex:1;height:14px;background:var(--soft);border-radius:3px;overflow:hidden}} .bf{{display:block;height:100%}}
.bf.s3{{background:#a9bcdc}} .bf.s4{{background:#86c294}} .bf.s5{{background:#4fa565}} .bf.s2{{background:#e3b860}} .bf.s0,.bf.s1{{background:#d98080}}
.bv{{width:34px;text-align:right;font-size:12px}} .miss{{font-size:12px;color:var(--mut);font-style:italic}} .cr{{font-size:12px;color:var(--mut);margin-top:4px}}
.nv{{margin:6px 0 14px;font-size:13px}} .nv a{{margin-right:10px}} .meta{{font-size:12px;margin:2px 0 8px}} .grp{{margin:4px 0;color:var(--fg)}}
</style></head><body><main><h1>So sánh hệ thống AI Agent</h1>
<nav class="nv"><a href="#nhanh">Khuyến nghị nhanh</a><a href="#tong">Bảng tổng</a><a href="#ho-so">Hồ sơ từng hệ thống</a><a href="#y-tuong">Ý tưởng đáng học</a><a href="#bieu-do">Biểu đồ từng chiều</a></nav>
<p>Dựng {date.today().isoformat()} từ wiki/agent. <b>Thang điểm 0–5</b> cho mỗi chiều (0 = gần như không có, 3 = có ở mức cơ bản, 5 = đầy đủ và tốt nhất; tiêu chí cụ thể ghi dưới từng chiều trong biểu đồ).
«Chung» = trung bình các chiều đã chấm; «Hợp tôi» = trung bình có trọng số theo nhu cầu riêng (cũng trên 5); «–» = chưa đủ bằng chứng để chấm, không tính vào trung bình.
Chấm bởi gemini/openrouter = AI miễn phí chấm, script đã kiểm câu trích có thật trong mã; «+claude» = AI miễn phí chấm rồi Claude soát và gộp thành một bản; claude = đã đọc mã bằng Claude.</p>
<p class="lg">Màu: <span class="s1">0–1 yếu</span><span class="s2">2 hạn chế</span><span class="s3">3 cơ bản</span><span class="s4">4 tốt</span><span class="s5">5 rất tốt</span></p>
<h2 id="nhanh">Khuyến nghị nhanh</h2>
{quick_html(rows, e)}
<h2 id="tong">Bảng tổng (điểm trên 5)</h2>
<div class="tw"><table><tr><th>Hệ thống</th><th>Hợp tôi /5</th><th>Chung /5</th><th>Khuyến nghị</th>{head}</tr>{"".join(body)}</table></div>
<h2 id="ho-so">Hồ sơ từng hệ thống</h2>
<p>Lấy từ thẻ wiki/agent/&lt;tên&gt;.md. Bot đọc cùng các thẻ này, nên hỏi bot (vd «Understand-Anything hợp với tôi ở điểm nào?») sẽ dựa trên nội dung dưới đây; muốn hỏi sâu vào mã thì gửi lại link bằng /nghiencuu rồi bấm 💬 Hỏi tiếp về mã.</p>
{profiles_html(rows, e)}
<h2 id="y-tuong">Ý tưởng đáng học (gộp từ mọi hệ thống)</h2>
{ideas_html(rows, e)}
<h2 id="bieu-do">Biểu đồ từng chiều (thang 0–5) và vì sao được điểm đó</h2>
{chart_html(rows, e)}
</main></body></html>"""
    out = A.ROOT / "bao_cao_agent"
    out.mkdir(exist_ok=True)
    p = out / "so-sanh.html"
    A.write_atomic(p, page)
    return p


if __name__ == "__main__":
    print(build())
    print(build_html())  # file tổng so-sanh.html (cũng dựng mỗi lần chạy agentcode.py)
