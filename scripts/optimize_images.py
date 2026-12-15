"""Shrink large images in images/ and update all references.

Usage (from the repository root):

    python scripts/optimize_images.py

Rules:
- Longest side is capped at MAX_SIDE pixels.
- PNG files over MIN_PNG_KB are converted to JPG when fully opaque, otherwise
  they stay PNG (resized and optimized).
- Small PNGs (diagrams, logos) are left alone unless they exceed MAX_SIDE.
- References in .qmd/.yml/.scss/.html files are rewritten to the new filename.
The script is idempotent: running it again on optimized images changes nothing.
"""
import re
from pathlib import Path
from urllib.parse import quote

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "images"
MAX_SIDE = 1600
MIN_PNG_KB = 150
JPG_QUALITY = 88
TEXT_SUFFIXES = {".qmd", ".yml", ".scss", ".html", ".md"}


def is_opaque(img):
    if img.mode in ("RGB", "L", "P") and "transparency" not in img.info:
        return True
    if img.mode == "RGBA":
        return img.getchannel("A").getextrema()[0] == 255
    return False


def optimize(path):
    img = Image.open(path)
    img.load()
    size_kb = path.stat().st_size / 1024
    resized = max(img.size) > MAX_SIDE
    if resized:
        img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)

    if path.suffix.lower() == ".png" and size_kb > MIN_PNG_KB and is_opaque(img):
        target = path.with_suffix(".jpg")
        img.convert("RGB").save(
            target, "JPEG", quality=JPG_QUALITY, optimize=True, progressive=True
        )
        path.unlink()
        return target
    if resized and path.suffix.lower() == ".png":
        img.save(path, "PNG", optimize=True)
    return path


def rewrite_references(renames):
    for path in ROOT.rglob("*"):
        if path.suffix not in TEXT_SUFFIXES or any(
            part in {"_site", "_publish", ".quarto", ".git"} for part in path.parts
        ):
            continue
        text = path.read_text(encoding="utf-8")
        new = text
        for old, current in renames.items():
            for variant_old, variant_new in (
                (old, current),
                (quote(old), quote(current)),
            ):
                new = new.replace(f"images/{variant_old}", f"images/{variant_new}")
        if new != text:
            path.write_text(new, encoding="utf-8")
            print(f"updated references in {path.relative_to(ROOT)}")


def main():
    renames = {}
    for path in sorted(IMAGES.iterdir()):
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            continue
        before = path.stat().st_size
        result = optimize(path)
        after = result.stat().st_size
        if result.name != path.name:
            renames[path.name] = result.name
        if after != before or result.name != path.name:
            print(f"{path.name} -> {result.name}: {before // 1024} KB -> {after // 1024} KB")
    rewrite_references(renames)


if __name__ == "__main__":
    main()
