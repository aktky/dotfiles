#!/bin/bash
set -euo pipefail
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
target_home="$HOME"
links() {
  printf '%s\n' 'config/zsh/zprofile|.zprofile' 'config/zsh/zshrc|.zshrc' \
    'config/git/config|.gitconfig' 'config/git/ignore|.config/git/ignore' \
    'config/tmux/tmux.conf|.tmux.conf' 'config/vim/vimrc|.vimrc' \
    'config/agents/AGENTS.md|.claude/CLAUDE.md' 'config/agents/AGENTS.md|.codex/AGENTS.md' \
    'config/agents/AGENTS.md|.gemini/AGENTS.md' 'config/agents/AGENTS.md|.grok/rules/AGENTS.md' \
    'config/agents/AGENTS.md|.pi/agent/AGENTS.md'
  # Each skills/<name>/ directory goes to both places agents look for
  # user-level skills: Claude Code reads ~/.claude/skills, Codex reads
  # ~/.agents/skills, and Grok reads both. The directory is linked, not the
  # files in it: Codex ignores a SKILL.md that is itself a symlink.
  local dir
  for dir in "$repo_root"/skills/*/; do
    [[ -f "${dir}SKILL.md" ]] || continue
    dir="${dir#"$repo_root"/}"; dir="${dir%/}"
    printf '%s|.claude/%s\n%s|.agents/%s\n' "$dir" "$dir" "$dir" "$dir"
  done
  # pstack's skills (github.com/cursor/plugins) go to the same two places,
  # once a clone exists. Each is linked by name: Claude Code and Antigravity
  # do not look in subfolders. config/agents/pstack.md maps its Cursor names.
  local pstack="$target_home/src/github.com/cursor/plugins/pstack/skills" name
  for dir in "$pstack"/*/; do
    [[ -f "${dir}SKILL.md" ]] || continue
    dir="${dir%/}"; name="${dir##*/}"
    printf '%s|.claude/skills/%s\n%s|.agents/skills/%s\n' "$dir" "$name" "$dir" "$name"
  done
}
# A link source is relative to this repo unless it is absolute.
link_source() { if [[ "$1" == /* ]]; then printf '%s' "$1"; else printf '%s' "$repo_root/$1"; fi; }
find_brew() {
  brew_bin="$(command -v brew || true)"
  if [[ -z "$brew_bin" ]]; then
    for candidate in /opt/homebrew/bin/brew /usr/local/bin/brew; do
      if [[ -x "$candidate" ]]; then brew_bin="$candidate"; break; fi
    done
  fi
  [[ -n "$brew_bin" ]]
}
normalize_target() {
  [[ -d "$target_home" ]] || { echo 'Target home must already exist.' >&2; exit 2; }
  target_home="$(cd "$target_home" && pwd -P)"
  [[ "$target_home" != / ]] || exit 2
}
check_parent() {
  local parent
  parent="$(dirname "$1")"
  while [[ "$parent" != "$target_home" && "$parent" != / ]]; do
    if [[ -L "$parent" || ( -e "$parent" && ! -d "$parent" ) ]]; then
      printf 'CONFLICT parent: %s\n' "$parent" >&2
      return 1
    fi
    parent="$(dirname "$parent")"
  done
}

# Updates the caller's status; strict also fails on unmanaged packages.
check_packages() {
  local file
  if find_brew; then
    file="$repo_root/Brewfile"
    if ! HOMEBREW_NO_AUTO_UPDATE=1 "$brew_bin" bundle check --no-upgrade --file="$file"; then
      echo 'Missing packages declared in Brewfile. Review and apply.'; status=1
    fi
    expected_brews="$(HOMEBREW_NO_AUTO_UPDATE=1 "$brew_bin" bundle list --brews --file="$file")" || exit 1
    expected_casks="$(HOMEBREW_NO_AUTO_UPDATE=1 "$brew_bin" bundle list --casks --file="$file")" || exit 1
    actual_brews="$(HOMEBREW_NO_AUTO_UPDATE=1 "$brew_bin" leaves)" || exit 1
    actual_casks="$(HOMEBREW_NO_AUTO_UPDATE=1 "$brew_bin" list --cask)" || exit 1
    extras="$(LC_ALL=C comm -23 <(printf '%s\n' "$actual_brews" | LC_ALL=C sort -u) <(printf '%s\n' "$expected_brews" | LC_ALL=C sort -u)
  LC_ALL=C comm -23 <(printf '%s\n' "$actual_casks" | LC_ALL=C sort -u) <(printf '%s\n' "$expected_casks" | LC_ALL=C sort -u))"
    if [[ -n "$extras" ]]; then
      printf 'UNMANAGED Homebrew leaves/casks (review only):\n%s\n' "$extras"
      if $strict; then status=1; fi
    fi
  else
    echo 'MISSING Homebrew'; status=1
  fi
}
