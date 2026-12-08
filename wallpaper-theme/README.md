# wallpaper-theme

Generates one color palette from the current macOS wallpaper and writes it as a theme for every program in these dotfiles. A launchd agent runs it whenever the wallpaper changes.

| File | Description |
|------|-------------|
| `.local/bin/theme-sync` | Reads the wallpaper, builds the palette, renders the templates, and reloads running apps |
| `.config/wallpaper-theme/templates/` | One template per theme format. `{{name}}` becomes `#rrggbb`, `{{name\|strip}}` becomes `rrggbb` |

It needs only macOS `sips` and Python 3; nothing else to install.

## How the palette is built

`theme-sync` reads the most recently set desktop wallpaper from `~/Library/Application Support/com.apple.wallpaper/Store/Index.plist`. A picture wallpaper gives its file; an Aerial gives the thumbnail macOS keeps for it. A built-in extension wallpaper such as Tahoe gives the dark image shipped in its bundle under `/System/Library/ExtensionKit/Extensions`, because macOS hides the wallpaper agent's own cache from launchd jobs. When no image is found, the current theme stays.

The image is clustered in OKLab, then:

- Background and grays take the hue of the most common color, at fixed lightness steps, so the theme stays dark whatever the wallpaper.
- `accent` and `accent2` are the two most vivid colors with clearly different hues.
- Each ANSI color starts from its usual hue and leans up to 20 degrees toward the closest wallpaper color, so red still reads as an error.
- Every text color keeps a 4.5:1 contrast against the background.

Preview the palette for any image without writing files:

```zsh
theme-sync --print ~/Pictures/some.jpg
```

## Where each theme goes

| Program | Generated file | Picked up |
|---------|----------------|-----------|
| Rex | `~/.config/ghostty/themes/wallpaper`, imported by the `dotfiles_theme` action | At once |
| Ghostty | same file, loaded with `config-file = ?themes/wallpaper` | On config reload |
| Kitty | `~/.config/kitty/themes/wallpaper.conf` | At once, through remote control |
| Neovim | `~/.cache/wallpaper-theme/nvim.lua` as vesper.nvim `palette_overrides` | At once, through `:WallpaperThemeReload` |
| fzf | `~/.config/fzf/wallpaper.sh` | New shells |
| bat, tuicr | `Wallpaper.tmTheme`, `wallpaper.toml` | Next run (`bat cache --build` runs automatically) |
| yazi | `flavors/wallpaper.yazi` | Next start |
| Claude Code | `~/.claude/themes/wallpaper.json` | Select `custom:wallpaper` with `/theme` once |
| Zed, ZQLZ | `themes/wallpaper.json` (`Wallpaper`, `Wallpaper (Blurred)`) | Zed at once, ZQLZ on restart |

Generated files are git-ignored. Kitty, Ghostty and Rex fall back to Vesper when the generated file is missing. To go back to Vesper everywhere, point each program's theme setting back at `vesper` and disable the agent.

## Setup

nix-darwin links this package and registers the `wallpaper-theme` launchd agent (`nix/.config/nix/modules/home/darwin.nix`). The agent runs at login and on every change to the wallpaper store; `theme-sync` exits early when the picture itself is unchanged. Its output goes to `~/Library/Logs/wallpaper-theme.log`, including any app that failed to reload and why.

Rex accepts the theme only with Remote Control on (Rex Settings, General). An nvim started before this setup has no `:WallpaperThemeReload`; restart it once.

```zsh
theme-sync           # apply when the wallpaper changed
theme-sync --force   # regenerate anyway, for example after editing a template
```

To add a program, add a template and its target to `TARGETS` at the top of `theme-sync`.
