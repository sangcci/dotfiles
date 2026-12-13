"""Tell running apps to pick up the new theme."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

# Look and feel of the GNOME desktop that the theme cannot set through files.
# The dock is Ubuntu Dock (dash-to-dock); its background follows the palette.
DOCK_SCHEMA = "org.gnome.shell.extensions.dash-to-dock"
DOCK_OPACITY = "0.8"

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


def reload_gnome(palette):
    """Make GNOME dark and tint the dock with the palette; skip if not on GNOME."""
    if not shutil.which("gsettings"):
        return
    run_reload("GNOME", ["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", "prefer-dark"])
    schemas = subprocess.run(["gsettings", "list-schemas"], capture_output=True, text=True).stdout.split()
    if DOCK_SCHEMA not in schemas:
        return
    for key, value in (
        ("transparency-mode", "FIXED"),
        ("background-opacity", DOCK_OPACITY),
        ("custom-background-color", "true"),
        ("background-color", palette["bg"].hex()),
    ):
        run_reload("dock", ["gsettings", "set", DOCK_SCHEMA, key, value])


def reload_apps(palette, home=None):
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
        if sys.platform == "darwin":
            tmp = subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], capture_output=True, text=True).stdout.strip()
            user = os.environ.get("USER") or home.name
            sockets = Path(tmp or "/tmp").glob(f"nvim.{user}/*/nvim.*")
        else:
            sockets = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")).glob("nvim.*.0")
        for socket in sockets:
            if socket.is_socket():
                run_reload("nvim", ["nvim", "--server", str(socket), "--remote-expr", 'execute("colorscheme wallpaper")'])

    if shutil.which("bat"):
        run_reload("bat", ["bat", "cache", "--build"])

    if sys.platform != "darwin":
        reload_gnome(palette)
