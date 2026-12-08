# wallpaper-theme

Generates one color palette from the current macOS wallpaper and writes it as a theme for every program in these dotfiles. A launchd agent runs it whenever the wallpaper changes.

| File | Description |
|------|-------------|
| `.local/bin/theme-sync` | Reads the wallpaper, builds the palette, renders the templates, and reloads running apps |
| `.config/wallpaper-theme/templates/` | One template per theme format. `{{name}}` becomes `#rrggbb`, `{{name\|strip}}` becomes `rrggbb` |
| `tests/test_theme_sync.py` | Tests, one class per part of `theme-sync`; not linked into `$HOME` |

It needs only macOS `sips` and Python 3; nothing else to install.

## How it works

```mermaid
flowchart TD
    login([Login]) -- RunAtLoad --> agent
    store[("Wallpaper store<br/>Index.plist")] -- WatchPaths --> agent["launchd agent<br/>wallpaper-theme"]
    agent --> main["theme-sync main"]
    main --> find["Wallpaper<br/>current_wallpaper"]
    find -- no image --> keep([Keep the current theme, log why])
    find -- image --> same{"fingerprint<br/>same as last run?"}
    same -- yes --> stop([Exit])
    same -- no --> pixels["Pixels<br/>read_pixels: sips to BMP, parse_bmp"]
    pixels --> palette["Palette<br/>build_palette: k-means in OKLab, color roles"]
    palette --> write["Output<br/>write_targets: render every template"]
    write --> files[("Theme files<br/>one per program")]
    write --> reload["Reload<br/>reload_apps"]
    reload --> rex["Rex<br/>rex do dotfiles_theme"]
    reload --> kitty["Kitty<br/>kitten @ set-colors"]
    reload --> nvim["Neovim<br/>:colorscheme wallpaper"]
    reload --> bat["bat<br/>bat cache --build"]
    files -. read on next start or run .-> others["Ghostty, fzf, yazi, tuicr,<br/>Claude Code, Zed, ZQLZ"]
```

`theme-sync` is a single script so launchd can run it directly, split into parts that each do one step:

| Part | Functions | What it does | Tests |
|------|-----------|--------------|-------|
| Wallpaper | `current_wallpaper`, `extension_image` | Finds the image that stands for the current wallpaper | `CurrentWallpaperTest` |
| Pixels | `read_pixels`, `parse_bmp` | Downscales the image with `sips` and decodes the BMP | `ParseBmpTest`, `ReadPixelsTest` |
| Palette | `build_palette`, `kmeans`, `Color` | Turns the pixels into named colors with enough contrast | `BuildPaletteTest`, `ColorTest` |
| Output | `render`, `write_targets` | Fills each template and writes it where its program looks | `RenderTest`, `ShippedTemplatesTest`, `WriteTargetsTest` |
| Reload | `reload_apps`, `run_reload` | Tells running apps to pick up the new theme; logs failures | `RunReloadTest` |
| Change detection | `fingerprint`, `main` | Skips the work when neither the picture nor the templates changed | `MainTest` |

The wallpaper store keeps one entry per display and space. The most recently set desktop decides, and its kind decides where the image comes from:

```mermaid
flowchart TD
    choice["Most recently set desktop choice"] --> kind{Provider}
    kind -- "choice.image" --> picture["The picture file"]
    kind -- "choice.aerials" --> thumb["aerials/thumbnails/ASSET.png"]
    kind -- "other: choice.KIND<br/>maps to extension.KIND" --> bundle{"Bundle image<br/>named dark?"}
    bundle -- yes --> dark["That image<br/>Tahoe, Sequoia"]
    bundle -- no --> cache{"Cached frame<br/>readable?"}
    cache -- yes --> frame["Newest cached frame<br/>Sonoma, Dynamic, by hand only"]
    cache -- no --> none["None<br/>Macintosh, Gradient, or launchd"]
```

## How the palette is built

`theme-sync` reads the most recently set desktop wallpaper from `~/Library/Application Support/com.apple.wallpaper/Store/Index.plist`. A picture wallpaper gives its file; an Aerial gives the thumbnail macOS keeps for it. Built-in macOS wallpapers depend on the kind:

| Kind | Image | Applied automatically |
|------|-------|-----------------------|
| Tahoe, Sequoia | The dark image shipped in the bundle under `/System/Library/ExtensionKit/Extensions` | Yes |
| Sonoma, Dynamic | The frame the wallpaper agent caches in its container | No: macOS hides that container from launchd jobs, so run `theme-sync` by hand |
| Macintosh, Gradient | None; they are drawn live and never cached | No |

When no image is found, the current theme stays and the log says so.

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
| Ghostty | same file, selected with `theme = wallpaper` | On config reload |
| Kitty | `~/.config/kitty/current-theme.conf`, the file `kitty.conf` includes | At once, through remote control |
| Neovim | `~/.local/share/nvim/site/colors/wallpaper.lua`, a colorscheme on `'runtimepath'` | At once, through `:colorscheme wallpaper` on each server socket |
| fzf | `~/.config/fzf/theme`, read through `FZF_DEFAULT_OPTS_FILE` | Next run |
| bat, tuicr | `Wallpaper.tmTheme`, `wallpaper.toml` | Next run (`bat cache --build` runs automatically) |
| yazi | `flavors/wallpaper.yazi` | Next start |
| Claude Code | `~/.claude/themes/wallpaper.json` | Select `custom:wallpaper` with `/theme` once |
| Zed, ZQLZ | `themes/wallpaper.json` (`Wallpaper`, `Wallpaper (Blurred)`) | Zed at once, ZQLZ on restart |

Each program selects the generated theme by its own standard mechanism, with no other theme underneath. Generated files that land inside this repository are git-ignored.

## Setup

nix-darwin links this package and registers the `wallpaper-theme` launchd agent (`nix/.config/nix/modules/home/darwin.nix`). The agent runs at login and on every change to the wallpaper store; `theme-sync` exits early when the picture itself is unchanged. Its output goes to `~/Library/Logs/wallpaper-theme.log`, including any app that failed to reload and why.

Rex accepts the theme only with Remote Control on (Rex Settings, General).

```zsh
theme-sync           # apply when the wallpaper changed
theme-sync --force   # regenerate anyway, for example after editing a template
```

To add a program, add a template and its target to `TARGETS` at the top of `theme-sync`. `ShippedTemplatesTest` then checks that the new template renders without leftover tokens and, for JSON, TOML, and tmTheme, that the result parses.

## Tests

```zsh
python3 -m unittest discover -s wallpaper-theme/tests -v
```

Run from the repository root. The tests build fake wallpaper stores, extension bundles, and home directories in temporary folders, so they neither read nor change the real system. `ReadPixelsTest` is the only one that calls `sips`, and it skips itself where `sips` cannot run, such as inside a sandbox.
