import datetime
import os
import plistlib
import unittest
from pathlib import Path
from unittest import mock

from support import TempDirTest

from wallpaper_theme import wallpaper


class CurrentWallpaperTest(TempDirTest):
    """Which image stands for the wallpaper, for each kind macOS stores."""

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
            patcher = mock.patch.object(wallpaper, name, value)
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
        self.assertEqual(wallpaper.current_wallpaper(), Path("/Users/me/My Pictures/sea.jpg"))

    def test_aerial_gives_its_thumbnail(self):
        self.write_store((datetime.datetime(2026, 1, 1), "com.apple.wallpaper.choice.aerials", {"assetID": "ABC"}))
        self.assertEqual(wallpaper.current_wallpaper(), self.store / "aerials/thumbnails/ABC.png")

    def test_most_recently_set_desktop_wins(self):
        self.write_store(
            (datetime.datetime(2026, 1, 1), "com.apple.wallpaper.choice.aerials", {"assetID": "OLD"}),
            (datetime.datetime(2026, 6, 1), "com.apple.wallpaper.choice.aerials", {"assetID": "NEW"}),
        )
        self.assertEqual(wallpaper.current_wallpaper().name, "NEW.png")

    def test_empty_configuration_does_not_crash(self):
        self.write_store((datetime.datetime(2026, 1, 1), "com.apple.wallpaper.choice.macintosh", b""))
        self.assertIsNone(wallpaper.current_wallpaper())

    def test_extension_wallpaper_uses_dark_bundle_image(self):
        resources = self.make_bundle("com.apple.NeptuneOneExtension", ["TahoeDark.heic", "TahoeLight.heic", "thumbnail.heic"])
        self.write_store((datetime.datetime(2026, 1, 1), "com.apple.NeptuneOneExtension", b""))
        self.assertEqual(wallpaper.current_wallpaper(), resources / "TahoeDark.heic")

    def test_choice_kind_maps_to_its_extension(self):
        resources = self.make_bundle("com.apple.wallpaper.extension.sequoia", ["thumbnail dark.heic", "thumbnail.heic"])
        self.assertEqual(wallpaper.extension_image("com.apple.wallpaper.choice.sequoia"), resources / "thumbnail dark.heic")

    def test_bundle_ui_images_are_not_used_as_wallpaper(self):
        self.make_bundle("com.apple.wallpaper.extension.macintosh", ["Bomb.png", "FinderWindow.png"])
        self.assertIsNone(wallpaper.extension_image("com.apple.wallpaper.choice.macintosh"))

    def test_without_bundle_image_the_newest_cached_frame_is_used(self):
        folder = self.make_cache("com.apple.wallpaper.extension.sonoma", ["old.bmp", "new.bmp", "notes.db"])
        self.assertEqual(wallpaper.extension_image("com.apple.wallpaper.choice.sonoma"), folder / "new.bmp")

    def test_unreadable_cache_gives_none(self):
        folder = self.make_cache("com.apple.wallpaper.extension.sonoma", ["frame.bmp"])
        real_open = Path.open

        def denied(path, *args, **kwargs):
            if path.parent == folder:
                raise PermissionError(1, "Operation not permitted")
            return real_open(path, *args, **kwargs)

        with mock.patch.object(Path, "open", denied):
            self.assertIsNone(wallpaper.extension_image("com.apple.wallpaper.choice.sonoma"))


if __name__ == "__main__":
    unittest.main()
