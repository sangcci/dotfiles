"""Tell running apps to pick up the new theme."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

REX = Path("/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex")


def run_reload(app, args):
    """Run a reload command; on failure, log why so the agent log shows it."""
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=10)
        reason = (result.stderr or result.stdout).strip().splitlines()[:1] if result.returncode else None
    except (OSError, subprocess.TimeoutExpired) as error:
        reason = [str(error)]
    if reason is not None:
        print(f"theme-sync: {app} reload failed: {reason[0] if reason else 'no output'}", file=sys.stderr)


def reload_apps(home=None):
    """Push the new theme into running apps that can reload without restart."""
    home = home or Path.home()

    if REX.exists():
        run_reload("Rex", [str(REX), "do", "dotfiles_theme"])

    if shutil.which("kitty"):
        theme = home / ".config/kitty/current-theme.conf"
        for socket in Path("/tmp").glob("kitty*"):
            if socket.is_socket():
                run_reload("kitty", ["kitty", "@", "--to", f"unix:{socket}", "set-colors", "--all", "--configured", str(theme)])

    if shutil.which("nvim"):
        tmp = subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], capture_output=True, text=True).stdout.strip()
        user = os.environ.get("USER") or home.name
        for socket in Path(tmp or "/tmp").glob(f"nvim.{user}/*/nvim.*"):
            if socket.is_socket():
                run_reload("nvim", ["nvim", "--server", str(socket), "--remote-expr", 'execute("colorscheme wallpaper")'])

    if shutil.which("bat"):
        run_reload("bat", ["bat", "cache", "--build"])
