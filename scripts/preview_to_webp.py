from datetime import datetime
from pathlib import Path
from PIL import Image, ImageOps
from zoneinfo import ZoneInfo

TARGET_RATIO = 16 / 9
MAX_WIDTH = 1280
PREVIEW_DIR = Path("builds/preview")


def next_timestamp_webp_path(preview_dir: Path, prefix: str = "kb-preview") -> Path:
    stamp = datetime.now(ZoneInfo("Europe/Rome")).strftime("%d-%m-%Y-%H%M")
    base = preview_dir / f"{prefix}-{stamp}.webp"
    if not base.exists():
        return base
    n = 2
    while (preview_dir / f"{prefix}-{stamp}-{n:02d}.webp").exists():
        n += 1
    return preview_dir / f"{prefix}-{stamp}-{n:02d}.webp"


def to_16_9_webp(png_path: Path, webp_path: Path) -> None:
    with Image.open(png_path) as img:
        img = ImageOps.exif_transpose(img).convert("RGB")
        w, h = img.size
        current_ratio = w / h

        if current_ratio > TARGET_RATIO:
            new_w = int(round(h * TARGET_RATIO))
            left = (w - new_w) // 2
            img = img.crop((left, 0, left + new_w, h))
        elif current_ratio < TARGET_RATIO:
            new_h = int(round(w / TARGET_RATIO))
            top = (h - new_h) // 2
            img = img.crop((0, top, w, top + new_h))

        if img.width > MAX_WIDTH:
            new_h = int(round(MAX_WIDTH / TARGET_RATIO))
            img = img.resize((MAX_WIDTH, new_h), Image.Resampling.LANCZOS)

        img.save(webp_path, format="WEBP", quality=82, method=6)

    png_path.unlink()


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for png in sorted(PREVIEW_DIR.glob("*.png")):
        if png.is_file():
            target = next_timestamp_webp_path(PREVIEW_DIR)
            to_16_9_webp(png, target)


if __name__ == "__main__":
    main()
