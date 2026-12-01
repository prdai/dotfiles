vim.g.maplocalleader = ","
vim.opt.number = true
vim.opt.mouse = "a"
vim.opt.ignorecase = false
vim.opt.smartcase = false
vim.opt.hlsearch = false
vim.opt.wrap = true
vim.opt.breakindent = true
vim.opt.expandtab = true
vim.opt.termguicolors = true
vim.opt.completeopt = { "menu", "menuone", "noselect" }
vim.opt.clipboard = "unnamedplus"
vim.opt.autoread = true

-- autoread only fires on a check; run one when focus returns, so edits made
-- by an agent or git in another pane show up without :e
vim.api.nvim_create_autocmd({ "FocusGained", "BufEnter", "TermLeave" }, {
	group = vim.api.nvim_create_augroup("dotfiles-checktime", { clear = true }),
	command = "checktime",
})

vim.filetype.add({
	extension = {
		bal = "ballerina",
		j2 = "jinja",
		jinja = "jinja",
		jinja2 = "jinja",
	},
})
