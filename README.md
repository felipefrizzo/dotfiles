# Felipe Frizzo's dotfiles for OSx

This repository include all of my custom dotfiles.

This include the following step.

* install xcode-cli
* install homebrew
* install all applications from homebrew
* install atom plugins
* install external softwares
* run set OsX system defaults
* run set user defaults
* copy bash configurations to home user folder
* install latest updates from app store
* configure Dock with the applications
* link AI agent instructions (Claude Code / Codex / Copilot / OpenCode) to a single source
* install third-party agent skills
* install the caveman skill for every AI agent found on the machine
* install graphify (uv tool + skill)
* install ai-memory (Docker server, host CLI wrapper, Claude Code / Codex MCP + hooks)
* install the iTerm2 dynamic profile

## Installation

Sign in to the App Store first (the `mas` apps in the Brewfile need it). Then, in a terminal:

```shell
cd ~
mkdir dotfiles && cd dotfiles
curl -#L https://github.com/felipefrizzo/dotfiles/tarball/master | tar -xvz --strip-components 1
zsh setup.sh
```

`setup.sh` asks for your password once, then runs these steps in order. A failing step is recorded and the
script keeps going; the summary at the end lists what failed. It is safe to rerun.

1. Xcode command line tools, macOS updates, Rosetta
2. Homebrew and the Brewfile (formulae, casks, App Store apps, VS Code extensions)
3. macOS system and user defaults, bash symlink, fonts, Dock, oh-my-zsh
4. copy `home/` into `$HOME`, then the maintenance scripts and the ai-memory installer into `~/.local/share/dotfiles`
5. mise toolchains, then the AI setup: instruction links, third-party skills, named agents, caveman, graphify,
   rtk hooks for Cursor/OpenCode/Codex, skills check, Grok rules, ai-memory
6. iTerm2 profile, PowerLevel10k, then `scripts/ai-doctor.py`

When it finishes you can delete `~/dotfiles`. After that:

* Open a new terminal and run `python3 ~/.local/share/dotfiles/scripts/ai-doctor.py`. Every FAIL needs fixing; warnings are advice.
* Launch Docker Desktop once and accept its prompts, then `zsh ~/.local/share/dotfiles/install-ai-memory.sh` (ai-memory needs the engine).
* Log in to claude, codex, opencode, Cursor, Grok Build, `gh` and atuin.
* Codex: trust the new hooks in its TUI. OpenCode: restart it so the rtk and ai-memory plugins load.

Checks you can run any time (from `~/.local/share/dotfiles/scripts`): `ai-doctor.py` (everything), `skills-doctor.py [--fix]` (skills),
`grok-rules.py sync|clean` (shared rules for Grok Build; run `sync` again after your repos are downloaded).

## AI agent config (Claude Code / Codex / Copilot / OpenCode)

`setup.sh` tracks and restores:

* the hand-authored parts of `~/.claude/settings.json` and `~/.copilot/settings.json`
* a minimal `~/.codex/config.toml` fragment (`model`, `model_reasoning_effort`,
  `shell_environment_policy.inherit`) -- the rest of that file is written by the ChatGPT
  desktop app itself and regenerates from normal use, so it's intentionally not tracked
* `~/.agent-instructions/AGENTS.md` (tool-agnostic rules), symlinked into Codex's `AGENTS.md`,
  Copilot's `copilot-instructions.md`, `~/.claude/AGENTS.md`, and
  `~/.config/opencode/AGENTS.md` (OpenCode V2 reads that path only; not `CLAUDE.md`)
* `~/.agent-instructions/CLAUDE.md` (Claude-Code-specific model/subagent routing), symlinked
  into `~/.claude/CLAUDE.md`. It imports `@AGENTS.md`, which needs `~/.claude/AGENTS.md` to
  exist as a sibling file since `@file` import resolution isn't guaranteed to follow the
  symlink to its real path -- hence the separate `~/.claude/AGENTS.md` symlink above
* `~/.agent-instructions/RTK.md`, symlinked into Claude, Codex, and OpenCode `RTK.md` --
  edit once, every tool sees it; the hook that auto-rewrites shell commands through `rtk`
  is Claude-Code-only, other tools invoke `rtk` directly
* named Claude/Cursor agents in `home/.claude/agents/` (copied to `~/.cursor/agents/`;
  converted to Codex TOML in `~/.codex/agents/` and OpenCode markdown in
  `~/.config/opencode/agents/` by `setup.sh`, with `mode: subagent`)
* owned `eng-phase` skill in `home/.claude/skills/eng-phase/` (copied to `~/.agents/skills`,
  `~/.cursor/skills`, `~/.codex/skills`, `~/.config/opencode/skills`)
* Cursor always-on routing rule in `home/.cursor/rules/eng-routing.mdc`
* third-party agent skills, via `home/skills-manifest.txt` (one `npx skills add <source>` per
  line, regenerate from `~/.agents/.skill-lock.json`)
* the [caveman](https://github.com/JuliusBrussee/caveman) skill, via its own installer
* [graphify](https://pypi.org/project/graphifyy/), via `uv tool install graphifyy` then
  `graphify install --platform claude|codex` -- the package ships its own skill file and
  installs it itself, so it's intentionally not hand-copied into this repo (would drift from
  whatever `graphifyy` ships on the next version bump)

**Not tracked, ever:** API tokens/credentials of any kind. `GITHUB_TOKEN` and `JIRA_TOKEN` (used
by the `rtk` hook and Codex's shell environment policy) must be set up manually on each machine --
they are intentionally absent from every file this repo manages.

## ai-memory

`setup.sh` runs `install-ai-memory.sh` after Docker Desktop is on the Brewfile. That script:

* installs the official CLI wrapper to `~/.local/bin/ai-memory`
* downloads the native macOS binary into `~/.local/share/ai-memory` (hooks stay posix-native)
* starts `akitaonrails/ai-memory:latest` with `restart: unless-stopped`, loopback `127.0.0.1:49374`, data in `~/.local/share/ai-memory/data`
* runs `install-mcp` / `install-hooks` for Claude Code and Codex

Re-runs are idempotent and do not wipe the wiki. Optional LLM keys go in
`~/.local/share/ai-memory/.env` (never in this repo), then `ai-memory-restart`.

Shell helpers (after `source ~/.zprofile`): `ai-memory status`, `ai-memory-up`,
`ai-memory-down`, `ai-memory-logs`, `ai-memory-restart`. Launch agents as usual
(`claude`, `codex`); first Codex session must trust the new hooks in the TUI.
After a Codex session, run `ai-memory finalize-session`.

Set `AI_MEMORY_HOME` before setup if you want a different data root.
