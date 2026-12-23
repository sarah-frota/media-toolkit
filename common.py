"""Shared helpers for Media Toolkit."""
import argparse
import io
from pathlib import Path

from PIL import Image, ImageOps

SOURCE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def build_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("input", type=Path, help="image file or folder")
    parser.add_argument("-o", "--output", type=Path, default=Path("output"), help="output folder")
    return parser


def find_images(source: Path, extensions=SOURCE_EXTENSIONS) -> list[Path]:
    if not source.exists():
        raise SystemExit(f"Not found: {source}")
    files = [source] if source.is_file() else sorted(source.iterdir())
    matches = [f for f in files if f.is_file() and f.suffix.lower() in extensions]
    if not matches:
        raise SystemExit("No supported files found.")
    return matches


def output_path(folder: Path, source: Path, suffix: str = "", extension: str = ".webp") -> Path:
    """Return a free path, so existing files are never overwritten."""
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{source.stem}{suffix}{extension}"
    number = 2
    while target.exists():
        target = folder / f"{source.stem}{suffix}-{number}{extension}"
        number += 1
    return target


def load_image(path: Path) -> Image.Image:
    """Open a still image, apply its EXIF rotation and normalize the color mode."""
    with Image.open(path) as image:
        if getattr(image, "is_animated", False):
            raise ValueError("animated file, use convert-gif-to-animated-webp.py")
        image = ImageOps.exif_transpose(image)
        transparent = "A" in image.getbands() or "transparency" in image.info
        clean = image.convert("RGBA" if transparent else "RGB")
    clean.info.clear()  # drops EXIF, XMP and other metadata
    return clean


def encode_webp(image: Image.Image, quality: int = 82, lossless: bool = False) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, "WEBP", quality=quality, lossless=lossless, method=6)
    return buffer.getvalue()


def report(source: Path, target: Path) -> None:
    before, after = source.stat().st_size, target.stat().st_size
    change = (after - before) / before * 100 if before else 0
    print(f"{source.name} -> {target.name}  {before / 1024:.1f} KB -> {after / 1024:.1f} KB ({change:+.1f}%)")


def process_each(files, action) -> None:
    """Run an action on every file and keep going when one of them fails."""
    failures = 0
    for file in files:
        try:
            action(file)
        except Exception as error:
            failures += 1
            print(f"[error] {file.name}: {error}")
    if failures:
        raise SystemExit(f"{failures} file(s) failed.")
