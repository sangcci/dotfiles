"""Color math in OKLab (https://bottosson.github.io/posts/oklab/)."""

import math


def _to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _from_linear(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def rgb_to_oklab(rgb):
    r, g, b = (_to_linear(c / 255) for c in rgb)
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def oklab_to_linear(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def to_lch(lab):
    L, a, b = lab
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def hue_delta(a, b):
    """Signed shortest angle from hue a to hue b, in degrees."""
    return (b - a + 180) % 360 - 180


class Color:
    """An sRGB color built from OKLCH, with chroma reduced until it fits sRGB."""

    def __init__(self, L, C, H):
        L = min(max(L, 0.0), 1.0)
        lo, hi = 0.0, C
        for _ in range(24):
            if self._in_gamut(L, hi, H):
                lo = hi
                break
            mid = (lo + hi) / 2
            if self._in_gamut(L, mid, H):
                lo = mid
            else:
                hi = mid
        self.L, self.C, self.H = L, lo, H
        lin = oklab_to_linear(self._lab(L, lo, H))
        self.rgb = tuple(round(min(max(_from_linear(c), 0.0), 1.0) * 255) for c in lin)

    @staticmethod
    def _lab(L, C, H):
        h = math.radians(H)
        return L, C * math.cos(h), C * math.sin(h)

    @classmethod
    def _in_gamut(cls, L, C, H):
        return all(-1e-4 <= c <= 1 + 1e-4 for c in oklab_to_linear(cls._lab(L, C, H)))

    def hex(self):
        return "#%02x%02x%02x" % self.rgb

    def luminance(self):
        r, g, b = (_to_linear(c / 255) for c in self.rgb)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def contrast(self, other):
        hi, lo = sorted((self.luminance(), other.luminance()), reverse=True)
        return (hi + 0.05) / (lo + 0.05)

    def mix(self, other, t):
        """Blend toward other by t in OKLab."""
        a = self._lab(self.L, self.C, self.H)
        b = self._lab(other.L, other.C, other.H)
        return Color(*to_lch(tuple(x + (y - x) * t for x, y in zip(a, b))))

    def readable_on(self, bg, ratio=4.5):
        """Raise lightness until the WCAG contrast against bg reaches ratio."""
        color = self
        while color.contrast(bg) < ratio and color.L < 0.99:
            color = Color(color.L + 0.01, self.C, self.H)
        return color
