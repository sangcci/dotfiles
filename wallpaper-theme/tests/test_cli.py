import contextlib
import io
import os
import unittest
from unittest import mock

from support import TempDirTest

from wallpaper_theme import cli
from wallpaper_theme.color import Color


class MainTest(TempDirTest):
    """Regenerate only when the wallpaper or the inputs changed."""

    def setUp(self):
        super().setUp()
        self.image = self.tmp / "wall.jpg"
        self.image.write_bytes(b"jpg")
        templates = self.tmp / "templates"
        templates.mkdir()
        self.template = templates / "t.conf"
        self.template.write_text("{{bg}}")
        self.build = mock.Mock(return_value={"bg": Color(0.2, 0.0, 0.0)})
        self.current = mock.Mock(return_value=self.image)
        patches = [
            mock.patch.object(cli, "STATE_FILE", self.tmp / "state"),
            mock.patch.object(cli.output, "TEMPLATE_DIR", templates),
            mock.patch.object(cli.wallpaper, "current_wallpaper", self.current),
            mock.patch.object(cli.pixels, "read_pixels", mock.Mock(return_value=[(0, 0, 0)])),
            mock.patch.object(cli.palette, "build_palette", self.build),
            mock.patch.object(cli.output, "write_targets", mock.Mock(return_value=[])),
            mock.patch.object(cli.apps, "reload_apps", mock.Mock()),
        ]
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_main(self, *args):
        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            self.assertEqual(cli.main(list(args)), 0)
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
        os.utime(self.template, (5000, 5000))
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

    def test_no_reload_skips_apps(self):
        self.run_main("--no-reload")
        cli.apps.reload_apps.assert_not_called()


if __name__ == "__main__":
    unittest.main()
