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
  does not know where Pi keeps its transcripts.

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

## Codex account switching

On the new Mac, apply bootstrap as shown above, then install Codex and open a new
login shell:

```sh
./scripts/install-ai --apply codex
exec zsh -l
```

Bootstrap links `codex-switch` into `~/.local/bin`; `jq` is already in `Brewfile`.
Create `~/.codex/config.toml` if needed and set this key at the top level, before
any `[section]`. Update an existing key instead of adding a duplicate:

```toml
cli_auth_credentials_store = "file"
```

Quit the Codex/ChatGPT desktop app and all Codex CLI/app-server processes before
switching. The command refuses to switch while clients are running; it does not
close them for you. Sign in to each account once on the new Mac:

```sh
codex-switch a            # First use: browser login for account a
codex-switch b            # First use: browser login for account b
codex-switch a            # Switch to the saved account
codex-switch              # Show the current account and saved slots
codex-switch b --relogin  # Replace an expired login
```

Reopen the app or CLI after switching. Config, history and plugins stay shared;
only `auth.json` changes. Credentials and saved slots stay in `~/.codex`, outside
this repository. If `CODEX_HOME` is set, use that directory for both configuration
and credentials. Sign in afresh on each Mac rather than copying token files, and
do not run `codex logout` between switches.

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

Tests use temporary homes and stubbed login/process checks; they do not install
packages, use real credentials or switch the current Mac's account.
