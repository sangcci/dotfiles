-- 현재 마크다운 파일을 오른쪽 split의 터미널에서 leaf --watch로 미리 본다.
-- leaf는 파일을 직접 읽으므로 저장해야 변경이 반영된다.
local function open_leaf()
	if vim.fn.executable("leaf") == 0 then
		vim.notify("leaf가 설치되어 있지 않다 (brew install leaf-markdown-viewer)", vim.log.levels.ERROR)
		return
	end

	local file = vim.api.nvim_buf_get_name(0)
	if file == "" or vim.bo.filetype ~= "markdown" then
		vim.notify("마크다운 파일에서만 쓸 수 있다", vim.log.levels.WARN)
		return
	end

	if vim.bo.modified then
		vim.cmd("write")
	end

	vim.cmd("vnew")
	-- :terminal은 인자를 공백으로 이어 붙이므로, 경로가 쪼개지지 않게 리스트로 직접 실행한다.
	vim.fn.jobstart({ "leaf", "--watch", file }, { term = true })
	vim.cmd("startinsert")
end

vim.keymap.set("n", "<leader>ml", open_leaf, { desc = "Markdown leaf preview" })
