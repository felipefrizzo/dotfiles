#!/bin/zsh
# Bootstrap a brand new Mac:  zsh setup.sh   (run from anywhere; see README "New computer" for the manual steps).
# Safe to rerun. A failing step is recorded and the script carries on; the summary at the end lists them.

cd "${0:A:h}" || exit 1
ROOT="$PWD"
TOOLS="$HOME/.local/share/dotfiles"
typeset -a FAILED

step() {
  local label="$1"
  shift
  printf "\n==> %s\n" "$label"
  if ! "$@"; then
    FAILED+=("$label")
    printf "!! failed: %s\n" "$label" >&2
  fi
}

refresh_path() {
  [ -x /opt/homebrew/bin/brew ] && eval "$(/opt/homebrew/bin/brew shellenv)"
  export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:$PATH"
}

preflight() {
  [ "$(uname -s)" = Darwin ] || { echo "macOS only" >&2; return 1; }
  [ "$(id -u)" -ne 0 ] || { echo "do not run as root" >&2; return 1; }
  curl -fsI https://github.com >/dev/null || { echo "no network" >&2; return 1; }
}

link_agent_files() {
  mkdir -p ~/.config/opencode ~/.claude ~/.codex ~/.copilot
  ln -sf ~/.agent-instructions/CLAUDE.md ~/.claude/CLAUDE.md
  ln -sf ~/.agent-instructions/AGENTS.md ~/.claude/AGENTS.md
  ln -sf ~/.agent-instructions/AGENTS.md ~/.codex/AGENTS.md
  ln -sf ~/.agent-instructions/AGENTS.md ~/.copilot/copilot-instructions.md
  ln -sf ~/.agent-instructions/AGENTS.md ~/.config/opencode/AGENTS.md
  ln -sf ~/.agent-instructions/RTK.md ~/.claude/RTK.md
  ln -sf ~/.agent-instructions/RTK.md ~/.codex/RTK.md
  ln -sf ~/.agent-instructions/RTK.md ~/.config/opencode/RTK.md
}

install_skills() {
  local source rc=0
  while IFS= read -r source; do
    case "$source" in
      ''|'#'*) continue ;;
    esac
    npx --yes skills@latest add -g -y ${=source} </dev/null || rc=1
  done < ~/skills-manifest.txt
  return $rc
}

install_agents_and_eng_phase() {
  local skills_dir
  mkdir -p ~/.cursor/agents ~/.cursor/skills ~/.agents/skills ~/.codex/agents ~/.codex/skills ~/.config/opencode/agents ~/.config/opencode/skills
  if [ -d ~/.claude/agents ]; then
    cp -a ~/.claude/agents/. ~/.cursor/agents/
    python3 "$ROOT/scripts/md-agents-to-codex-toml.py" ~/.claude/agents ~/.codex/agents || return 1
    python3 "$ROOT/scripts/md-agents-to-opencode.py" ~/.claude/agents ~/.config/opencode/agents || return 1
  fi
  if [ -d ~/.claude/skills/eng-phase ]; then
    for skills_dir in ~/.agents/skills ~/.cursor/skills ~/.codex/skills ~/.config/opencode/skills; do
      rsync -a --delete ~/.claude/skills/eng-phase/ "$skills_dir/eng-phase/" || return 1
    done
  fi
}

install_caveman() {
  curl -fsSL https://raw.githubusercontent.com/JuliusBrussee/caveman/main/install.sh | bash
}

install_graphify() {
  uv tool install graphifyy && graphify install --platform claude && graphify install --platform codex
}

wire_rtk_hooks() {
  rtk init -g --agent cursor --hook-only --auto-patch &&
    rtk init -g --opencode --hook-only --auto-patch &&
    python3 "$ROOT/scripts/rtk-codex-hook.py"
}

check_skills() {
  python3 "$ROOT/scripts/skills-doctor.py" || { python3 "$ROOT/scripts/skills-doctor.py" --fix && python3 "$ROOT/scripts/skills-doctor.py"; }
}

install_tools() {
  mkdir -p "$TOOLS"
  rsync -a --delete "$ROOT/scripts/" "$TOOLS/scripts/" &&
    rsync -a --delete "$ROOT/ai-memory/" "$TOOLS/ai-memory/" &&
    cp -f "$ROOT/install-ai-memory.sh" "$TOOLS/"
}

install_iterm_profile() {
  mkdir -p ~/Library/Application\ Support/iTerm2/DynamicProfiles
  cp iterm/dynamic-profile.json ~/Library/Application\ Support/iTerm2/DynamicProfiles/felipefrizzo.json
}

fix_compinit_permissions() {
  autoload -Uz compaudit
  compaudit 2>/dev/null | xargs chmod g-w,o-w
  return 0
}

preflight || exit 1
printf "\nSetup macOS...\n"
sudo -v || exit 1
( while true; do sudo -n true; sleep 50; kill -0 "$$" 2>/dev/null || exit; done ) 2>/dev/null &
KEEPALIVE=$!
trap 'kill "$KEEPALIVE" 2>/dev/null' EXIT

step "Xcode command line tools, updates, Rosetta" sh install-cli-tools.sh
step "Homebrew and Brewfile" zsh install-homebrew.sh
refresh_path
command -v brew >/dev/null || { echo "Homebrew is missing, cannot continue" >&2; exit 1; }

step "macOS system defaults (sudo)" sudo sh osx-system-defaults.sh
step "macOS user defaults" sh osx-user-defaults.sh
step "bash symlink" zsh setup-bash.sh
step "Fonts (confirm in Font Book)" open -a "Font Book" ./fonts/*.ttf
step "Dock" zsh setup-dock.sh
step "oh-my-zsh" zsh install-zsh.sh
step "Copy dotfiles into HOME" command cp -a ./home/. ~/
refresh_path
step "Install maintenance scripts to ~/.local/share/dotfiles" install_tools
step "mise toolchains (node, python, go, java)" mise install
refresh_path
step "Link AI agent instructions" link_agent_files
step "Third-party agent skills" install_skills
step "Named agents and eng-phase skill" install_agents_and_eng_phase
step "caveman skill" install_caveman
step "graphify" install_graphify
step "rtk hooks (Cursor, OpenCode, Codex)" wire_rtk_hooks
step "Skills match skills-manifest.txt" check_skills
step "Link shared rules into repos for Grok" python3 "$ROOT/scripts/grok-rules.py" sync
step "ai-memory (needs Docker Desktop)" zsh install-ai-memory.sh
step "iTerm2 dynamic profile" install_iterm_profile
step "PowerLevel10k" zsh setup-powerlevel10k.sh
step "zsh completion permissions" fix_compinit_permissions
step "AI setup health check" python3 "$ROOT/scripts/ai-doctor.py"

printf "\n================ setup finished ================\n"
if (( ${#FAILED} )); then
  printf "Steps that failed (fix the cause, then rerun zsh setup.sh):\n"
  printf "  - %s\n" "${FAILED[@]}"
else
  printf "All steps succeeded.\n"
fi
cat <<'MANUAL'

Still manual (see README):
  1. Docker Desktop: launch it once, accept the prompts, then run: zsh ~/.local/share/dotfiles/install-ai-memory.sh
  2. Log in: claude, codex, opencode, Cursor, Grok Build, gh, atuin.
  3. Codex: trust the new hooks in its TUI. OpenCode: restart it so the rtk and ai-memory plugins load.
  4. Open a new terminal, then run: python3 ~/.local/share/dotfiles/scripts/ai-doctor.py
  5. ~/dotfiles (the download folder) can be deleted now.
MANUAL
