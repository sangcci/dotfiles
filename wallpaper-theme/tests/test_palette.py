import unittest

from support import IMAGES

from wallpaper_theme import output
from wallpaper_theme.color import hue_delta, rgb_to_oklab, to_lch
from wallpaper_theme.palette import ANSI_HUES, build_palette

TEXT_ROLES = ["comment", "fg_muted", "text", "fg", "accent", "accent_light", "accent2"] + [
    prefix + hue for hue in ANSI_HUES for prefix in ("", "bright_")
]


class BuildPaletteTest(unittest.TestCase):
    """Every color the templates need, readable on the background."""

    @classmethod
    def setUpClass(cls):
        cls.palettes = {name: build_palette(pixels) for name, pixels in IMAGES.items()}

    def test_has_every_color_the_templates_use(self):
        used = set()
        for template in output.TEMPLATE_DIR.iterdir():
            used.update(name for name, _ in output.TOKEN.findall(template.read_text()))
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
            for hue_name, anchor in ANSI_HUES.items():
                with self.subTest(image=name, color=hue_name):
                    self.assertLessEqual(abs(hue_delta(anchor, palette[hue_name].H)), 20.5)

    def test_background_takes_the_wallpaper_hue(self):
        bg = self.palettes["dark blue with orange"]["bg"]
        self.assertGreater(bg.rgb[2], bg.rgb[0])  # bluish, not neutral or warm

    def test_nearly_black_and_white_image_takes_its_light_tint_as_accent(self):
        cream_hue = to_lch(rgb_to_oklab((253, 249, 236)))[2]
        accent = self.palettes["cream moon on black"]["accent"]
        self.assertLessEqual(abs(hue_delta(cream_hue, accent.H)), 10)

    def test_same_image_gives_same_palette(self):
        pixels = IMAGES["green forest"]
        first = {k: v.hex() for k, v in build_palette(pixels).items()}
        second = {k: v.hex() for k, v in build_palette(pixels).items()}
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
