"""图片去重处理 — 微变换避开头条哈希查重"""
import os
import uuid
from pathlib import Path

from PIL import Image, ImageEnhance

from core.logger import get_logger

logger = get_logger("toutiao.img")

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def process_image(src_path: str, output_dir: str = "") -> str:
    """对图片做轻量变换，改变哈希但不影响观感"""
    if not output_dir:
        output_dir = str(OUTPUT_DIR)
    os.makedirs(output_dir, exist_ok=True)

    dst = os.path.join(output_dir, f"img_{uuid.uuid4().hex[:8]}.jpg")
    try:
        img = Image.open(src_path).convert("RGB")
    except Exception as e:
        logger.warning(f"Failed to open image: {e}")
        return src_path

    w, h = img.size

    # 裁切边缘 1.5%
    crop_w, crop_h = int(w * 0.015), int(h * 0.015)
    if crop_w > 10 and crop_h > 10:
        img = img.crop((crop_w, crop_h, w - crop_w, h - crop_h))
        img = img.resize((w, h), Image.LANCZOS)

    # 微调亮度/对比度/锐度
    img = ImageEnhance.Brightness(img).enhance(1.02)
    img = ImageEnhance.Contrast(img).enhance(1.01)
    img = ImageEnhance.Sharpness(img).enhance(1.05)

    img.save(dst, "JPEG", quality=92, optimize=True)
    return dst
