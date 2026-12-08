"""Shared helpers for the wallpaper_theme tests."""

import struct
import tempfile
import unittest
from pathlib import Path


def make_bmp(rows, bits=24, top_down=False):
    """Encode rows of (r, g, b) pixels as an uncompressed BMP."""
    height, width = len(rows), len(rows[0])
    step = bits // 8
    stride = (width * step + 3) & ~3
    body = b""
    for row in rows if top_down else reversed(rows):
        line = b"".join(bytes((b, g, r)) + (b"\xff" if step == 4 else b"") for r, g, b in row)
        body += line + b"\0" * (stride - len(line))
    header = struct.pack("<2sIHHI", b"BM", 54 + len(body), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, width, -height if top_down else height, 1, bits, 0, len(body), 0, 0, 0, 0)
    return header + info + body


def image_pixels(*colors):
    """A fake image: each (rgb, count) repeated."""
    return [rgb for rgb, count in colors for _ in range(count)]


IMAGES = {
    "dark blue with orange": image_pixels(((20, 30, 70), 800), ((230, 140, 40), 150), ((240, 240, 250), 50)),
    "grayscale": image_pixels(((30, 30, 30), 500), ((128, 128, 128), 300), ((220, 220, 220), 200)),
    "white": image_pixels(((255, 255, 255), 1000)),
    "cream moon on black": image_pixels(((22, 24, 26), 850), ((253, 249, 236), 120), ((226, 223, 212), 30)),
    "green forest":image_pixels(((20, 60, 30), 600), ((90, 140, 60), 300), ((200, 190, 120), 100)),
}


class TempDirTest(unittest.TestCase):
    """A test with a fresh temporary directory in self.tmp."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()
