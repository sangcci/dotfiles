vim.pack.add({
	{ src = "https://github.com/dlyongemallo/diffview-plus.nvim" },
	{ src = "https://github.com/nvim-tree/nvim-web-devicons" },
})

local actions = require("diffview.actions")
require("diffview").setup({
	file_panel = {
		win_config = { position = "right" },
	},
	keymaps = {
		view = {
			["<C-n>"] = actions.select_next_entry,
			["<C-p>"] = actions.select_prev_entry,
		},
		file_panel = {
			["<C-n>"] = actions.select_next_entry,
			["<C-p>"] = actions.select_prev_entry,
		},
		file_history_panel = {
			["<C-n>"] = actions.select_next_entry,
			["<C-p>"] = actions.select_prev_entry,
		},
	},
})

vim.keymap.set("n", "<leader>gg", "<cmd>DiffviewOpen<cr>", { desc = "Open Diffview" })
vim.keymap.set("n", "<leader>gc", "<cmd>DiffviewClose<cr>", { desc = "Close Diffview" })
vim.keymap.set("n", "<leader>gh", "<cmd>DiffviewFileHistory<cr>", { desc = "Open file history" })
vim.keymap.set("n", "<leader>gf", "<cmd>DiffviewFileHistory %<cr>", { desc = "Open current file history" })

-- 폴더 아래 여러 저장소 중 하나를 골라 diff를 새 탭에 연다.
local function repo_status(dir, cwd)
	local result = vim.system({ "git", "-C", dir, "status", "--porcelain", "--branch" }, { text = true }):wait()
	if result.code ~= 0 then
		return
	end
	local lines = vim.split(vim.trim(result.stdout), "\n")
	return {
		dir = dir,
		name = vim.fs.relpath(cwd, dir) or vim.fs.basename(dir),
		branch = lines[1]:gsub("^## ", ""):gsub("%.%.%.%S+", ""),
		changes = #lines - 1,
	}
end

local function pick_repo()
	local cwd = vim.fn.getcwd()
	local repos = {}
	for _, dir in ipairs(require("plugins.git.repos").find(cwd)) do
		table.insert(repos, repo_status(dir, cwd))
	end
	if #repos == 0 then
		vim.notify("No git repository found", vim.log.levels.WARN)
		return
	end
	table.sort(repos, function(a, b)
		if (a.changes > 0) ~= (b.changes > 0) then
			return a.changes > 0
		end
		return a.name < b.name
	end)

	vim.ui.select(repos, {
		prompt = "Repositories",
		format_item = function(repo)
			local changes = repo.changes > 0 and (repo.changes .. " changed") or "clean"
			return string.format("%s  [%s]  %s", repo.name, repo.branch, changes)
		end,
	}, function(repo)
		if repo then
			-- 두 번째 인자로 넘기면 공백이 있는 경로도 나뉘지 않는다.
			require("diffview").open({}, vim.uv.fs_realpath(repo.dir))
		end
	end)
end

vim.keymap.set("n", "<leader>gm", pick_repo, { desc = "Open Diffview for a repository" })

local function git(args)
	local result = vim.system(vim.list_extend({ "git" }, args), { text = true }):wait()
	if result.code == 0 then
		return vim.trim(result.stdout)
	end
end

-- Base branch of the current branch's PR. Without a PR, use the local branch with the fewest
-- commits between it and HEAD so a branch stacked on an unmerged PR compares against that PR's
-- branch. Ties keep the repository default branch.
local function review_base()
	local pr = vim.system({ "gh", "pr", "view", "--json", "baseRefName", "-q", ".baseRefName" }, { text = true }):wait()
	if pr.code == 0 and vim.trim(pr.stdout) ~= "" then
		return vim.trim(pr.stdout)
	end

	local default = git({ "symbolic-ref", "--short", "refs/remotes/origin/HEAD" })
	local base = default and default:gsub("^origin/", "")
	local best = base and tonumber(git({ "rev-list", "--count", default .. "..HEAD" }))
	-- Branches containing HEAD are the current branch or its descendants, not candidates.
	local branches = git({ "for-each-ref", "--no-contains=HEAD", "--format=%(refname:short)", "refs/heads" }) or ""
	for branch in branches:gmatch("[^\n]+") do
		local count = tonumber(git({ "rev-list", "--count", branch .. "..HEAD" }))
		if count and (not best or count < best) then
			base, best = branch, count
		end
	end
	return base
end

-- Open the PR diff (merge base..HEAD) against local files so LSP works on the right side.
vim.keymap.set("n", "<leader>gr", function()
	local base = review_base()
	if not base then
		vim.notify("Could not determine the base branch", vim.log.levels.ERROR)
		return
	end
	vim.notify("Fetching origin/" .. base)
	vim.system({ "git", "fetch", "origin", base }, { text = true }, function(fetch)
		vim.schedule(function()
			if fetch.code ~= 0 then
				vim.notify("git fetch failed; using the local origin/" .. base, vim.log.levels.WARN)
			end
			vim.cmd("DiffviewOpen origin/" .. base .. "...HEAD --imply-local")
		end)
	end)
end, { desc = "Review branch against PR base" })

vim.cmd([[cnoreabbrev <expr> q getcmdtype() ==# ':' && getcmdline() ==# 'q' && luaeval("require('plugins.git.gitsigns').has_diff_window()") ? 'GitsignsDiffClose' : (getcmdtype() ==# ':' && getcmdline() ==# 'q' && luaeval("require('diffview.lib').get_current_view() ~= nil") ? 'DiffviewClose' : 'q')]])
