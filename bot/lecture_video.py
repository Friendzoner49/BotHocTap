"""Video bài giảng mới → slide PDF + âm thanh, không dùng AI (0 token). weekly.py gọi TRƯỚC khi quét file mới.
Video nhận: tên kiểu OBS «YYYY-MM-DD HH-MM-SS.mkv|.mp4» nằm trong thư mục môn; buổi đã có pdfs/<ngày>.pdf thì bỏ qua.
Kết quả cạnh video: slides/<ngày>/*.jpg, pdfs/<ngày>.pdf, audio/<ngày>.m4a. Không xoá video (chủ tự xoá).
Lọc khung: chỉ giải mã keyframe; bỏ khung một màu và khung trùng với BẤT KỲ khung đã giữ (dHash 16x16, khoảng cách <= 8).
Đo 17/12/2026 trên 3 buổi Кроссплатформенное: bắt 22/28 khung rác mà AI rà ra, 0 slide thật bị bỏ; còn sót khung desktop đầu/cuối buổi.
Nếu slides/<ngày>/ đã có ảnh (chủ đã lọc tay) thì chỉ đóng PDF từ ảnh đó, không trích lại."""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})[ _].*\.(mkv|mp4)$", re.I)
THRESHOLD = 8  # trên 256 bit; 16 đã bỏ nhầm slide thật khi đo
FLAT = 20      # chênh sáng tối < 20 → khung đen/trắng trơn


def dhash(im: Image.Image) -> int:
    g = im.convert("L").resize((17, 16), Image.LANCZOS)
    px = g.tobytes()  # ảnh L: mỗi điểm một byte
    bits = 0
    for row in range(16):
        for col in range(16):
            bits = (bits << 1) | (px[row * 17 + col + 1] > px[row * 17 + col])
    return bits


def fmt(sec: float) -> str:
    return f"{int(sec // 3600):02d}h{int(sec % 3600 // 60):02d}m{int(sec % 60):02d}s"


def find_videos(course_dir: Path):
    for p in sorted(course_dir.rglob("*")):
        m = NAME.match(p.name)
        if m and p.is_file() and ".claude" not in p.parts and "_cu" not in p.parts:
            yield p, m.group(1)


def extract(video: Path, out_dir: Path):
    tmp = Path(tempfile.mkdtemp(prefix="lv_"))
    try:
        r = subprocess.run(["ffmpeg", "-y", "-skip_frame", "nokey", "-i", str(video), "-vf", "showinfo", "-vsync", "0",
                            "-q:v", "2", str(tmp / "f_%05d.jpg")], capture_output=True, text=True, encoding="utf-8", errors="replace")
        ts = [float(x) for x in re.findall(r"pts_time:(\d+\.?\d*)", r.stderr)]
        frames = sorted(tmp.glob("f_*.jpg"))
        out_dir.mkdir(parents=True, exist_ok=True)
        kept, hashes = 0, []
        for f, t in zip(frames, ts):
            try:
                with Image.open(f) as im:
                    lo, hi = im.convert("L").getextrema()
                    h = dhash(im)
            except Exception:
                continue
            if hi - lo < FLAT or any(bin(h ^ x).count("1") <= THRESHOLD for x in hashes):
                continue
            hashes.append(h)
            dest, k = out_dir / f"{fmt(t)}.jpg", 1
            while dest.exists():  # hai slide trong cùng một giây: không ghi đè
                dest, k = out_dir / f"{fmt(t)}_{k}.jpg", k + 1
            shutil.copy(f, dest)
            kept += 1
        return kept, len(frames)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build_pdf(slide_dir: Path, pdf: Path) -> int:
    files = sorted(slide_dir.glob("*.jpg"))
    if not files:
        return 0
    pdf.parent.mkdir(parents=True, exist_ok=True)
    ims = [Image.open(f).convert("RGB") for f in files]
    ims[0].save(pdf, save_all=True, append_images=ims[1:], resolution=100)
    for im in ims:
        im.close()
    return len(files)


def process(course_dir: Path):
    """Trả (tin nhắn ngắn hoặc '', [đường dẫn âm thanh mới, tương đối với course_dir])."""
    done, audio, errs = [], [], []
    for video, day in find_videos(course_dir):
        base = video.parent
        pdf = base / "pdfs" / f"{day}.pdf"
        if pdf.exists():
            continue
        try:
            sd = base / "slides" / day
            raw = None
            if not (sd.exists() and any(sd.glob("*.jpg"))):
                kept, raw = extract(video, sd)
            n = build_pdf(sd, pdf)
            m4a = base / "audio" / f"{day}.m4a"
            if not m4a.exists():
                m4a.parent.mkdir(exist_ok=True)
                subprocess.run(["ffmpeg", "-y", "-i", str(video), "-vn", "-c:a", "aac", "-b:a", "96k", str(m4a), "-loglevel", "error"],
                               capture_output=True)
            if m4a.exists():
                audio.append(str(m4a.relative_to(course_dir)))
            done.append(f"{base.name} {day}: {n} slide" + (f" (từ {raw} khung)" if raw else ""))
        except Exception as e:
            errs.append(f"{base.name} {day}: lỗi {type(e).__name__}")
    if not done and not errs:
        return "", []
    msg = "Video bài giảng → PDF + âm thanh: " + "; ".join(done + errs) + ". Có thể còn sót khung màn hình desktop đầu/cuối buổi."
    return msg, audio


if __name__ == "__main__":
    import sys
    print(process(Path(sys.argv[1])))
