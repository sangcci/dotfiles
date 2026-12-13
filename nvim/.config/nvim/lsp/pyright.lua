-- NOTE: use the uv managed python. Resolve it per machine instead of hardcoding
-- the platform-specific path. Leave pythonPath unset when uv has none, so
-- pyright falls back to its own detection.
local function uv_python()
	if vim.fn.executable("uv") == 0 then
		return nil
	end
	local path = vim.fn.system({ "uv", "python", "find", "--managed-python" })
	if vim.v.shell_error ~= 0 then
		return nil
	end
	return vim.trim(path)
end

return {
	settings = {
		python = {
			pythonPath = uv_python(),
		},
	},
}
