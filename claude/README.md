# claude

[Claude Code](https://code.claude.com) terminal theme.

| File | Description |
|------|-------------|
| `.claude/themes/vesper.json` | Vesper color theme; select it with `/theme` (`custom:vesper`) |

`theme-sync` (see `wallpaper-theme/`) also writes `wallpaper.json` here from the current wallpaper. Select it once with `/theme` (`custom:wallpaper`).

Stow links only the theme into `~/.claude`, so the README is ignored.

```zsh
stow --ignore='^README\.md$' claude
```
