import unittest

from wallpaper_theme.color import Color, hue_delta, rgb_to_oklab, to_lch


class ColorTest(unittest.TestCase):
    """OKLCH colors always land inside sRGB and convert back exactly."""

    def test_out_of_gamut_chroma_is_reduced(self):
        color = Color(0.7, 0.5, 145)
        self.assertLess(color.C, 0.5)
        self.assertTrue(all(0 <= c <= 255 for c in color.rgb))

    def test_round_trip_through_oklab(self):
        for rgb in [(255, 0, 0), (16, 16, 16), (153, 255, 228)]:
            with self.subTest(rgb=rgb):
                self.assertEqual(Color(*to_lch(rgb_to_oklab(rgb))).rgb, rgb)

    def test_readable_on_reaches_the_contrast(self):
        bg = Color(0.17, 0.0, 0)
        self.assertGreaterEqual(Color(0.3, 0.1, 25).readable_on(bg).contrast(bg), 4.5)

    def test_hue_delta_takes_the_short_way_round(self):
        self.assertEqual(hue_delta(350, 10), 20)
        self.assertEqual(hue_delta(10, 350), -20)


if __name__ == "__main__":
    unittest.main()
