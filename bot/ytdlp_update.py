"""Giữ yt-dlp luôn mới trên máy tải TikTok mà người giúp không phải làm gì.

TikTok đổi cách chặn liên tục, yt-dlp ra bản sửa gần như hằng tuần. Bản .exe đóng gói sẵn một yt-dlp cũ, nên:
  - check_and_download(): mỗi ngày hỏi PyPI (pypi.org/pypi/yt-dlp/json) bản mới nhất. Có bản mới hơn thì tải file
    .whl (yt-dlp là Python thuần, một file zip), kiểm tra mã sha256 do PyPI ghi, lưu vào thư mục capnhat/.
  - use_newest(): gọi trước khi import yt_dlp. Nếu trong capnhat/ có bản mới hơn bản đóng gói, nạp yt_dlp từ file đó
    (Python đọc thẳng được mã trong file zip). Bản mới có hiệu lực sau khi chương trình chạy lại.
Chỉ dùng thư viện chuẩn + requests.
"""
import hashlib
import importlib.metadata
import logging
import re
import sys
import zipimport
from pathlib import Path

PYPI = "https://pypi.org/pypi/yt-dlp/json"
WHEEL_RE = re.compile(r"^yt_dlp-([0-9][0-9.]*)-py3-none-any\.whl$")


def _ver(s: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", s or "")[:4]) or (0,)


def bundled_version() -> str:
    """Bản yt-dlp đi kèm chương trình (không tính bản trong capnhat/)."""
    try:
        return importlib.metadata.version("yt-dlp")
    except importlib.metadata.PackageNotFoundError:
        pass
    try:  # PyInstaller có thể không kèm metadata: đọc thẳng từ mã
        from yt_dlp.version import __version__
        return __version__
    except Exception:
        return "0"


def wheels(folder: Path) -> list[tuple[tuple, Path]]:
    out = []
    if folder.is_dir():
        for p in folder.iterdir():
            m = WHEEL_RE.match(p.name)
            if m:
                out.append((_ver(m.group(1)), p))
    return sorted(out)


class _Prefer:
    """Tìm yt_dlp (và mọi mô-đun con) trong file .whl trước mọi chỗ khác, kể cả bản đóng gói trong .exe."""

    def __init__(self, whl: Path):
        self.whl = str(whl)

    def find_spec(self, name, path=None, target=None):
        if name == "yt_dlp":
            return zipimport.zipimporter(self.whl).find_spec(name)
        if name.startswith("yt_dlp.") and path:
            for p in path:
                if str(p).startswith(self.whl):
                    return zipimport.zipimporter(str(p)).find_spec(name)
        return None


def use_newest(folder: Path) -> str | None:
    """Gọi trước lần import yt_dlp đầu tiên. Trả về bản đang dùng từ capnhat/, hoặc None nếu dùng bản đóng gói."""
    if "yt_dlp" in sys.modules:
        return None
    ws = wheels(folder)
    if not ws:
        return None
    ver, whl = ws[-1]
    base = _bundled_without_import()
    if base and ver <= _ver(base):
        return None
    sys.meta_path.insert(0, _Prefer(whl))
    return ".".join(map(str, ver))


def _bundled_without_import() -> str | None:
    try:
        return importlib.metadata.version("yt-dlp")
    except importlib.metadata.PackageNotFoundError:
        return None


def current_version() -> str:
    """Bản yt-dlp đang chạy thật (sau use_newest)."""
    try:
        from yt_dlp.version import __version__
        return __version__
    except Exception:
        return bundled_version()


def check_and_download(folder: Path, running: str, session=None, timeout: float = 60) -> str | None:
    """Có bản mới hơn `running` thì tải về folder, trả về số phiên bản; không có thì None. Lỗi mạng thì ném lỗi."""
    import requests
    s = session or requests.Session()
    r = s.get(PYPI, timeout=timeout)
    r.raise_for_status()
    j = r.json()
    latest = j["info"]["version"]
    if _ver(latest) <= _ver(running):
        return None
    have = wheels(folder)
    if have and have[-1][0] >= _ver(latest):
        return None  # đã tải rồi, chờ chạy lại
    files = [u for u in j.get("urls", []) if WHEEL_RE.match(u.get("filename", ""))]
    if not files:
        return None
    f = files[0]
    want = (f.get("digests") or {}).get("sha256")
    if not want or not f["url"].startswith("https://files.pythonhosted.org/"):
        logging.warning("Bỏ qua bản yt-dlp %s: thông tin tải không như mong đợi", latest)
        return None
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / (f["filename"] + ".part")
    h = hashlib.sha256()
    with s.get(f["url"], timeout=timeout, stream=True) as r2:
        r2.raise_for_status()
        with open(tmp, "wb") as out:
            for chunk in r2.iter_content(1 << 16):
                h.update(chunk)
                out.write(chunk)
    if h.hexdigest() != want:
        tmp.unlink(missing_ok=True)
        raise ValueError("mã kiểm tra của bản yt-dlp mới không khớp, đã bỏ")
    dest = folder / f["filename"]
    tmp.replace(dest)
    for v, p in wheels(folder):  # chỉ giữ bản mới nhất
        if p != dest:
            p.unlink(missing_ok=True)
    logging.info("Đã tải yt-dlp %s, sẽ dùng sau khi chạy lại", latest)
    return latest
