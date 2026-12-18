#!/usr/bin/env python3
"""Give Grok Build the shared rules in every repo.

Grok Build reads AGENTS.md / CLAUDE.md / .grok/rules/*.md from the repo upward and has
no global instructions file. This builds ~/.agent-instructions/GROK-RULES.md from the
shared AGENTS.md (principles, commit and push checks, git auth safety, rtk) and links
it into <repo>/.grok/rules/00-shared.md. .grok/ is ignored by the global gitignore.

  grok-rules.py sync [--root DIR] [--dry-run]
  grok-rules.py clean [--root DIR]
"""
import argparse
import os
import re
import sys
from pathlib import Path

HOME = Path.home()
SHARED = HOME / ".agent-instructions/AGENTS.md"
OUT = HOME / ".agent-instructions/GROK-RULES.md"
LINK_NAME = "00-shared.md"
SKIP = {"node_modules", ".venv", "venv", "vendor", "Library", ".Trash", ".cache", ".terraform", ".git"}


def section(text, start, stop_pattern):
    m = re.search(start, text, re.M)
    if not m:
        return ""
    rest = text[m.start():]
    end = re.search(stop_pattern, rest[len(m.group(0)):], re.M)
    return rest[: len(m.group(0)) + end.start()] if end else rest


def build():
    t = SHARED.read_text()
    parts = [
        "# Shared engineering rules (generated from ~/.agent-instructions/AGENTS.md)\n\n"
        "Grok Build has no named subagents or `eng-phase` skill here: do the work in this session, keep diffs small, "
        "and report what you ran and what you did not.\n",
        section(t, r"^## Engineering principles", r"^## "),
        section(t, r"^Before committing:", r"^## "),
        section(t, r"^## RTK CLI", r"^# "),
    ]
    OUT.write_text("\n".join(p.rstrip() + "\n" for p in parts if p))
    return OUT


def repos(root):
    for dirpath, dirnames, filenames in os.walk(root):
        depth = Path(dirpath).relative_to(root).parts
        if ".git" in dirnames:
            yield Path(dirpath)
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if d not in SKIP and not d.startswith(".")]
        if len(depth) > 8:
            dirnames[:] = []


def cmd_sync(args):
    out = build()
    root = Path(args.root).expanduser()
    linked = skipped = 0
    for repo in repos(root):
        link = repo / ".grok/rules" / LINK_NAME
        if link.exists() and not link.is_symlink():
            skipped += 1
            continue
        if link.is_symlink() and link.resolve() == out.resolve():
            continue
        linked += 1
        if not args.dry_run:
            link.parent.mkdir(parents=True, exist_ok=True)
            if link.is_symlink():
                link.unlink()
            link.symlink_to(out)
    print(f"{'would link' if args.dry_run else 'linked'} {linked} repos, skipped {skipped} with their own {LINK_NAME}; rules: {out}")
    return 0


def cmd_clean(args):
    n = 0
    for repo in repos(Path(args.root).expanduser()):
        link = repo / ".grok/rules" / LINK_NAME
        if link.is_symlink():
            link.unlink()
            n += 1
    print(f"removed {n} links")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sync", "clean"])
    ap.add_argument("--root", default=str(HOME / "Documents/workspaces"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    return {"sync": cmd_sync, "clean": cmd_clean}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
