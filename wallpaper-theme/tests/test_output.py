import json
import plistlib
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from support import IMAGES, TempDirTest

from wallpaper_theme import output
from wallpaper_theme.color import Color
from wallpaper_theme.palette import build_palette


class RenderTest(unittest.TestCase):
    """Template tokens."""

    palette = {"bg": Color(0.0, 0.0, 0.0), "fg": Color(1.0, 0.0, 0.0)}

    def test_token_becomes_hex(self):
        self.assertEqual(output.render("a {{bg}} b {{ fg }}", self.palette, "t"), "a #000000 b #ffffff")

    def test_strip_filter_drops_the_hash(self):
        self.assertEqual(output.render("{{bg|strip}}", self.palette, "t"), "000000")

    def test_rgb_filter_gives_decimal_channels(self):
        self.assertEqual(output.render("rgba({{fg|rgb}}, 0.5)", self.palette, "t"), "rgba(255, 255, 255, 0.5)")

    def test_unknown_color_is_an_error(self):
        with self.assertRaises(KeyError):
            output.render("{{nope}}", self.palette, "t")

    def test_unknown_filter_is_an_error(self):
        with self.assertRaises(KeyError):
            output.render("{{bg|upper}}", self.palette, "t")


class ShippedTemplatesTest(unittest.TestCase):
    """Every shipped template renders to a file its program can parse."""

    @classmethod
    def setUpClass(cls):
        palette = build_palette(IMAGES["dark blue with orange"])
        cls.outputs = {t: output.render((output.TEMPLATE_DIR / t).read_text(), palette, t) for t in output.TARGETS}

    def test_every_template_has_a_target_and_the_reverse(self):
        self.assertEqual({p.name for p in output.TEMPLATE_DIR.iterdir()}, set(output.TARGETS))

    def test_no_token_is_left(self):
        for template, text in self.outputs.items():
            with self.subTest(template=template):
                self.assertNotIn("{{", text)

    def test_structured_formats_parse(self):
        parsers = {".json": json.loads, ".toml": tomllib.loads, ".tmTheme": lambda s: plistlib.loads(s.encode())}
        for template, text in self.outputs.items():
            parse = parsers.get(Path(template).suffix)
            if parse:
                with self.subTest(template=template):
                    parse(text)


class WriteTargetsTest(TempDirTest):
    """Files land in apps that are installed, and only there."""

    def setUp(self):
        super().setUp()
        self.templates = self.tmp / "templates"
        self.templates.mkdir()
        (self.templates / "t.conf").write_text("bg={{bg}}\n")
        self.home = self.tmp / "home"
        (self.home / ".config/kitty").mkdir(parents=True)

    def test_writes_installed_apps_and_skips_missing_ones(self):
        targets = {"t.conf": [".config/kitty/nested/theme.conf", ".config/missing-app/theme.conf", ".cache/x/theme.conf"]}
        written = output.write_targets({"bg": Color(0.0, 0.0, 0.0)}, self.home, self.templates, targets)
        self.assertEqual(written, [".config/kitty/nested/theme.conf", ".cache/x/theme.conf"])
        self.assertEqual((self.home / ".config/kitty/nested/theme.conf").read_text(), "bg=#000000\n")
        self.assertFalse((self.home / ".config/missing-app").exists())


class ShellThemeTest(TempDirTest):
    """The top bar theme is written under both names, and only where Ubuntu's Shell theme exists."""

    palette = {"bg": Color(0.17, 0.0, 0.0), "fg": Color(0.97, 0.0, 0.0), "accent": Color(0.85, 0.1, 260)}

    def setUp(self):
        super().setUp()
        self.home = self.tmp / "home"
        self.base = self.tmp / "Yaru-dark.css"
        self.base.write_text("")
        targets = {output.SHELL_TEMPLATE: output.TARGETS[output.SHELL_TEMPLATE]}
        self.write = lambda: output.write_targets(self.palette, self.home, targets=targets)

    def test_both_copies_import_the_base_and_make_the_panel_transparent(self):
        with mock.patch.object(output, "SHELL_BASES", (str(self.base),)):
            written = self.write()
        self.assertEqual(len(written), 2)
        for name in output.SHELL_THEMES:
            css = (self.home / f".local/share/themes/{name}/gnome-shell/gnome-shell.css").read_text()
            self.assertIn(f'@import url("{self.base}");', css)
            self.assertIn("background-color: rgba(", css)
            self.assertNotIn("@BASE@", css)

    def test_nothing_is_written_without_a_base_theme(self):
        with mock.patch.object(output, "SHELL_BASES", (str(self.tmp / "missing.css"),)):
            self.assertEqual(self.write(), [])
        self.assertFalse((self.home / ".local/share/themes").exists())


if __name__ == "__main__":
    unittest.main()
