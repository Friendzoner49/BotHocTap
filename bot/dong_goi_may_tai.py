"""Đóng gói Máy tải TikTok thành một thư mục gửi cho người giúp ở Việt Nam: MayTaiTikTok.exe + .env (chỉ 3 dòng cần).

Chạy trên máy Windows có Python (ví dụ máy chạy bot chính), qua dong_goi_may_tai.bat. Kết quả:
    may_tai_dong_goi/MayTaiTikTok.zip
Người giúp giải nén, bấm đúp MayTaiTikTok.exe là xong (không cần cài Python).
Thêm ffmpeg.exe vào gói (để nén clip trên 50 MB, gói nặng thêm khoảng 100 MB):  dong_goi_may_tai.bat ffmpeg
"""
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "may_tai_dong_goi"
PACK = OUT / "MayTaiTikTok"
KEYS = ("TELEGRAM_BOT_TOKEN", "MY_TELEGRAM_ID", "TIKTOK_QUEUE_CHAT")

DOC = """MAY TAI TIKTOK

1. Giai nen ca thu muc nay vao mot cho co dinh, vi du Documents\\MayTaiTikTok
   (dung de trong Downloads roi xoa mat).
2. Bam dup MayTaiTikTok.exe. Xong, khong can lam gi them.

Lan dau Windows co the hien "Windows protected your PC": bam "More info" roi "Run anyway"
(file tu dong goi nen chua co chu ky). Neu phan mem diet virus chan, cho phep file nay.

No chay ngam, khong co cua so. Bieu tuong tron co nut phat o goc phai duoi man hinh
(neu nam trong mui ten ^ thi keo no ra thanh tac vu de luon thay):
  xanh la     = dang chay, cho link
  xanh duong  = dang tai mot clip
  do          = co van de (mat mang, thieu cai dat). Re chuot len de xem
  xam         = dang tam dung
Bam chuot phai vao bieu tuong: Tam dung / Chay tiep, Xem nhat ky, Mo cai dat, Tu bat cung Windows, Thoat.
No tu bat moi khi mo may va tu cap nhat phan tai TikTok moi ngay.

Go bo: chuot phai, bo dau "Tu bat cung Windows", chon Thoat, roi xoa thu muc nay.
File .env chua khoa cua bot: dung gui cho ai khac.
"""


def build_exe():
    import PyInstaller.__main__
    work = ROOT / "build" / "may_tai"
    args = [
        str(ROOT / "bot" / "tiktok_tray.py"),
        "--name", "MayTaiTikTok", "--onefile", "--noconsole", "--noconfirm", "--clean",
        "--paths", str(ROOT / "bot"),
        "--hidden-import", "pystray._win32",
        "--hidden-import", "tiktok", "--hidden-import", "tiktok_worker", "--hidden-import", "ytdlp_update",
        "--collect-all", "curl_cffi",
        "--copy-metadata", "yt-dlp",
        "--distpath", str(work / "dist"), "--workpath", str(work / "tmp"), "--specpath", str(work),
    ]
    if (ROOT / "Logo.ico").exists():
        args += ["--icon", str(ROOT / "Logo.ico")]
    PyInstaller.__main__.run(args)
    return work / "dist" / "MayTaiTikTok.exe"


def read_env(path: Path) -> dict:
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.split(" #", 1)[0].strip().strip('"').strip("'")
    return out


def main(argv):
    exe = build_exe()
    if not exe.exists():
        print("Không thấy MayTaiTikTok.exe sau khi đóng gói, xem lỗi phía trên.")
        return 1
    if PACK.exists():
        shutil.rmtree(PACK)
    PACK.mkdir(parents=True)
    shutil.copy2(exe, PACK / exe.name)

    cfg = read_env(ROOT / ".env")
    missing = [k for k in KEYS if not cfg.get(k)]
    lines = ["# Cài đặt cho Máy tải TikTok (chỉ chứa những gì máy này cần)."]
    lines += [f"{k}={cfg.get(k, '')}" for k in KEYS]
    lines += ["# Tên máy hiện trong Telegram (để trống thì dùng tên máy tính)", "TIKTOK_WORKER_NAME=", ""]
    (PACK / ".env").write_text("\n".join(lines), encoding="utf-8")
    (PACK / "DOC_TRUOC.txt").write_text(DOC, encoding="utf-8-sig")

    if "ffmpeg" in argv:
        for name in ("ffmpeg", "ffprobe"):
            p = shutil.which(name)
            if p:
                shutil.copy(p, PACK / (name + ".exe"))
            else:
                print(f"Không tìm thấy {name} trên máy này (cài bằng: winget install Gyan.FFmpeg), gói sẽ thiếu nó.")

    z = OUT / "MayTaiTikTok.zip"
    z.unlink(missing_ok=True)
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for p in sorted(PACK.rglob("*")):
            f.write(p, Path("MayTaiTikTok") / p.relative_to(PACK))
    print()
    print(f"Xong: {z}  ({z.stat().st_size / 1048576:.0f} MB)")
    if missing:
        print("CHÚ Ý: .env của bot chính còn thiếu " + ", ".join(missing) + " (xem HUONG_DAN_TIKTOK.md, phần 1 và 3).")
        print("Điền vào .env rồi chạy lại, hoặc để người giúp điền sau bằng «Mở cài đặt» trên biểu tượng.")
    print("Gói có khóa của bot: chỉ gửi riêng cho người giúp.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
