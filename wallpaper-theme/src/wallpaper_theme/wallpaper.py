"""Find the image that stands for the current wallpaper (macOS or GNOME)."""

import plistlib
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

WALLPAPER_STORE = Path.home() / "Library/Application Support/com.apple.wallpaper"
EXTENSION_CACHE = (
    Path.home() / "Library/Containers/com.apple.wallpaper.agent/Data/Library/Caches/com.apple.wallpaper.caches"
)
EXTENSION_DIR = Path("/System/Library/ExtensionKit/Extensions")
IMAGE_SUFFIXES = {".bmp", ".png", ".jpg", ".jpeg", ".heic"}


def current_wallpaper():
    """Return the current wallpaper's image file, or None."""
    return macos_wallpaper() if sys.platform == "darwin" else gnome_wallpaper()


def gsettings(schema, key):
    """Return a gsettings string value without its quotes, or "" if unavailable."""
    try:
        result = subprocess.run(["gsettings", "get", schema, key], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip().strip("'") if result.returncode == 0 else ""


def gnome_wallpaper():
    """Return the picture GNOME shows as the desktop background, or None.

    GNOME keeps a plain file URI per color scheme. The dark theme is always
    dark, so the dark picture is used when the desktop prefers dark.
    """
    key = "picture-uri"
    if gsettings("org.gnome.desktop.interface", "color-scheme") == "prefer-dark":
        key = "picture-uri-dark"
    uri = gsettings("org.gnome.desktop.background", key) or gsettings("org.gnome.desktop.background", "picture-uri")
    if not uri.startswith("file://"):
        return None
    return Path(unquote(urlparse(uri).path))


def macos_wallpaper():
    """Return the image of the most recently set desktop wallpaper, or None.

    The store keeps one desktop entry per display and space; the most
    recently set one decides. Picture wallpapers give their file, Aerials
    (video) the thumbnail macOS keeps for them, and other kinds whatever
    extension_image finds.
    """
    with open(WALLPAPER_STORE / "Store/Index.plist", "rb") as f:
        store = plistlib.load(f)

    desktops = []

    def walk(node):
        if isinstance(node, dict):
            desktop = node.get("Desktop")
            if isinstance(desktop, dict):
                desktops.append(desktop)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(store)
    if not desktops:
        return None
    latest = max(desktops, key=lambda d: str(d.get("LastSet", "")))
    for choice in latest.get("Content", {}).get("Choices", []):
        provider = choice.get("Provider", "")
        try:
            config = plistlib.loads(choice.get("Configuration") or b"")
        except (plistlib.InvalidFileException, TypeError, ValueError):
            config = {}  # some kinds store empty or non-plist bytes
        if provider.endswith(".image"):
            url = config.get("url", {}).get("relative", "")
            if url.startswith("file://"):
                return Path(unquote(urlparse(url).path))
        if provider.endswith(".aerials") and config.get("assetID"):
            return WALLPAPER_STORE / "aerials/thumbnails" / f"{config['assetID']}.png"
        image = extension_image(provider)
        if image:
            return image
    return None


def extension_image(provider):
    """Return an image for an extension wallpaper such as the macOS defaults.

    The store names built-in kinds com.apple.wallpaper.choice.<kind>; their
    extension is com.apple.wallpaper.extension.<kind>. Others, such as Tahoe,
    store the extension id itself.

    Some extension bundles under /System ship the wallpaper as an image whose
    name says dark or light; the dark one matches the dark theme, and anyone
    can read it. Other bundle images are UI pieces (the Macintosh wallpaper
    ships cursors and icons), so they are not used. Otherwise fall back to
    the frame the wallpaper agent cached in its container. macOS hides that
    container from launchd jobs, so this works only when run by hand, and
    animated kinds such as Macintosh cache no frame at all.
    """
    extension = provider.replace(".wallpaper.choice.", ".wallpaper.extension.")
    for appex in EXTENSION_DIR.glob("*.appex"):
        # Search the raw bytes: some of these Info.plist files, including the
        # wallpaper ones, are XML that Python's plistlib refuses to parse.
        try:
            if f"<string>{extension}</string>".encode() not in (appex / "Contents/Info.plist").read_bytes():
                continue
        except OSError:
            continue
        dark = [
            p
            for p in (appex / "Contents/Resources").iterdir()
            if p.suffix.lower() in IMAGE_SUFFIXES and "dark" in p.name.lower()
        ]
        if dark:
            return max(dark, key=lambda p: p.stat().st_size)

    try:
        frames = [p for p in (EXTENSION_CACHE / f"extension-{extension}").iterdir() if p.suffix in IMAGE_SUFFIXES]
        newest = max(frames, key=lambda p: p.stat().st_mtime)
        newest.open("rb").close()  # launchd jobs may list the files but not open them
        return newest
    except (OSError, ValueError):
        return None
