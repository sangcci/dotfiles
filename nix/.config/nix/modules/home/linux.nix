{
  config,
  lib,
  pkgs,
  ...
}:

let
  dotfilesDirectory = "${config.home.homeDirectory}/dotfiles";

  dotfileMappings = [
    {
      target = ".config/ghostty";
      source = "ghostty/.config/ghostty";
    }
    {
      target = ".local/bin/theme-sync";
      source = "wallpaper-theme/.local/bin/theme-sync";
    }
  ];

  homeDirectory = config.home.homeDirectory;

  # gsettings monitor prints a line whenever the wallpaper changes. theme-sync
  # exits early when the picture itself is the same, so repeated lines are cheap.
  watchWallpaper = pkgs.writeShellScript "wallpaper-theme-watch" ''
    ${homeDirectory}/.local/bin/theme-sync
    gsettings monitor org.gnome.desktop.background | while read -r _; do
      ${homeDirectory}/.local/bin/theme-sync
    done
  '';

  mkHomeFile = mapping: {
    name = mapping.target;
    value.source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDirectory}/${mapping.source}";
  };
in
{
  home.username = "sangcci";
  home.homeDirectory = "/home/sangcci";
  home.stateVersion = "25.05";

  home.file = builtins.listToAttrs (map mkHomeFile dotfileMappings);

  # Regenerate the theme whenever the GNOME wallpaper changes. The system
  # directories come first so that theme-sync runs with the apt python3, which
  # has Pillow (sudo apt install python3-pil); the Nix profile follows for kitty,
  # nvim and bat.
  systemd.user.services.wallpaper-theme = {
    Unit = {
      Description = "Regenerate the theme when the GNOME wallpaper changes";
      PartOf = [ "graphical-session.target" ];
      After = [ "graphical-session.target" ];
    };
    Service = {
      ExecStart = "${watchWallpaper}";
      Restart = "on-failure";
      RestartSec = 5;
      Environment = [
        "PATH=/usr/local/bin:/usr/bin:/bin:${homeDirectory}/.nix-profile/bin:${homeDirectory}/.local/share/bob/nvim-bin"
      ];
    };
    Install.WantedBy = [ "graphical-session.target" ];
  };

  # zsh/.zsh/plugins/zplug.zsh expects zplug at ~/.zplug on Linux. zplug writes
  # its plugin cache next to itself, so it cannot live in the read-only Nix store.
  home.activation.zplug = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    if [ ! -s "$HOME/.zplug/init.zsh" ]; then
      run ${pkgs.git}/bin/git clone --depth 1 https://github.com/zplug/zplug "$HOME/.zplug"
    fi
  '';
}
