{ config, ... }:

let
  dotfilesDirectory = "${config.home.homeDirectory}/dotfiles";

  dotfileMappings = [
    {
      target = ".config/aerospace";
      source = "aerospace/.config/aerospace";
    }
    {
      target = ".config/borders";
      source = "jankyborders/.config/borders";
    }
    {
      target = ".config/kitty/kitty.conf";
      source = "kitty/.config/kitty/kitty.conf";
    }
    {
      target = ".config/kitty/tab_bar.py";
      source = "kitty/.config/kitty/tab_bar.py";
    }
    {
      target = ".config/kitty/themes";
      source = "kitty/.config/kitty/themes";
    }
    {
      target = ".obsidian/snippets";
      source = "obsidian/.obsidian/snippets";
    }
    {
      target = ".config/wallpaper-theme";
      source = "wallpaper-theme/.config/wallpaper-theme";
    }
    {
      target = ".local/bin/theme-sync";
      source = "wallpaper-theme/.local/bin/theme-sync";
    }
  ];

  mkHomeFile = mapping: {
    name = mapping.target;
    value.source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDirectory}/${mapping.source}";
  };

  homeDirectory = config.home.homeDirectory;
in
{
  home.stateVersion = "25.05";

  home.file = builtins.listToAttrs (map mkHomeFile dotfileMappings);

  # Regenerate the theme whenever the wallpaper store changes. theme-sync
  # exits early when the picture itself is the same.
  launchd.agents.wallpaper-theme = {
    enable = true;
    config = {
      ProgramArguments = [ "${homeDirectory}/.local/bin/theme-sync" ];
      WatchPaths = [
        "${homeDirectory}/Library/Application Support/com.apple.wallpaper/Store/Index.plist"
      ];
      RunAtLoad = true;
      ThrottleInterval = 5;
      EnvironmentVariables.PATH = builtins.concatStringsSep ":" [
        "/etc/profiles/per-user/${config.home.username}/bin"
        "/run/current-system/sw/bin"
        "${homeDirectory}/.local/share/bob/nvim-bin"
        "/opt/homebrew/bin"
        "/usr/bin"
        "/bin"
        "/usr/sbin"
      ];
      StandardOutPath = "${homeDirectory}/Library/Logs/wallpaper-theme.log";
      StandardErrorPath = "${homeDirectory}/Library/Logs/wallpaper-theme.log";
    };
  };
}
