"""Tests for theme-sync, one class per part of the script.

Run from the repository root:

    python3 -m unittest discover -s wallpaper-theme/tests -v

The tests build fake wallpaper stores, extension bundles and home
directories in temporary folders, so they do not read or change the real
system. Only ReadPixelsTest calls sips, and it skips itself when sips cannot
run (for example inside a sandbox).
"""

import contextlib
import datetime
import importlib.machinery
import importlib.util
import io
import json
import os
import plistlib
import struct
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / ".local/bin/theme-sync"


def load_theme_sync():
    loader = importlib.machinery.SourceFileLoader("theme_sync", str(SCRIPT))
    spec = importlib.util.spec_from_loader("theme_sync", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


ts = load_theme_sync()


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


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


# --- Wallpaper ------------------------------------------------------------


class CurrentWallpaperTest(TempDirTest):
    """current_wallpaper and extension_image: which image stands for the wallpaper."""

    def setUp(self):
        super().setUp()
        self.store = self.tmp / "com.apple.wallpaper"
        self.extensions = self.tmp / "Extensions"
        self.cache = self.tmp / "caches"
        (self.store / "Store").mkdir(parents=True)
        self.extensions.mkdir()
        self.cache.mkdir()
        for name, value in (
            ("WALLPAPER_STORE", self.store),
            ("EXTENSION_DIR", self.extensions),
            ("EXTENSION_CACHE", self.cache),
        ):
            patcher = mock.patch.object(ts, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_store(self, *desktops):
        """Write an Index.plist; each desktop is (last_set, provider, config)."""
        displays = {}
        for i, (last_set, provider, config) in enumerate(desktops):
            encoded = plistlib.dumps(config, fmt=plistlib.FMT_BINARY) if isinstance(config, dict) else config
            displays[f"display-{i}"] = {
                "Desktop": {
                    "LastSet": last_set,
                    "Content": {"Choices": [{"Provider": provider, "Configuration": encoded, "Files": []}]},
                }
            }
        with open(self.store / "Store/Index.plist", "wb") as f:
            plistlib.dump({"Displays": displays}, f)

    def make_bundle(self, extension_id, images):
        """A fake .appex whose Info.plist plistlib cannot parse, like the real ones."""
        bundle = self.extensions / f"{extension_id}.appex/Contents"
        (bundle / "Resources").mkdir(parents=True)
        (bundle / "Info.plist").write_text(f"<plist><dict><key>CFBundleIdentifier</key><string>{extension_id}</string>&bad;")
        for name in images:
            (bundle / "Resources" / name).write_bytes(b"x" * 10)
        return bundle / "Resources"

    def make_cache(self, extension_id, frames):
        folder = self.cache / f"extension-{extension_id}"
        folder.mkdir()
        for i, name in enumerate(frames):
            (folder / name).write_bytes(b"x")
            os.utime(folder / name, (1000 + i, 1000 + i))
        return folder

    def test_picture_wallpaper_gives_its_file(self):
        self.write_store((datetime.datetime(2026, 1, 1), "com.apple.wallpaper.choice.image",
                          {"type": "imageFile", "url": {"relative": "file:///Users/me/My%20Pictures/sea.jpg"}}))
        self.assertEqual(ts.current_wallpaper(), Path("/Users/me/My Pictures/sea.jpg"))

    def test_aerial_gives_its_thumbnail(self):
        self.write_store((datetime.datetime(2026, 1, 1), "com.apple.wallpaper.choice.aerials", {"assetID": "ABC"}))
        self.assertEqual(ts.current_wallpaper(), self.store / "aerials/thumbnails/ABC.png")

    def test_most_recently_set_desktop_wins(self):
        self.write_store(
            (datetime.datetime(2026, 1, 1), "com.apple.wallpaper.choice.aerials", {"assetID": "OLD"}),
            (datetime.datetime(2026, 6, 1), "com.apple.wallpaper.choice.aerials", {"assetID": "NEW"}),
        )
        self.assertEqual(ts.current_wallpaper().name, "NEW.png")

    def test_empty_configuration_does_not_crash(self):
        self.write_store((datetime.datetime(2026, 1, 1), "com.apple.wallpaper.choice.macintosh", b""))
        self.assertIsNone(ts.current_wallpaper())

    def test_extension_wallpaper_uses_dark_bundle_image(self):
        resources = self.make_bundle("com.apple.NeptuneOneExtension", ["TahoeDark.heic", "TahoeLight.heic", "thumbnail.heic"])
        self.write_store((datetime.datetime(2026, 1, 1), "com.apple.NeptuneOneExtension", b""))
        self.assertEqual(ts.current_wallpaper(), resources / "TahoeDark.heic")

    def test_choice_kind_maps_to_its_extension(self):
        resources = self.make_bundle("com.apple.wallpaper.extension.sequoia", ["thumbnail dark.heic", "thumbnail.heic"])
        self.assertEqual(ts.extension_image("com.apple.wallpaper.choice.sequoia"), resources / "thumbnail dark.heic")

    def test_bundle_ui_images_are_not_used_as_wallpaper(self):
        self.make_bundle("com.apple.wallpaper.extension.macintosh", ["Bomb.png", "FinderWindow.png"])
        self.assertIsNone(ts.extension_image("com.apple.wallpaper.choice.macintosh"))

    def test_without_bundle_image_the_newest_cached_frame_is_used(self):
        folder = self.make_cache("com.apple.wallpaper.extension.sonoma", ["old.bmp", "new.bmp", "notes.db"])
        self.assertEqual(ts.extension_image("com.apple.wallpaper.choice.sonoma"), folder / "new.bmp")

    def test_unreadable_cache_gives_none(self):
        folder = self.make_cache("com.apple.wallpaper.extension.sonoma", ["frame.bmp"])
        real_open = Path.open

        def denied(path, *args, **kwargs):
            if path.parent == folder:
                raise PermissionError(1, "Operation not permitted")
            return real_open(path, *args, **kwargs)

        with mock.patch.object(Path, "open", denied):
            self.assertIsNone(ts.extension_image("com.apple.wallpaper.choice.sonoma"))


# --- Pixels ---------------------------------------------------------------


class ParseBmpTest(unittest.TestCase):
    """parse_bmp: decoding what sips writes."""

    ROWS = [[(255, 0, 0), (0, 255, 0), (0, 0, 255)], [(10, 20, 30), (40, 50, 60), (70, 80, 90)]]

    def expected(self):
        return sorted(p for row in self.ROWS for p in row)

    def test_24_bit_bottom_up_with_row_padding(self):
        self.assertEqual(sorted(ts.parse_bmp(make_bmp(self.ROWS, 24))), self.expected())

    def test_32_bit_top_down(self):
        self.assertEqual(sorted(ts.parse_bmp(make_bmp(self.ROWS, 32, top_down=True))), self.expected())

    def test_other_depths_are_rejected(self):
        data = bytearray(make_bmp(self.ROWS, 24))
        struct.pack_into("<H", data, 28, 8)
        with self.assertRaises(ValueError):
            ts.parse_bmp(bytes(data))


class ReadPixelsTest(TempDirTest):
    """read_pixels: sips downscales a real image file."""

    def test_reads_a_png(self):
        source = self.tmp / "source.bmp"
        source.write_bytes(make_bmp([[(200, 40, 40)] * 4] * 4))
        png = self.tmp / "image.png"
        try:
            subprocess.run(["sips", "-s", "format", "png", str(source), "--out", str(png)], check=True, capture_output=True)
            pixels = ts.read_pixels(png, size=2)
        except (OSError, subprocess.CalledProcessError) as error:
            self.skipTest(f"sips cannot run here: {error}")
        self.assertTrue(pixels)
        self.assertTrue(all(abs(r - 200) < 10 and g < 60 and b < 60 for r, g, b in pixels))


# --- Palette --------------------------------------------------------------


def image_pixels(*colors):
    """A fake image: each (rgb, count) repeated."""
    return [rgb for rgb, count in colors for _ in range(count)]


IMAGES = {
    "dark blue with orange": image_pixels(((20, 30, 70), 800), ((230, 140, 40), 150), ((240, 240, 250), 50)),
    "grayscale": image_pixels(((30, 30, 30), 500), ((128, 128, 128), 300), ((220, 220, 220), 200)),
    "white": image_pixels(((255, 255, 255), 1000)),
    "green forest": image_pixels(((20, 60, 30), 600), ((90, 140, 60), 300), ((200, 190, 120), 100)),
}

TEXT_ROLES = ["comment", "fg_muted", "text", "fg", "accent", "accent_light", "accent2"] + [
    prefix + hue for hue in ts.ANSI_HUES for prefix in ("", "bright_")
]


class BuildPaletteTest(unittest.TestCase):
    """build_palette: every color the templates need, readable on the background."""

    @classmethod
    def setUpClass(cls):
        cls.palettes = {name: ts.build_palette(pixels) for name, pixels in IMAGES.items()}

    def test_has_every_color_the_templates_use(self):
        used = set()
        for template in ts.TEMPLATE_DIR.iterdir():
            used.update(name for name, _ in ts.TOKEN.findall(template.read_text()))
        for name, palette in self.palettes.items():
            with self.subTest(image=name):
                self.assertFalse(used - palette.keys())

    def test_text_colors_keep_4_5_contrast_with_background(self):
        for name, palette in self.palettes.items():
            for role in TEXT_ROLES:
                with self.subTest(image=name, role=role):
                    self.assertGreaterEqual(palette[role].contrast(palette["bg"]), 4.5)

    def test_background_stays_dark_even_for_a_white_image(self):
        for name, palette in self.palettes.items():
            with self.subTest(image=name):
                self.assertLess(palette["bg"].luminance(), 0.02)

    def test_ansi_colors_stay_near_their_usual_hue(self):
        for name, palette in self.palettes.items():
            for hue_name, anchor in ts.ANSI_HUES.items():
                with self.subTest(image=name, color=hue_name):
                    self.assertLessEqual(abs(ts.hue_delta(anchor, palette[hue_name].H)), 20.5)

    def test_background_takes_the_wallpaper_hue(self):
        palette = self.palettes["dark blue with orange"]
        bg = palette["bg"]
        self.assertGreater(bg.rgb[2], bg.rgb[0])  # bluish, not neutral or warm

    def test_same_image_gives_same_palette(self):
        pixels = IMAGES["green forest"]
        first = {k: v.hex() for k, v in ts.build_palette(pixels).items()}
        second = {k: v.hex() for k, v in ts.build_palette(pixels).items()}
        self.assertEqual(first, second)


class ColorTest(unittest.TestCase):
    """Color: OKLCH colors always land inside sRGB."""

    def test_out_of_gamut_chroma_is_reduced(self):
        color = ts.Color(0.7, 0.5, 145)
        self.assertLess(color.C, 0.5)
        self.assertTrue(all(0 <= c <= 255 for c in color.rgb))

    def test_round_trip_through_oklab(self):
        for rgb in [(255, 0, 0), (16, 16, 16), (153, 255, 228)]:
            with self.subTest(rgb=rgb):
                self.assertEqual(ts.Color(*ts.to_lch(ts.rgb_to_oklab(rgb))).rgb, rgb)


# --- Output ---------------------------------------------------------------


class RenderTest(unittest.TestCase):
    """render: template tokens."""

    palette = {"bg": ts.Color(0.0, 0.0, 0.0), "fg": ts.Color(1.0, 0.0, 0.0)}

    def test_token_becomes_hex(self):
        self.assertEqual(ts.render("a {{bg}} b {{ fg }}", self.palette, "t"), "a #000000 b #ffffff")

    def test_strip_filter_drops_the_hash(self):
        self.assertEqual(ts.render("{{bg|strip}}", self.palette, "t"), "000000")

    def test_unknown_color_is_an_error(self):
        with self.assertRaises(KeyError):
            ts.render("{{nope}}", self.palette, "t")

    def test_unknown_filter_is_an_error(self):
        with self.assertRaises(KeyError):
            ts.render("{{bg|upper}}", self.palette, "t")


class ShippedTemplatesTest(unittest.TestCase):
    """Every shipped template renders to a file its program can parse."""

    @classmethod
    def setUpClass(cls):
        palette = ts.build_palette(IMAGES["dark blue with orange"])
        cls.outputs = {t: ts.render((ts.TEMPLATE_DIR / t).read_text(), palette, t) for t in ts.TARGETS}

    def test_every_template_has_a_target_and_the_reverse(self):
        self.assertEqual({p.name for p in ts.TEMPLATE_DIR.iterdir()}, set(ts.TARGETS))

    def test_no_token_is_left(self):
        for template, output in self.outputs.items():
            with self.subTest(template=template):
                self.assertNotIn("{{", output)

    def test_structured_formats_parse(self):
        parsers = {".json": json.loads, ".toml": tomllib.loads, ".tmTheme": lambda s: plistlib.loads(s.encode())}
        for template, output in self.outputs.items():
            parse = parsers.get(Path(template).suffix)
            if parse:
                with self.subTest(template=template):
                    parse(output)


class WriteTargetsTest(TempDirTest):
    """write_targets: files land in apps that are installed, and only there."""

    def setUp(self):
        super().setUp()
        templates = self.tmp / "templates"
        templates.mkdir()
        (templates / "t.conf").write_text("bg={{bg}}\n")
        self.home = self.tmp / "home"
        (self.home / ".config/kitty").mkdir(parents=True)
        targets = {"t.conf": [".config/kitty/nested/theme.conf", ".config/missing-app/theme.conf", ".cache/x/theme.conf"]}
        for name, value in (("TEMPLATE_DIR", templates), ("HOME", self.home), ("TARGETS", targets)):
            patcher = mock.patch.object(ts, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_writes_installed_apps_and_skips_missing_ones(self):
        written = ts.write_targets({"bg": ts.Color(0.0, 0.0, 0.0)})
        self.assertEqual(written, [".config/kitty/nested/theme.conf", ".cache/x/theme.conf"])
        self.assertEqual((self.home / ".config/kitty/nested/theme.conf").read_text(), "bg=#000000\n")
        self.assertFalse((self.home / ".config/missing-app").exists())


# --- Reload ---------------------------------------------------------------


class RunReloadTest(unittest.TestCase):
    """run_reload: silent on success, logs the first error line on failure."""

    def run_reload(self, args):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            ts.run_reload("app", args)
        return stderr.getvalue()

    def test_success_is_silent(self):
        self.assertEqual(self.run_reload(["true"]), "")

    def test_failure_logs_the_reason(self):
        log = self.run_reload(["sh", "-c", "echo 'Remote Control is off' >&2; echo more >&2; exit 1"])
        self.assertEqual(log, "theme-sync: app reload failed: Remote Control is off\n")

    def test_missing_program_is_logged(self):
        self.assertIn("app reload failed", self.run_reload(["/nonexistent/program"]))


# --- Change detection -----------------------------------------------------


class MainTest(TempDirTest):
    """main: regenerate only when the wallpaper or templates changed."""

    def setUp(self):
        super().setUp()
        self.image = self.tmp / "wall.jpg"
        self.image.write_bytes(b"jpg")
        templates = self.tmp / "templates"
        templates.mkdir()
        (templates / "t.conf").write_text("{{bg}}")
        self.build = mock.Mock(wraps=lambda pixels: {"bg": ts.Color(0.2, 0.0, 0.0)})
        self.current = mock.Mock(return_value=self.image)
        patches = {
            "TEMPLATE_DIR": templates,
            "STATE_FILE": self.tmp / "state",
            "current_wallpaper": self.current,
            "read_pixels": mock.Mock(return_value=[(0, 0, 0)]),
            "build_palette": self.build,
            "write_targets": mock.Mock(return_value=[]),
            "reload_apps": mock.Mock(),
        }
        for name, value in patches.items():
            patcher = mock.patch.object(ts, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_main(self, *args):
        with mock.patch.object(sys, "argv", ["theme-sync", *args]), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()) as stderr:
            self.assertEqual(ts.main(), 0)
        return stderr.getvalue()

    def test_unchanged_wallpaper_is_skipped(self):
        self.run_main()
        self.run_main()
        self.assertEqual(self.build.call_count, 1)

    def test_changed_wallpaper_regenerates(self):
        self.run_main()
        os.utime(self.image, (5000, 5000))
        self.run_main()
        self.assertEqual(self.build.call_count, 2)

    def test_changed_template_regenerates(self):
        self.run_main()
        os.utime(ts.TEMPLATE_DIR / "t.conf", (5000, 5000))
        self.run_main()
        self.assertEqual(self.build.call_count, 2)

    def test_force_regenerates(self):
        self.run_main()
        self.run_main("--force")
        self.assertEqual(self.build.call_count, 2)

    def test_no_image_keeps_the_theme(self):
        self.current.return_value = None
        log = self.run_main()
        self.build.assert_not_called()
        self.assertIn("keeping the current theme", log)


if __name__ == "__main__":
    unittest.main()
