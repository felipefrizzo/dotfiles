#!/usr/bin/env python3
"""Add the rtk PreToolUse hook to ~/.codex/hooks.json (idempotent).

`rtk init --codex` is not used: it rewrites ~/.codex/RTK.md and ~/.codex/AGENTS.md,
which are symlinks to the shared files in ~/.agent-instructions.
"""
import json
from pathlib import Path

path = Path.home() / ".codex/hooks.json"
data = json.loads(path.read_text()) if path.exists() else {"hooks": {}}
pre = data.setdefault("hooks", {}).setdefault("PreToolUse", [])
if any(h.get("command") == "rtk hook codex" for e in pre for h in e.get("hooks", [])):
    print("codex rtk hook already present")
else:
    pre.append({"matcher": "Bash", "hooks": [{"type": "command", "command": "rtk hook codex"}]})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))
    print("codex rtk hook added; trust it in the Codex TUI on the next start")
