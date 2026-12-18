"""为已有壁纸批量生成缩略图（可重复执行）。

用法（服务器上）：
    cd /opt/papershare
    ./venv/bin/python scripts/backfill_thumbs.py
"""

import sys
from pathlib import Path

# 让脚本能 import app.*（从 backend 根目录运行时等价）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import UPLOAD_DIR  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models.wallpaper import Wallpaper  # noqa: E402
from app.utils.image import make_thumbnail  # noqa: E402


def local_path(url: str | None) -> Path | None:
    """把 /uploads/xxx.jpg 换成 uploads 目录下的真实路径"""
    if not url:
        return None
    return UPLOAD_DIR / url.rsplit("/", 1)[-1]


def main() -> None:
    db = SessionLocal()
    try:
        rows = db.query(Wallpaper).order_by(Wallpaper.id).all()
        print(f"共 {len(rows)} 条壁纸，开始处理……")

        done = skipped = 0
        for wp in rows:
            src = local_path(wp.url)
            if not src or not src.exists():
                print(f"[跳过] id={wp.id} 原图不存在：{wp.url}")
                skipped += 1
                continue

            current = local_path(wp.thumb_url)
            if current and current.exists() and current.name.startswith("thumb_"):
                print(f"[已有] id={wp.id} {wp.thumb_url}")
                skipped += 1
                continue

            thumb = make_thumbnail(src)
            if not thumb:
                print(f"[保持原图] id={wp.id} 非图片或本身已足够小")
                wp.thumb_url = wp.url
                db.commit()
                skipped += 1
                continue

            wp.thumb_url = f"/uploads/{thumb.name}"
            db.commit()
            done += 1
            print(
                f"[生成] id={wp.id} {wp.url} {src.stat().st_size // 1024}KB"
                f" -> {wp.thumb_url} {thumb.stat().st_size // 1024}KB"
            )

        print(f"完成：新生成 {done} 张，跳过 {skipped} 张")

        print("---- 当前 thumb_url ----")
        for wp in db.query(Wallpaper).order_by(Wallpaper.id).all():
            print(f"id={wp.id} {wp.thumb_url}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
