# nix

[nix-darwin](https://github.com/nix-darwin/nix-darwin) configuration.

| Path | Description |
|------|-------------|
| `.config/nix/flake.nix` | nix-darwin flake entry point |
| `.config/nix/flake.lock` | Locked input revisions |
| `.config/nix/modules/home/common.nix` | Cross-platform Home Manager packages and dotfile links |
| `.config/nix/modules/home/darwin.nix` | macOS Home Manager user and dotfiles |
| `.config/nix/modules/home/linux.nix` | Linux (Debian WSL, Ubuntu) Home Manager user settings |
| `.config/nix/modules/darwin/` | macOS system defaults, fonts, Homebrew, and system packages |

Current Darwin host defined in `flake.nix`: `Hyeoks-MacBook-Pro`.

The flake also provides standalone Home Manager profiles for Linux: `sangcci@debian` (Debian on WSL) and `sangcci@ubuntu` (Ubuntu Desktop on the HP EliteBook 845 G7). Both import the same cross-platform Home Manager module as macOS, then add Linux-specific user settings. They manage the Linux user environment, not the operating system itself.

## Debian WSL

Clone this repository inside the WSL Linux home directory (for example, `~/dotfiles`), not under `/mnt/c`. After installing Nix and Home Manager, apply the profile with:

```bash
home-manager switch --flake ~/dotfiles/nix/.config/nix#sangcci@debian
```

The profile installs the shared CLI/development packages and creates out-of-store symlinks for Git, Neovim, Zsh, fzf, bat, yazi, and the Nix configuration. It deliberately excludes macOS-only settings such as AeroSpace and JankyBorders.

Homebrew is used mainly for GUI apps and macOS-specific packages; common CLI tools are kept in Nix where practical.

## Ubuntu Desktop (HP EliteBook 845 G7)

The laptop runs Ubuntu 24.04 LTS to stay close to the AWS EC2 environment used for backend and infrastructure study. The OS and system services are managed by `apt`; Nix only manages the user environment.

1. Update the BIOS first, then install Ubuntu Desktop 24.04 LTS from a USB stick. Secure Boot can stay on.
2. Install the base tools and Nix with the Determinate installer (flakes are enabled by default):

   ```bash
   sudo apt update && sudo apt install -y git curl
   curl --proto '=https' --tlsv1.2 -sSf -L https://install.determinate.systems/nix | sh -s -- install
   ```

3. Clone this repository to `~/dotfiles` and apply the profile (open a new shell first so `nix` is on `PATH`):

   ```bash
   git clone <repository-url> ~/dotfiles
   nix run home-manager/master -- switch --flake ~/dotfiles/nix/.config/nix#sangcci@ubuntu
   ```

4. Make the Nix-installed zsh the login shell. Home Manager cannot do this on a non-NixOS system:

   ```bash
   echo ~/.nix-profile/bin/zsh | sudo tee -a /etc/shells
   chsh -s ~/.nix-profile/bin/zsh
   ```

The Linux profile also clones zplug to `~/.zplug` on the first switch (the zsh config expects it there) and links the Ghostty config. The Ghostty binary itself is not installed by Nix: a Nix-built GUI app cannot find the GPU drivers on Ubuntu, so install it from a native package and let this repository supply only its config.

After the first switch, update with `home-manager switch --flake ~/dotfiles/nix/.config/nix#sangcci@ubuntu`.

Docker, Terraform, and the AWS CLI are not part of the profile. Install Docker Engine from Docker's apt repository so the daemon and kernel integration match what runs on EC2, and install the AWS CLI v2 from AWS's official installer.
