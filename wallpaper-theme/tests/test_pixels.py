import struct
import subprocess
import unittest

from support import TempDirTest, make_bmp

from wallpaper_theme import pixels


class ParseBmpTest(unittest.TestCase):
    """Decoding the BMP that sips writes."""

    ROWS = [[(255, 0, 0), (0, 255, 0), (0, 0, 255)], [(10, 20, 30), (40, 50, 60), (70, 80, 90)]]

    def expected(self):
        return sorted(p for row in self.ROWS for p in row)

    def test_24_bit_bottom_up_with_row_padding(self):
        self.assertEqual(sorted(pixels.parse_bmp(make_bmp(self.ROWS, 24))), self.expected())

    def test_32_bit_top_down(self):
        self.assertEqual(sorted(pixels.parse_bmp(make_bmp(self.ROWS, 32, top_down=True))), self.expected())

    def test_other_depths_are_rejected(self):
        data = bytearray(make_bmp(self.ROWS, 24))
        struct.pack_into("<H", data, 28, 8)
        with self.assertRaises(ValueError):
            pixels.parse_bmp(bytes(data))


class ReadPixelsTest(TempDirTest):
    """sips downscales a real image file; skipped where sips cannot run."""

    def test_reads_a_png(self):
        source = self.tmp / "source.bmp"
        source.write_bytes(make_bmp([[(200, 40, 40)] * 4] * 4))
        png = self.tmp / "image.png"
        try:
            subprocess.run(["sips", "-s", "format", "png", str(source), "--out", str(png)], check=True, capture_output=True)
            result = pixels.read_pixels(png, size=2)
        except (OSError, subprocess.CalledProcessError) as error:
            self.skipTest(f"sips cannot run here: {error}")
        self.assertTrue(result)
        self.assertTrue(all(abs(r - 200) < 10 and g < 60 and b < 60 for r, g, b in result))


class ReadPixelsPillowTest(TempDirTest):
    """Pillow reads the image where sips does not exist; skipped without Pillow."""

    def test_reads_and_downscales_a_png(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        png = self.tmp / "image.png"
        Image.new("RGB", (40, 20), (200, 40, 40)).save(png)
        result = pixels.read_pixels_pillow(png, size=10)
        self.assertEqual(len(result), 10 * 5)
        self.assertTrue(all(abs(r - 200) < 10 and g < 60 and b < 60 for r, g, b in result))


if __name__ == "__main__":
    unittest.main()
