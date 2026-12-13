"""theme-sync: generate a color theme from the current wallpaper and apply it.

Usage:
  theme-sync              regenerate when the wallpaper changed, then reload apps
  theme-sync --force      regenerate even when the wallpaper did not change
  theme-sync IMAGE        generate from IMAGE instead of the current wallpaper
  theme-sync --print      print the palette without writing any file
"""

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

from . import apps, output, palette, pixels, wallpaper

STATE_FILE = Path.home() / ".cache/wallpaper-theme/state"
PACKAGE_DIR = Path(__file__).parent


def fingerprint(image):
    """A hash of everything the generated files depend on.

    The picture, the templates, and this package's code: editing a template
    or the palette code regenerates the theme on the next run.
    """
    stat = image.stat()
    inputs = sorted(
        (str(p), p.stat().st_mtime_ns)
        for p in [*output.TEMPLATE_DIR.iterdir(), *PACKAGE_DIR.glob("*.py")]
    )
    raw = f"{image}|{stat.st_mtime_ns}|{stat.st_size}|{inputs}"
    return hashlib.sha256(raw.encode()).hexdigest()


def palette_of(image):
    """Build the palette for image, or None (after saying why) if it cannot be read."""
    try:
        return palette.build_palette(pixels.read_pixels(image))
    except (OSError, ImportError, subprocess.CalledProcessError) as error:
        print(f"theme-sync: cannot read {image.name}: {error}; keeping the current theme", file=sys.stderr)
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(prog="theme-sync", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("image", nargs="?", type=Path, help="image to use instead of the current wallpaper")
    parser.add_argument("--force", action="store_true", help="regenerate even if nothing changed")
    parser.add_argument("--print", action="store_true", help="print the palette and exit")
    parser.add_argument("--no-reload", action="store_true", help="write files without reloading apps")
    args = parser.parse_args(argv)

    image = args.image or wallpaper.current_wallpaper()
    if image is None or not image.exists():
        print("theme-sync: the current wallpaper has no image file; keeping the current theme", file=sys.stderr)
        return 0

    if args.print:
        colors = palette_of(image)
        for name, color in (colors or {}).items():
            r, g, b = color.rgb
            print(f"\033[48;2;{r};{g};{b}m    \033[0m {color.hex()}  {name}")
        return 0

    # launchd and systemd run this on every change to the wallpaper store, including ones
    # that do not change the picture, so skip when the inputs are the same.
    stamp = fingerprint(image)
    if not (args.force or args.image) and STATE_FILE.exists() and STATE_FILE.read_text() == stamp:
        return 0

    colors = palette_of(image)
    if colors is None:
        return 0
    written = output.write_targets(colors)
    if not args.no_reload:
        apps.reload_apps(colors)
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(stamp)
    print(f"theme-sync: {image.name} -> {len(written)} files")
    return 0
