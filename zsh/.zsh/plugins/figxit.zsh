# ── figxit ────────────────────────────────────────────────────────────────────
# Autocomplete popup. Installed by its own script (see zsh/README.md), and
# `figxit setup` is not used because .zshrc is managed here.
[[ -x "$HOME/.local/bin/figxit" ]] || return 0

eval "$("$HOME/.local/bin/figxit" init zsh)"
