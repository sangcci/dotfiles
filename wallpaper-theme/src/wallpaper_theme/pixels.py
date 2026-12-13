"""Read an image's pixels with macOS sips, or with Pillow elsewhere."""

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path


def read_pixels(image, size=96):
    """Downscale image and return its pixels as RGB tuples."""
    if shutil.which("sips"):
        return read_pixels_sips(image, size)
    return read_pixels_pillow(image, size)


def read_pixels_pillow(image, size):
    from PIL import Image  # python3-pil on Ubuntu; imported here so macOS needs no Pillow

    with Image.open(image) as img:
        img = img.convert("RGB")
        img.thumbnail((size, size))
        return list(img.getdata())


def read_pixels_sips(image, size):
    """Downscale image with sips and return its pixels as RGB tuples."""
    with tempfile.TemporaryDirectory() as tmp:
        bmp = Path(tmp) / "wallpaper.bmp"
        subprocess.run(
            ["sips", "-Z", str(size), "-s", "format", "bmp", str(image), "--out", str(bmp)],
            check=True,
            capture_output=True,
        )
        return parse_bmp(bmp.read_bytes())


def parse_bmp(data):
    """Return the pixels of an uncompressed 24- or 32-bit BMP as RGB tuples.

    Row order does not matter here: the palette only counts colors.
    """
    offset, _, width, height, _, bits = struct.unpack_from("<IIiiHH", data, 10)
    if bits not in (24, 32):
        raise ValueError(f"unsupported BMP depth: {bits}")
    step = bits // 8
    stride = (width * step + 3) & ~3
    pixels = []
    for row in range(abs(height)):
        start = offset + row * stride
        for col in range(width):
            b, g, r = data[start + col * step : start + col * step + 3]
            pixels.append((r, g, b))
    return pixels
