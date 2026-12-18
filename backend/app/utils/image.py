"""图片缩略图工具。

列表页/卡片只需要几百像素宽的图，用原图（1~2MB）太浪费流量。
上传时或批量补生成时，为每张图片生成一张 JPEG 缩略图，
数据库里的 thumb_url 指向缩略图，url 仍然是原图（详情页和下载用）。
"""

from pathlib import Path

from PIL import Image, ImageOps

# 缩略图长边像素：卡片宽度约 240~320px，480 已覆盖 2 倍屏
THUMB_MAX_SIDE = 480
THUMB_QUALITY = 82

# 已经足够小的图片（尺寸小且体积小）就不重复生成
SMALL_SIDE = 520
SMALL_BYTES = 120 * 1024

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}


def is_image(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_EXTENSIONS


def thumb_path_for(src: Path) -> Path:
    """缩略图与源文件同目录，文件名加 thumb_ 前缀并统一为 .jpg"""
    return src.with_name(f"thumb_{src.stem}.jpg")


def make_thumbnail(
    src: Path,
    max_side: int = THUMB_MAX_SIDE,
    quality: int = THUMB_QUALITY,
) -> Path | None:
    """生成缩略图，返回缩略图路径；非图片、无需生成或失败时返回 None。

    失败时不抛异常，调用方继续用原图即可，保证上传流程不被图片处理拖垮。
    """
    src = Path(src)
    if not src.exists() or not is_image(src):
        return None

    try:
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)

            if (
                im.width <= SMALL_SIDE
                and im.height <= SMALL_SIDE
                and src.stat().st_size <= SMALL_BYTES
            ):
                return None

            im.thumbnail((max_side, max_side), Image.LANCZOS)

            # 透明图（png/webp 的 alpha）铺白底，避免转 JPEG 后背景发黑
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                background = Image.new("RGB", im.size, (255, 255, 255))
                background.paste(im, mask=im.split()[-1])
                im = background
            else:
                im = im.convert("RGB")

            out = thumb_path_for(src)
            im.save(out, "JPEG", quality=quality, optimize=True, progressive=True)

        return out
    except Exception:
        return None
