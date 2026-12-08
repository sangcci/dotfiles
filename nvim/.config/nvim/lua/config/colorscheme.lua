-- theme-sync (wallpaper-theme package) generates this colorscheme from the
-- wallpaper into ~/.local/share/nvim/site/colors/wallpaper.lua, which is on
-- 'runtimepath'. Running nvim instances get it through their server socket.
-- Before the first run the file does not exist yet, so keep the default.
pcall(vim.cmd.colorscheme, "wallpaper")
