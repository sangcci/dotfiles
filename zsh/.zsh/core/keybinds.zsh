# ── Key bindings ──────────────────────────────────────────────────────────────
# EDITOR가 nvim이면 zsh가 vi 모드를 고르므로 emacs 모드를 명시한다.
bindkey -e

# zsh 기본값(줄 전체 삭제) 대신 커서 앞만 지운다.
bindkey '^u' backward-kill-line

if (( $+widgets[autosuggest-accept] )); then
  bindkey '^ ' autosuggest-accept
  bindkey '^f' autosuggest-accept
fi

if (( $+widgets[history-substring-search-up] )); then
  bindkey '^p' history-substring-search-up
fi

if (( $+widgets[history-substring-search-down] )); then
  bindkey '^n' history-substring-search-down
fi
