# ── Common ────────────────────────────────────────────────────────────────────
_dotfiles_prepend_path "$HOME/.local/bin"
_dotfiles_prepend_path "$HOME/.cargo/bin"
_dotfiles_prepend_path "$HOME/.local/share/bob/nvim-bin"

# ── OS-specific base paths ────────────────────────────────────────────────────
case "$DOTFILES_OS" in
  macos)
    _dotfiles_prepend_path "/opt/homebrew/bin"
    ;;
esac

# ── Rex ───────────────────────────────────────────────────────────────────────
# Rex 터미널은 REX_BIN_DIR을 PATH 앞에 넣지만, 셸 시작 파일이 PATH를 다시 설정하면 빠질 수 있어 다시 앞에 붙인다.
if [[ -n "$REX_BIN_DIR" ]]; then
  _dotfiles_prepend_path "$REX_BIN_DIR"
fi
