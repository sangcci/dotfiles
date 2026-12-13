"""Render the templates and write each theme where its program looks for it."""

import re
import sys
from pathlib import Path

TEMPLATE_DIR = Path(__file__).parent / "templates"

# Template file -> targets, relative to $HOME. A target is skipped when the
# app's config directory (for example ~/.config/zqlz) does not exist.
TARGETS = {
    "ghostty": [".config/ghostty/themes/wallpaper"],
    "kitty.conf": [".config/kitty/current-theme.conf"],
    "fzf.opts": [".config/fzf/theme"],
    "syntax.tmTheme": [
        ".config/bat/themes/Wallpaper.tmTheme",
        ".config/tuicr/themes/wallpaper.tmTheme",
    ],
    "tuicr.toml": [".config/tuicr/themes/wallpaper.toml"],
    "yazi.toml": [".config/yazi/flavors/wallpaper.yazi/flavor.toml"],
    "nvim-colors.lua": [".local/share/nvim/site/colors/wallpaper.lua"],
    # GNOME reads libadwaita colors from gtk-4.0 and older GTK apps from gtk-3.0.
    "gtk.css": [".config/gtk-3.0/gtk.css", ".config/gtk-4.0/gtk.css"],
    "claude.json": [".claude/themes/wallpaper.json"],
    "zed.json": [
        ".config/zed/themes/wallpaper.json",
        ".config/zqlz/themes/wallpaper.json",
    ],
}

# {{name}} becomes #rrggbb, {{name|strip}} becomes rrggbb.
TOKEN = re.compile(r"\{\{\s*(\w+)\s*(?:\|\s*(\w+)\s*)?\}\}")


def render(text, palette, source):
    def replace(match):
        name, flt = match.groups()
        if name not in palette:
            raise KeyError(f"{source}: unknown color {name!r}")
        value = palette[name].hex()
        if flt == "strip":
            return value[1:]
        if flt:
            raise KeyError(f"{source}: unknown filter {flt!r}")
        return value

    return TOKEN.sub(replace, text)


def app_installed(target, home):
    """Whether the program that owns target has a config directory."""
    parts = Path(target).parts
    if parts[0] in (".cache", ".local"):
        return True
    if parts[1] in ("gtk-3.0", "gtk-4.0"):
        return sys.platform != "darwin"  # GNOME creates these only once an app needs them
    root = home.joinpath(*parts[:2]) if parts[0] == ".config" else home / parts[0]
    return root.exists()


def write_targets(palette, home=None, template_dir=TEMPLATE_DIR, targets=TARGETS):
    """Render every template to its targets; return the targets written."""
    home = home or Path.home()
    written = []
    for template, paths in targets.items():
        output = render((template_dir / template).read_text(), palette, template)
        for target in paths:
            if not app_installed(target, home):
                continue
            path = home / target
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(output)
            written.append(target)
    return written
