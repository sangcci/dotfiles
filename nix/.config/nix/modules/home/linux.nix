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
  ];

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

  # zsh/.zsh/plugins/zplug.zsh expects zplug at ~/.zplug on Linux. zplug writes
  # its plugin cache next to itself, so it cannot live in the read-only Nix store.
  home.activation.zplug = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    if [ ! -s "$HOME/.zplug/init.zsh" ]; then
      run ${pkgs.git}/bin/git clone --depth 1 https://github.com/zplug/zplug "$HOME/.zplug"
    fi
  '';
}
