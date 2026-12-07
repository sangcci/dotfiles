-- Rex key bindings. Rex defaults already cover:
--   cmd+t new tab, cmd+d split right, shift+cmd+d split down,
--   cmd+n new session, cmd+k session picker.

-- Tabs
rex.bind("alt+n", "client.tab.next")
rex.bind("alt+p", "client.tab.previous")
rex.bind("cmd+w", "client.tab.close")

-- Close the session only after confirming.
rex.action{
  name = "confirm_session_close",
  title = "Close Session…",
  run = function(ctx, args)
    local choice = rex.ui.pick{
      title = "Close this session?",
      items = {
        { id = "close", title = "Close Session" },
        { id = "cancel", title = "Cancel" },
      },
    }
    if choice == "close" then
      rex.client.queue("session.close", {})
    end
  end,
}
rex.bind("shift+cmd+w", "confirm_session_close")

-- Sessions
rex.bind("alt+shift+n", "session.next")
rex.bind("alt+shift+p", "session.previous")

-- Pane focus (with shift, so Ctrl+h/j/k/l still reach programs such as nvim)
rex.bind("ctrl+shift+h", "pane.focus", { direction = "left" })
rex.bind("ctrl+shift+j", "pane.focus", { direction = "down" })
rex.bind("ctrl+shift+k", "pane.focus", { direction = "up" })
rex.bind("ctrl+shift+l", "pane.focus", { direction = "right" })

-- Theme: Rex keeps its theme in app settings, not in this file. This action
-- imports the Vesper theme from the dotfiles Ghostty package and selects it.
-- Run "Apply Dotfiles Theme" from the command palette, or `rex do dotfiles_theme`.
rex.action{
  name = "dotfiles_theme",
  title = "Apply Dotfiles Theme",
  run = function(ctx, args)
    rex.client.queue("client.theme.import", {
      path = os.getenv("HOME") .. "/dotfiles/ghostty/.config/ghostty/themes/vesper",
    })
  end,
}
