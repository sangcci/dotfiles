import contextlib
import io
import unittest

from wallpaper_theme import apps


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


if __name__ == "__main__":
    unittest.main()
