import contextlib
import io
import unittest
from unittest import mock

from support import TempDirTest

from wallpaper_theme import apps
from wallpaper_theme.color import Color


class RunReloadTest(unittest.TestCase):
    """Silent on success; logs the first error line on failure."""

    def run_reload(self, args):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            apps.run_reload("app", args)
        return stderr.getvalue()

    def test_success_is_silent(self):
        self.assertEqual(self.run_reload(["true"]), "")

    def test_failure_logs_the_reason(self):
        log = self.run_reload(["sh", "-c", "echo 'Remote Control is off' >&2; echo more >&2; exit 1"])
        self.assertEqual(log, "theme-sync: app reload failed: Remote Control is off\n")

    def test_missing_program_is_logged(self):
        self.assertIn("app reload failed", self.run_reload(["/nonexistent/program"]))


class ReloadGnomeTest(unittest.TestCase):
    """Dark mode and a dock tinted with the palette, only where the dock exists."""

    def reload(self, schemas):
        calls = []

        def fake_run(args, **kwargs):
            calls.append(args)
            return mock.Mock(returncode=0, stdout=schemas, stderr="")

        with (
            mock.patch.object(apps.shutil, "which", return_value="/usr/bin/gsettings"),
            mock.patch.object(apps.subprocess, "run", fake_run),
        ):
            apps.reload_gnome({"bg": Color(0.17, 0.0, 0.0)})
        return calls

    def test_dock_is_tinted_when_ubuntu_dock_is_installed(self):
        calls = self.reload(apps.DOCK_SCHEMA)
        sets = [c[2:] for c in calls if c[:2] == ["gsettings", "set"]]
        self.assertIn(["org.gnome.desktop.interface", "color-scheme", "prefer-dark"], sets)
        self.assertIn([apps.DOCK_SCHEMA, "background-opacity", apps.DOCK_OPACITY], sets)
        self.assertTrue(any(s[:2] == [apps.DOCK_SCHEMA, "background-color"] and s[2].startswith("#") for s in sets))

    def test_without_the_dock_only_dark_mode_is_set(self):
        calls = self.reload("org.gnome.desktop.interface")
        self.assertFalse(any(apps.DOCK_SCHEMA in c for c in calls if c[:2] == ["gsettings", "set"]))


class ReloadShellThemeTest(TempDirTest):
    """The top bar theme alternates between its two copies, and never selects a missing one."""

    def reload(self, current, written):
        for name in written:
            css = self.tmp / f".local/share/themes/{name}/gnome-shell/gnome-shell.css"
            css.parent.mkdir(parents=True)
            css.write_text("")
        sets = []

        def fake_run(args, **kwargs):
            if args[:2] == ["gsettings", "set"]:
                sets.append(args[2:])
            return mock.Mock(returncode=0, stdout=f"'{current}'\n", stderr="")

        with mock.patch.object(apps.subprocess, "run", fake_run):
            apps.reload_shell_theme(self.tmp)
        return sets

    def test_switches_to_the_other_copy(self):
        sets = self.reload("wallpaper-a", ["wallpaper-a", "wallpaper-b"])
        self.assertEqual(sets, [[apps.USER_THEME_SCHEMA, "name", "wallpaper-b"]])

    def test_starts_with_the_first_copy_from_another_theme(self):
        sets = self.reload("", ["wallpaper-a", "wallpaper-b"])
        self.assertEqual(sets, [[apps.USER_THEME_SCHEMA, "name", "wallpaper-a"]])

    def test_a_theme_that_was_not_written_is_never_selected(self):
        self.assertEqual(self.reload("wallpaper-a", []), [])


if __name__ == "__main__":
    unittest.main()
