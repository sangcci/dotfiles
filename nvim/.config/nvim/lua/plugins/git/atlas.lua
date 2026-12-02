-- GitHub PR과 이슈를 다룬다. 인증은 gh CLI 로그인을 그대로 사용한다.
vim.pack.add({
	{ src = "https://github.com/emrearmagan/atlas.nvim" },
	{ src = "https://github.com/nvim-tree/nvim-web-devicons" },
})

local function github_repo(dir)
	local result = vim.system({ "git", "-C", dir, "remote", "get-url", "origin" }, { text = true }):wait()
	if result.code == 0 then
		local path = vim.trim(result.stdout):match("github%.com[^:/]*[:/](.+)$")
		return path and (path:gsub("/$", ""):gsub("%.git$", ""))
	end
end

-- Neovim을 켠 위치의 저장소로 검색 범위를 좁힌다. git 저장소 안이면 그 저장소,
-- 아니면 두 단계 아래까지의 저장소들이다. 하나도 없으면 범위를 제한하지 않는다.
local function repo_scope()
	local cwd = vim.fn.getcwd()
	local root = vim.fs.root(cwd, ".git")
	local dirs = root and { root } or {}
	if not root then
		for _, pattern in ipairs({ "*/.git", "*/*/.git" }) do
			for _, marker in ipairs(vim.fn.globpath(cwd, pattern, false, true)) do
				table.insert(dirs, vim.fs.dirname(marker))
			end
		end
	end

	local qualifiers = {}
	for _, dir in ipairs(dirs) do
		local repo = github_repo(dir)
		if repo then
			table.insert(qualifiers, "repo:" .. repo)
		end
	end
	return table.concat(qualifiers, " ")
end

local scope = repo_scope()
-- 범위가 없을 때 "All open"이 GitHub 전체를 검색하지 않게 한다.
local fallback = scope == "" and " involves:@me" or ""

local function view(name, key, search)
	return { name = name, key = key, search = vim.trim(search .. " " .. scope) }
end

require("atlas").setup({
	providers = {
		github = {},
	},
	pulls = {
		github = {
			views = {
				view("Authored", "1", "is:pr is:open author:@me archived:false"),
				view("Reviewing", "2", "is:pr is:open review-requested:@me archived:false"),
				view("All open", "3", "is:pr is:open archived:false" .. fallback),
			},
		},
	},
	issues = {
		github = {
			views = {
				view("Assigned", "1", "is:issue is:open assignee:@me archived:false"),
				view("All open", "2", "is:issue is:open archived:false" .. fallback),
			},
		},
	},
})

vim.keymap.set("n", "<leader>gl", "<cmd>Atlas pulls github<cr>", { desc = "List pull requests (Atlas)" })
vim.keymap.set("n", "<leader>gI", "<cmd>Atlas issues github<cr>", { desc = "List issues (Atlas)" })
