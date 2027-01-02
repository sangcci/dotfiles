local M = {}

-- git 저장소 안이면 그 저장소, 아니면 두 단계 아래까지의 저장소들이다.
function M.find(cwd)
	local root = vim.fs.root(cwd, ".git")
	if root then
		return { root }
	end

	local dirs = {}
	for _, pattern in ipairs({ "*/.git", "*/*/.git" }) do
		for _, marker in ipairs(vim.fn.globpath(cwd, pattern, false, true)) do
			table.insert(dirs, vim.fs.dirname(marker))
		end
	end
	return dirs
end

return M
