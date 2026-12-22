from pathlib import Path
from PIL import Image, ImageOps

TARGET_RATIO = 16 / 9
MAX_WIDTH = 1920  # 1920x1080; puoi mettere 1280 per 1280x720


def to_16_9_webp(png_path: Path) -> None:
    webp_path = png_path.with_suffix(".webp")

    with Image.open(png_path) as img:
        img = img.convert("RGB")
        w, h = img.size
        current_ratio = w / h

        # Ritaglio centrato senza deformare
        if current_ratio > TARGET_RATIO:
            new_w = int(round(h * TARGET_RATIO))
            left = (w - new_w) // 2
            img = img.crop((left, 0, left + new_w, h))
        elif current_ratio < TARGET_RATIO:
            new_h = int(round(w / TARGET_RATIO))
            top = (h - new_h) // 2
            img = img.crop((0, top, w, top + new_h))

        # Ridimensionamento solo se più largo del limite scelto
        if img.width > MAX_WIDTH:
            new_h = int(round(MAX_WIDTH / TARGET_RATIO))
            img = img.resize((MAX_WIDTH, new_h), Image.Resampling.LANCZOS)

        img = ImageOps.exif_transpose(img)
        img.save(webp_path, format="WEBP", quality=82, method=6)

    png_path.unlink()


def main() -> None:
    for png in Path("builds").rglob("preview/*.png"):
        if png.is_file():
            to_16_9_webp(png)


if __name__ == "__main__":
    main()
