vim.pack.add({
	{ src = "https://github.com/nvim-neo-tree/neo-tree.nvim", version = vim.version.range("3") },
	{ src = "https://github.com/nvim-lua/plenary.nvim" },
	{ src = "https://github.com/MunifTanjim/nui.nvim" },
	{ src = "https://github.com/nvim-tree/nvim-web-devicons" },
})

require("neo-tree").setup({
	window = {
		position = "right",
	},
	default_component_configs = {
		indent = {
			with_expanders = false,
		},
		modified = {
			symbol = "",
		},
		name = {
			use_git_status_colors = true,
		},
		git_status = {
			symbols = {
				added = "",
				modified = "",
				deleted = "",
				renamed = "",
				untracked = "",
				ignored = "",
				unstaged = "",
				staged = "",
				conflict = "",
			},
		},
	},
	filesystem = {
		filtered_items = {
			hide_dotfiles = false,
			hide_gitignored = false,
		},
		follow_current_file = { enabled = true },
		group_empty_dirs = false,
		window = {
			mappings = {
				["-"] = "close_window",
			},
		},
	},
})

vim.keymap.set("n", "-", "<CMD>Neotree filesystem reveal_force_cwd<CR>", { desc = "Focus file explorer" })

-- Let the selection bar cover the indent markers on its row. A highlight
-- group cannot do this: the cursor line changes only the background, so the
-- markers keep their color. Paint the markers on the cursor row with the
-- NeoTreeIndentMarkerCursorLine group (marker color = bar color) instead.
local cursor_marker_ns = vim.api.nvim_create_namespace("NeoTreeCursorLineMarkers")
local indent_markers = { "│", "└" }

local function hide_cursor_line_markers(buf)
	vim.api.nvim_buf_clear_namespace(buf, cursor_marker_ns, 0, -1)
	local win = vim.fn.bufwinid(buf)
	if win == -1 then
		return
	end
	local row = vim.api.nvim_win_get_cursor(win)[1] - 1
	local line = vim.api.nvim_buf_get_lines(buf, row, row + 1, false)[1] or ""
	-- Markers sit in the indent, before the first letter of the file name.
	local name_start = line:find("%w") or #line + 1
	for _, marker in ipairs(indent_markers) do
		local from = 1
		while true do
			local s, e = line:find(marker, from, true)
			if not s or s >= name_start then
				break
			end
			vim.api.nvim_buf_set_extmark(buf, cursor_marker_ns, row, s - 1, {
				end_col = e,
				hl_group = "NeoTreeIndentMarkerCursorLine",
				priority = 250,
			})
			from = e + 1
		end
	end
end

vim.api.nvim_create_autocmd("FileType", {
	group = vim.api.nvim_create_augroup("NeoTreeCursorLineMarkers", { clear = true }),
	pattern = "neo-tree",
	callback = function(args)
		vim.api.nvim_create_autocmd({ "CursorMoved", "BufEnter", "TextChanged" }, {
			buffer = args.buf,
			callback = function()
				hide_cursor_line_markers(args.buf)
			end,
		})
	end,
})

local neo_tree_quit_group = vim.api.nvim_create_augroup("CloseNeoTreeWithCodeWindow", { clear = true })
vim.api.nvim_create_autocmd("QuitPre", {
	group = neo_tree_quit_group,
	callback = function()
		if vim.bo.filetype == "neo-tree" or vim.bo.buftype ~= "" then
			return
		end
		vim.cmd("silent! Neotree close filesystem")
	end,
})
