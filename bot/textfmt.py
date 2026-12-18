"""Dọn Markdown trong chữ AI trả về trước khi gửi Telegram dạng chữ thuần (dùng chung main.py và weekly.py)."""
import re


def plain_md(s: str) -> str:
    """Markdown của AI (Gemini/NotebookLM/Claude) → chữ thường dễ đọc trên Telegram (bot gửi chữ thuần, ký hiệu sẽ hiện thô):
    bỏ **đậm**/*nghiêng*/`mã`/# tiêu đề/đường kẻ ---, gạch đầu dòng * → •, bỏ số trích dẫn kiểu NotebookLM [1, 2]."""
    if not s:
        return s
    t = s.replace("**", "").replace("__", "").replace("`", "")
    t = re.sub(r"^\s{0,3}#{1,6}\s+", "", t, flags=re.M)
    t = re.sub(r"^[ \t]*([-*_])([ \t]*\1){2,}[ \t]*$\n?", "", t, flags=re.M)  # --- *** ___
    t = re.sub(r"^([ \t]*)[*+][ \t]+", r"\1• ", t, flags=re.M)  # * mục → • mục
    t = re.sub(r"(?<![\w*])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![\w*])", r"\1", t)  # *nghiêng*
    t = re.sub(r"[ \t]?\[\d+(?:\s*[,–-]\s*\d+)*\](?!\])", "", t)  # [1] [1, 2] [3-5]; không đụng [[trang]], [01:31]
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()
