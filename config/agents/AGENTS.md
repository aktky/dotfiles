# Global instructions

Every line here answers something an agent got wrong. Add a line when one
does; keep the file short.

- Tool configuration on this machine lives in `~/src/github.com/aktky/dotfiles`.
  Don't edit config files under `~` directly: change the dotfiles repo, then
  apply it with `./scripts/bootstrap --apply` (links) or
  `./scripts/ai-config --apply` (AI CLI settings).
- Prefer what a tool already does over a new script, command, skill or
  setting. Propose the simplest version first and say what it leaves out.
- Commit and push only when asked.
- To get another agent's answer without opening a pane, run it headlessly:
  `codex exec "..."`, `grok -p "..." --always-approve`, `agy -p "..."`,
  `claude -p "..."`. Check `--help` for anything else.
- Only Grok can search X (Twitter). For research that needs X posts, ask Grok
  that way, and check the claims that matter against primary sources.
- pstack skills (`poteto-mode`, `principle-*` and the rest linked from
  `~/src/github.com/cursor/plugins/pstack/skills`) are written for Cursor.
  Before following one, read
  `~/src/github.com/aktky/dotfiles/config/agents/pstack.md`.
