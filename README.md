# dotfiles

Personal Mac setup. Requires Command Line Tools and [Homebrew](https://brew.sh).

```sh
./scripts/bootstrap          # Preview
./scripts/bootstrap --apply  # Install Brewfile packages and symlink config
./scripts/doctor             # Check packages and links
```

Back up and move conflicting files before applying; bootstrap never overwrites them.
Keep Git identity and signing settings in `~/.config/git/config.local`
(see the SSH setup below).
After applying, edits to this clone affect live settings through symlinks; use a
separate worktree for review. To undo, remove only this repo's links and restore backups.

## Tools

- Shared tools: edit `Brewfile`, preview, apply, then run doctor.
- AI CLIs: `./scripts/install-ai` previews; `./scripts/install-ai --apply` installs
  Claude, Codex, Grok, Cursor, Antigravity (`agy`) and Pi through their official
  installers. Pi's needs the `node` from `Brewfile`. Pass names to select a subset. Sign in through each CLI;
  credentials stay outside this repo.
- Updates: `claude update`, `grok update`, `cursor-agent update`, `pi update`; `agy`
  self-updates; for Codex, rerun `./scripts/install-ai --apply codex`. Keep
  vendor auto-updates enabled.
  Use `grok` and `cursor-agent`, not the ambiguous `agent` command.
- The Antigravity installer runs `agy install` to configure the shell. `~/.zshrc`
  and `~/.zprofile` link into this repo, so `install-ai` warns if any installer
  changes tracked files; review and revert unwanted edits.
- Project runtimes and dependencies: keep declarations and lockfiles in that project.
  For Python, `uv` is managed in `Brewfile`. Use `uv python install <version>`
  for the runtime specified by the project, then sync its committed lockfile.
- `node` is in `Brewfile` for command-line tools that only need some Node.js on
  `PATH`, in every shell. It follows Homebrew's current release, unpinned.

Apply uses `brew bundle install --no-upgrade`; explicit updates use
`brew bundle upgrade --file=./Brewfile`. Removing entries does not uninstall packages.
Brewfile does not pin versions. Doctor reports unmanaged Homebrew leaves/casks,
not every installed tool; `--strict` makes those findings fail the check.

## AI CLI settings

`config/claude/settings.json`, `config/codex/config.toml`,
`config/grok/config.toml`, `config/agy/settings.json` and
`config/pi/settings.json` hold the settings this
repo owns for each AI CLI, in the tool's own format. Today that includes full access
for every tool: no approval prompts, and no sandbox where the tool has one
(`bypassPermissions` in Claude Code, `approval_policy = "never"` with
`sandbox_mode = "danger-full-access"` in Codex, `always-approve` in Grok,
`toolPermission: always-proceed` in Antigravity). Pi never asks, so it has no
such setting; its file tunes it for local models with a 32K to 64K context:

- `defaultThinkingLevel: off`. Raise it with `/thinking` for a hard task.
- `compaction`: start at 8,192 free tokens and keep the last 8,192. Pi's
  defaults (16,384 and 20,000) keep more than a 32K window has left.
- `skills`: hides `handoff`, which Pi finds in `~/.agents/skills` but which
  does not know where Pi keeps its transcripts. It also loads web search from
  a clone of [pi-skills](https://github.com/badlogic/pi-skills), which needs a
  Brave Search API key as `BRAVE_API_KEY` in `~/.zshrc.local`:

  ```sh
  git clone https://github.com/badlogic/pi-skills ~/src/github.com/badlogic/pi-skills
  npm install --ignore-scripts --prefix ~/src/github.com/badlogic/pi-skills/brave-search
  ```

Which models Pi can reach (`~/.pi/agent/models.json`) is not managed here.

```sh
./scripts/ai-config                 # Preview what would change
./scripts/ai-config --apply         # Merge into the live config files
./scripts/ai-config --apply codex   # One tool only
```

`bootstrap` previews and applies these along with the links, and `doctor`
fails when a live file differs from what is listed here.

Applying merges each file into the tool's live config: settings listed here
win, and everything else in the live file stays. The live files are not
symlinked or overwritten, because the tools write their own state into them
(Codex keeps plugins, trusted projects, hook hashes and paths that change with
each app version in `config.toml`). Running sessions keep their settings; new
ones pick up the change.

- To change a setting, edit the file here and apply. A setting changed inside
  a tool shows up in the preview as a difference until it is copied here.
- Removing a setting here leaves it in the live file; remove it there too.
- The TOML files take single-line `key = value` entries under plain
  `[section]` headers.

## Agent instructions

`config/agents/AGENTS.md` is the one global instruction file for every agent.
Bootstrap links it to `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`,
`~/.gemini/AGENTS.md` (Antigravity), `~/.grok/rules/AGENTS.md` and
`~/.pi/agent/AGENTS.md`. Keep it
short: add a line when an agent gets something wrong, not before.

## Agent skills

`skills/<name>/` holds the skills every project shares. Bootstrap links each
directory to `~/.claude/skills/<name>` (Claude Code) and `~/.agents/skills/<name>`
(Codex; Grok reads both), so one copy serves all the agents and edits here are
live. The directory is linked rather than its files because Codex ignores a
`SKILL.md` that is itself a symlink. To add a skill, create `skills/<name>/SKILL.md` and run
`./scripts/bootstrap --links-only --apply`.

`handoff` passes the current conversation to another agent in a Rex pane beside
it, using only the `rex` command: the other agent reads the transcript file.

Skills a tool installs for itself, such as Rex's `rex skill setup`, stay with
that tool and are not kept here.

### pstack

[pstack](https://github.com/cursor/plugins/tree/main/pstack) is used from a
clone, so `git pull` updates it everywhere:

```sh
git clone https://github.com/cursor/plugins ~/src/github.com/cursor/plugins
./scripts/bootstrap --links-only --apply
```

Once the clone exists, bootstrap links each of its skills by name, like
`skills/` here, because Claude Code and Antigravity do not look in subfolders.
pstack is not installed as a Claude Code plugin. After a pull that adds or
removes a skill, run bootstrap again and delete the dangling link it leaves.

pstack's skills use Cursor's tool and model names. `config/agents/pstack.md`
maps them for every tool, and `AGENTS.md` tells agents to read it first. A
subagent on a model the current tool does not run natively, such as Gemini from
Claude Code or Claude from Codex, runs headless through that vendor's CLI.
Which model takes each pstack role is set there too, for every tool, in place
of `/setup-pstack`: Claude writes and judges, Codex verifies and reviews, and
Gemini sits on review panels. Claude models never run in fast mode.

## 1Password and GitHub

In 1Password Settings → Developer, enable CLI integration and the SSH Agent.
Reuse your authentication and signing keys; export only their **public** keys as
`~/.ssh/github-auth.pub` and `~/.ssh/github-signing.pub`. Register them on GitHub
as Authentication and Signing keys if not already registered.

On a new Mac, after bootstrap:

```sh
mkdir -p ~/.ssh ~/.config/git
chmod 700 ~/.ssh
test -e ~/.ssh/config || test -L ~/.ssh/config || install -m 600 config/ssh/config.example ~/.ssh/config
test -e ~/.config/git/config.local || test -L ~/.config/git/config.local || install -m 600 config/git/config.local.example ~/.config/git/config.local
```

Fill in your name/email in `~/.config/git/config.local`. If these files already
exist, merge the templates instead. With the public keys in place:

```sh
printf '%s %s\n' "$(git config user.email)" "$(cat ~/.ssh/github-signing.pub)" >> ~/.ssh/allowed_signers
./scripts/check-1password --authenticate
ssh -T git@github.com
```

Verify a new GitHub host fingerprint against [GitHub's published keys](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints).
GitHub's successful SSH greeting exits with status 1. Use SSH remotes
(`git@github.com:OWNER/REPO.git`); subsequent commits are signed automatically.
Check a signed commit with `git verify-commit HEAD`.

For secrets, use `op signin` and `op run --env-file=.env.1password.local -- <command>`
in the same shell; the ignored env file contains `op://` references.
Desktop integration uses your account permissions, not per-project restrictions.

## Check changes

```sh
python3 -m unittest discover -s tests
for script in scripts/*; do bash -n "$script"; done
for config in config/zsh/*; do zsh -n "$config"; done
```

Tests use temporary homes and stubbed external checks; they do not install
packages or use real credentials.
