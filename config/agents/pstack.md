# pstack in any harness

pstack skills are written for Cursor. This file maps their Cursor names to
Claude Code, Codex, Grok, Antigravity (`agy`) and Pi. Read it once per session
before following a pstack skill. Where it and the adapter shipped in the
pstack folder (`docs/harness/claude-code.md`) both cover a row, this file wins.

`<pstack>` is `~/src/github.com/cursor/plugins/pstack`: it holds `skills/`,
`agents/` and `docs/`. Each skill is linked by name into `~/.claude/skills/`
and `~/.agents/skills/`; pstack is not installed as a plugin anywhere. If a
Cursor field has no row here, drop it and say so. Never pass a field or value
your tool's schema rejects.

## The target repository

Sessions often start in one folder, such as a home repository, and work on a
repository somewhere else. Before the first delegate, name the repository the
work changes by its absolute path, `<repo>`, and keep every delegate there:

- A CLI run starts in `<repo>`, or in its worktree: `cd <repo> && claude -p
  ...`, `codex exec -C <repo> ...`. The CLI then reads that repository's own
  `AGENTS.md` or `CLAUDE.md`.
- A native subagent starts where you are, so its brief begins `Work in
  <repo>. Read <repo>/AGENTS.md (else CLAUDE.md) before anything else.`
- Run git against `<repo>`: `git -C <repo> status`. Make a worktree with
  `git -C <repo> worktree add ../<repo-name>-<branch> -b <branch>`, beside
  the repository. Never use your harness's own worktree isolation (Claude
  Code's `isolation: "worktree"`): it branches the folder you started in.

## Where a subagent runs

Each `Task` call names a model slug, taken from Models below. Run it natively only when your harness is
built around that family:

| Harness | Runs natively |
| --- | --- |
| Claude Code | `claude-*` |
| Antigravity | `gemini-*` |
| Codex, Grok, Pi | none |

Every other slug runs headless through that vendor's CLI, from the shell.
`-p` takes the prompt as its value in `agy` and `grok`, so keep the order:

| Slug | Command |
| --- | --- |
| `claude-<family>-<version>-<effort>[-fast]` | `claude -p --model <family> --effort <effort> "<brief>"`. Drop `-fast`. |
| `gemini-*` | `agy --model <slug> -p "<brief>"`. The slug is an `agy models` id as written. |
| `gpt-<version>-<name>-<effort>`, such as `gpt-6.2-sol-medium` | `codex exec -m gpt-<version>-<name> -c model_reasoning_effort=<effort> "<brief>"` |
| `grok-*` | `grok -p "<brief>" --model <slug> --always-approve` |
| `auto`, `inherit-parent`, no slug | Native, with no model. Pi has no subagent tool: do the work yourself. |

Each CLI is set to run without approval prompts. Tell the user once per
session which roles ran through a CLI.

A CLI run is a delegate with no tool to spawn agents of its own and no view of
your session. So:

- Start its brief with `You are a delegate. Do not spawn subagents or run
  another agent CLI.` Then the brief as the skill asks, with absolute paths.
- Run it in the background with `< /dev/null` (`codex exec` otherwise waits
  for more input), send stdout to a file in a temporary folder, and read that
  file when it exits. Run independent seats at the same time.
- Read-only seats (reviews, panels) say `Do not edit files.` in the brief.
  Check `git status` afterward.
- A seat that edits runs in its own worktree of `<repo>`: `cd` there before
  the command.

## Tools

| Cursor | Use |
| --- | --- |
| `Task`, run natively | Your subagent tool: `Agent` in Claude Code, `spawn_agent` in Codex, `spawn_subagent` in Grok, `invoke_subagent` in Antigravity. |
| `AskQuestion` | Your tool for asking the user, if you have one. Otherwise ask in plain text. Headless (`-p`, `exec`), ask in plain text. |
| Open a todolist, or copy steps into the todolist tool | Your plan or todo tool, if you have one. Otherwise keep the list in your reply and update it at each phase. |
| Run another pstack skill (`/name` or "the **name** skill") | Read `<pstack>/skills/<name>/SKILL.md` and follow it. |
| `Grep`, `Glob` | `rg` in the shell when you have no such tool. |

When you tell the user to type a skill: `$<name>` in Codex, `/skill:<name>` in Pi,
and `/<name>` in Claude Code, Grok and Antigravity.

## Subagent fields

| Cursor | Use |
| --- | --- |
| `subagent_type: generalPurpose` | Your general-purpose subagent. |
| `poteto-agent`, `comment-sicko` | Your general-purpose subagent, or a CLI run. The brief's first line is `Read <pstack>/agents/<name>.md and follow it.`, with `<pstack>` expanded. For `poteto-agent` add the absolute path of `<pstack>/skills/poteto-mode/SKILL.md`. Ignore the `model:` line in those files: the role's slug decides, as above. |
| `readonly: true` | A read-only subagent if you have one. Otherwise say `Do not edit files.` in the brief and check `git status` afterward. |
| `environment: "cloud"` | A worktree of `<repo>` on the branch or commit the skill names, made as in The target repository. |
| `environment: "local"` | Omit. |
| `cloud_base_branch: <b>` | The worker checks out `<b>` first. |
| `run_in_background: true` | Run in the background if your tool can. |
| `resume` | Start a new agent and paste the earlier result into its brief. |
| `file_attachments` | List the paths in the brief. |

## Models

These role lines replace the defaults in every pstack skill, in every
harness, Claude Code included. Do not run `/setup-pstack`, and ignore any
`pstack-models` rule. A role a skill names that is not here keeps the
skill's default. A panel role's list starts one agent per entry.

```
feature, refactoring: claude-opus-5-5-high
bug-fix: claude-opus-5-5-high
perf-issue: claude-opus-5-5-high
hillclimb: gpt-6.2-sol-high
judgment and prose: claude-opus-5-5-high
swarm workers: gpt-6.2-sol-medium
arena runners: claude-fable-5-2-high, gpt-6.2-astra-medium, gemini-4-neon-high
arena cross-judge pool: gpt-6.2-astra-medium, gemini-4-neon-high
interrogate reviewers: gpt-6.2-astra-medium, gemini-4-neon-high, claude-fable-5-2-high
```

Verification runs on the `swarm workers` line, so Codex checks what Claude
writes. Arena's judge must be another vendor than you: Fable and Opus are one
vendor, Astra and Sol another.

Never run a Claude model in fast mode. Drop `-fast` from any slug a skill
names, and do not follow poteto-mode's "Opus 5.5 always runs its `-fast`
slug". In Claude Code, a native `claude-<family>-<version>-<effort>` is
`Agent` with `model: "<family>"` and `effort: "<effort>"`.

When a skill raises or lowers a level, move the last token along `low` <
`medium` < `high` < `xhigh`, keep the model, and never go above `xhigh`.
If a CLI rejects a model or effort, fall back to the skill's default for
that role, and say so.

## Paths

| Cursor | Use |
| --- | --- |
| `~/.cursor/plugins/`, `.cursor-plugin/plugin.json` | `<pstack>` |
| `.cursor/skills/`, `~/.cursor/skills/` | `.agents/skills/`, `~/.agents/skills/` (Claude Code: `.claude/skills/`) |
| `.cursor/rules/*.mdc`, always-applied rules | `AGENTS.md`, or `CLAUDE.md` in Claude Code |
| `https://github.com/cursor/plugins/blob/main/pstack/<path>` | `<pstack>/<path>` when it exists. Give the user the URL when they need a link. |
| Transcripts in `~/.cursor/projects/<slug>/agent-transcripts/` | Your own harness's session files, if you know where they are. Otherwise skip the step with the line below. |

## Cursor-only features

Cursor Automations, Bugbot, Cursor cloud agents, Cursor Projects and the
built-in PR tool exist only in Cursor. When a step needs one, write one line,
`Skipped outside Cursor: <step>. <reason>.`, and go on. Do not stop, ask or
retry. Bugbot comments on a PR are ordinary review threads and need no skip.
For a PR, use the forge command the step gives, such as `gh pr create`.

`/deslop` and the other `cursor-team-kit` skills are not installed. Clean a
diff with the `no-comments` skill instead.
