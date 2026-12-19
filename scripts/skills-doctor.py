#!/usr/bin/env python3
"""Check that every skill in skills-manifest.txt is installed and linked.

  skills-doctor.py            report only, exit 1 when something is wrong
  skills-doctor.py --fix      re-run `npx skills add` for broken manifest entries
  skills-doctor.py --tools claude,agents,codex,cursor,opencode
"""
import argparse
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
REPO = Path(__file__).resolve().parent.parent

TOOL_DIRS = {
    "agents": HOME / ".agents/skills",
    "claude": HOME / ".claude/skills",
    "codex": HOME / ".codex/skills",
    "cursor": HOME / ".cursor/skills",
    "opencode": HOME / ".config/opencode/skills",
}
OWNED = {"eng-phase": REPO / "home/.claude/skills/eng-phase"}
INSTALLER_OWNED = {
    "caveman": "caveman",
    "cavecrew": "caveman",
    "caveman-commit": "caveman",
    "caveman-compress": "caveman",
    "caveman-help": "caveman",
    "caveman-review": "caveman",
    "caveman-stats": "caveman",
    "graphify": "graphify",
}
INSTALLER_SOURCES: frozenset[str] = frozenset({"juliusbrussee/caveman", "graphify"})


def parse_manifest(path):
    entries = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tokens = shlex.split(line)
        source, skills, i = tokens[0], [], 1
        while i < len(tokens):
            if tokens[i] == "--skill" and i + 1 < len(tokens):
                skills.append(tokens[i + 1])
                i += 2
            else:
                i += 1
        entries.append({"line": line, "source": source, "skills": skills})
    return entries


def present(tool_dir, name):
    p = tool_dir / name
    return p.exists() and (p / "SKILL.md").exists()


def folder_hash(p):
    h = hashlib.sha256()
    for f in sorted(x for x in p.rglob("*") if x.is_file() and x.name != ".DS_Store"):
        h.update(str(f.relative_to(p)).encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def plugin_enabled(settings: dict, installer: str) -> bool:
    plugins = settings.get("enabledPlugins") or {}
    if not isinstance(plugins, dict):
        plugins = {}
    return bool(plugins.get(f"{installer}@{installer}", False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--tools", default="agents,claude")
    ap.add_argument("--fix", action="store_true")
    args = ap.parse_args()

    manifest = Path(args.manifest) if args.manifest else HOME / "skills-manifest.txt"
    if not manifest.exists():
        manifest = REPO / "home/skills-manifest.txt"
    tools = [t for t in args.tools.split(",") if t]
    lock_path = HOME / ".agents/.skill-lock.json"
    lock = json.loads(lock_path.read_text()).get("skills", {}) if lock_path.exists() else {}

    claude_settings_path = HOME / ".claude/settings.json"
    try:
        raw = json.loads(claude_settings_path.read_text()) if claude_settings_path.exists() else {}
        claude_settings = raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        claude_settings = {}

    problems, bad_entries = [], set()
    entries = parse_manifest(manifest)

    for e in entries:
        locked_from_source = [n for n, v in lock.items() if v.get("source", "").lower() == e["source"].lower()]
        if not locked_from_source:
            problems.append(f"{e['source']}: nothing installed from this source")
            bad_entries.add(e["line"])
            continue
        for name in e["skills"]:
            if name not in lock:
                problems.append(f"{e['source']}: {name} not installed (not in skill lock)")
                bad_entries.add(e["line"])
                continue
            for t in tools:
                if not present(TOOL_DIRS[t], name):
                    problems.append(f"{e['source']}: {name} missing in {t} ({TOOL_DIRS[t]})")
                    bad_entries.add(e["line"])
        if not e["skills"]:
            for name in locked_from_source:
                for t in tools:
                    if not present(TOOL_DIRS[t], name):
                        problems.append(f"{e['source']}: {name} missing in {t}")
                        bad_entries.add(e["line"])

    known_sources = {e["source"] for e in entries}
    for name, v in sorted(lock.items()):
        src = v.get("source", "").lower()
        if src not in {s.lower() for s in known_sources} and src not in INSTALLER_SOURCES:
            problems.append(f"drift: {name} installed from {v.get('source')} but not in the manifest")

    for name, installer in INSTALLER_OWNED.items():
        for t in [x for x in tools if x == "claude"]:
            if not plugin_enabled(claude_settings, installer) and not present(TOOL_DIRS[t], name):
                problems.append(f"{installer}: {name} missing in {t} (rerun the {installer} installer)")

    for name, src in OWNED.items():
        if not src.exists():
            continue
        want = folder_hash(src)
        for t in tools:
            p = TOOL_DIRS[t] / name
            if not p.exists():
                problems.append(f"owned: {name} missing in {t}")
            elif folder_hash(p) != want:
                problems.append(f"owned: {name} in {t} differs from the repo copy")

    skill_count = {t: sum(1 for p in TOOL_DIRS[t].glob("*/SKILL.md")) if TOOL_DIRS[t].exists() else 0 for t in tools}
    print(f"manifest: {manifest} ({len(entries)} entries), lock: {len(lock)} skills")
    print("installed skills per tool: " + ", ".join(f"{t}={n}" for t, n in skill_count.items()))

    if problems and args.fix:
        for line in sorted(bad_entries):
            print(f"fix: npx skills add -g -y {line}")
            subprocess.run(["npx", "--yes", "skills@latest", "add", "-g", "-y", *shlex.split(line)], stdin=subprocess.DEVNULL)
        print("rerun without --fix to verify")
        return 0

    if not problems:
        print("ok: all manifest skills installed and linked")
        return 0
    print(f"{len(problems)} problem(s):")
    for p in problems:
        print(f"  - {p}")
    print("run with --fix to reinstall broken manifest entries")
    return 1


if __name__ == "__main__":
    sys.exit(main())
