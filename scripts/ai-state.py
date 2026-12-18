#!/usr/bin/env python3
"""Back up and restore Claude Code auto-memory (~/.claude/projects/*/memory)
and, with --wiki, the ai-memory wiki (markdown only; the sqlite db and models are rebuilt).

  ai-state.py list                         what would be kept / excluded / deduplicated
  ai-state.py backup [--dry-run] [--wiki]  copy kept notes (and the wiki) into the state dir
  ai-state.py restore [--force]            copy them back for this machine's $HOME
  ai-state.py fanout [--repos] [--force]   copy the live global notes into the org folders

The state dir defaults to ../dotfiles-confidential/home/ai-state (override with
AI_STATE_DIR). memory.exclude in that dir holds one pattern per line, matched
against the note name without .md; the last matching line wins and a leading
`!` re-includes. The line `@global-only` makes project notes excluded by default, so only
`!name` re-includes them. Notes that look like they hold a credential are never copied.

Global memory: the notes in the memory folder of ~/Documents/workspaces/go/src/github.com
are stored as @GLOBAL. On restore they are copied into that folder and fanned out into
every folder returned by fanout_targets() (existing notes are kept), because Claude Code only
loads the memory of the project it starts in. Targets: every host/org folder under
~/Documents/workspaces/go/src, the paths in fanout.txt (relative to that folder), every
restored project folder, and with --repos every git repo. A project note with the same name as a
global note is treated as a duplicate and not stored.
"""
import argparse
import fnmatch
import os
import re
import shutil
import sys
from pathlib import Path

HOME = Path.home()
HOME_KEY = "-" + str(HOME).strip("/").replace("/", "-")
GLOBAL_KEY = HOME_KEY + "-Documents-workspaces-go-src-github-com"
GLOBAL_STORED = "@GLOBAL"
PROJECTS = HOME / ".claude/projects"
REPO = Path(__file__).resolve().parent.parent
STATE = Path(os.environ.get("AI_STATE_DIR", REPO.parent / "dotfiles-confidential/home/ai-state"))
MEMORY = STATE / "memory"
EXCLUDE_FILE = STATE / "memory.exclude"
WIKI_SRC = Path(os.environ.get("AI_MEMORY_DATA_DIR", HOME / ".local/share/ai-memory/data")) / "wiki"
WIKI_STATE = STATE / "ai-memory-wiki"
SECRET = re.compile(
    r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|ATATT[A-Za-z0-9_\-]{20,}|AKIA[0-9A-Z]{16}"
    r"|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|sk-[A-Za-z0-9]{32,}"
)


def load_rules():
    if not EXCLUDE_FILE.exists():
        return []
    return [ln.strip() for ln in EXCLUDE_FILE.read_text().splitlines() if ln.strip() and not ln.strip().startswith("#")]


def excluded(name, rules, default=False):
    verdict = default
    for r in rules:
        if r == "@global-only":
            continue
        negate = r.startswith("!")
        if fnmatch.fnmatch(name, r[1:] if negate else r):
            verdict = not negate
    return verdict


def to_stored(key):
    if key == GLOBAL_KEY:
        return GLOBAL_STORED
    return "@HOME" + key[len(HOME_KEY):] if key.startswith(HOME_KEY) else key


def to_local(stored):
    if stored == GLOBAL_STORED:
        return GLOBAL_KEY
    return HOME_KEY + stored[len("@HOME"):] if stored.startswith("@HOME") else stored


def description(path):
    m = re.search(r"^description:\s*(.+)$", path.read_text(errors="ignore"), re.M)
    return m.group(1).strip().strip('"') if m else ""


def index_line(path):
    return f"- [{path.stem}]({path.name}) — {description(path)}"


def plan_backup(rules):
    notes = []
    for mem in sorted(PROJECTS.glob("*/memory")):
        for f in sorted(mem.glob("*.md")):
            if f.name != "MEMORY.md":
                notes.append((mem.parent.name, f))
    keep, drop, secret, dup = [], [], [], []
    for key, f in notes:
        if SECRET.search(f.read_text(errors="ignore")):
            secret.append((key, f))
        elif excluded(f.stem, rules, default=(key != GLOBAL_KEY and "@global-only" in rules)):
            drop.append((key, f))
    blocked = {id(f) for _, f in drop} | {id(f) for _, f in secret}
    global_stems = {f.stem for key, f in notes if key == GLOBAL_KEY and id(f) not in blocked}
    for key, f in notes:
        if id(f) in blocked:
            continue
        if key != GLOBAL_KEY and f.stem in global_stems:
            dup.append((key, f))
        else:
            keep.append((key, f))
    return keep, drop, secret, dup


SRC_ROOT = HOME / "Documents/workspaces/go/src"


def key_for(path):
    return re.sub(r"[^A-Za-z0-9-]", "-", str(path))


def fanout_targets(include_repos=False):
    keys = set()
    if SRC_ROOT.exists():
        for host in SRC_ROOT.iterdir():
            if host.is_dir() and not host.name.startswith("."):
                for org in host.iterdir():
                    if org.is_dir() and not org.name.startswith("."):
                        keys.add(key_for(org))
                        if include_repos:
                            keys.update(key_for(r) for r in org.iterdir() if (r / ".git").exists())
    extra = STATE / "fanout.txt"
    if extra.exists():
        for line in extra.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                keys.add(key_for(SRC_ROOT / line))
    keys.discard(GLOBAL_KEY)
    return sorted(keys)


def fan_out(global_files, keys, force):
    n = 0
    for key in keys:
        dst = PROJECTS / key / "memory"
        dst.mkdir(parents=True, exist_ok=True)
        index = dst / "MEMORY.md"
        text = index.read_text() if index.exists() else ""
        for f in global_files:
            if not (dst / f.name).exists() or force:
                shutil.copy2(f, dst / f.name)
                n += 1
            if f"({f.name})" not in text:
                text += ("" if not text or text.endswith("\n") else "\n") + index_line(f) + "\n"
        index.write_text(text)
    return n


def short(key):
    return key.replace(HOME_KEY + "-Documents-workspaces-go-src-github-com", "@gh")[:60]


def wiki_files():
    return sorted(WIKI_SRC.rglob("*.md")) if WIKI_SRC.exists() else []


def backup_wiki(dry_run):
    files = wiki_files()
    safe = [f for f in files if not SECRET.search(f.read_text(errors="ignore"))]
    print(f"ai-memory wiki: {len(safe)} of {len(files)} notes from {WIKI_SRC}")
    if dry_run or not files:
        return
    if WIKI_STATE.exists():
        shutil.rmtree(WIKI_STATE)
    for f in safe:
        dst = WIKI_STATE / f.relative_to(WIKI_SRC)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)


def restore_wiki(force):
    if not WIKI_STATE.exists():
        return
    n = 0
    for f in WIKI_STATE.rglob("*.md"):
        dst = WIKI_SRC / f.relative_to(WIKI_STATE)
        if dst.exists() and not force:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)
        n += 1
    print(f"ai-memory wiki: restored {n} notes into {WIKI_SRC}")


def summary(keep, drop, secret, dup):
    g = sum(1 for k, _ in keep if k == GLOBAL_KEY)
    return f"keep {len(keep)} ({g} global), exclude {len(drop)}, duplicate-of-global {len(dup)}, blocked-as-secret {len(secret)}"


def cmd_list(_):
    keep, drop, secret, dup = plan_backup(load_rules())
    print(f"state dir: {STATE}")
    print(summary(keep, drop, secret, dup))
    for label, items in (("EXCLUDE", drop), ("DUP", dup), ("SECRET", secret)):
        for key, f in items:
            print(f"  {label:8} {short(key)}/{f.stem}")
    return 0


def cmd_backup(args):
    keep, drop, secret, dup = plan_backup(load_rules())
    print(summary(keep, drop, secret, dup) + f" -> {MEMORY}")
    if args.wiki:
        backup_wiki(args.dry_run)
    if args.dry_run:
        return 0
    if MEMORY.exists():
        shutil.rmtree(MEMORY)
    gone = {f.stem for _, f in drop + secret + dup}
    for key, f in keep:
        dst = MEMORY / to_stored(key)
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst / f.name)
    for dst in MEMORY.iterdir():
        local = PROJECTS / to_local(dst.name) / "memory/MEMORY.md"
        if dst.name == GLOBAL_STORED:
            lines = [index_line(f) for f in sorted(dst.glob("*.md"))]
        elif local.exists():
            lines = [ln for ln in local.read_text().splitlines() if not any(f"({n}.md)" in ln for n in gone)]
        else:
            continue
        (dst / "MEMORY.md").write_text("\n".join(lines) + "\n")
    return 0


def PROJECTS_KEY(memory_dir):
    return memory_dir.parent.name


def cmd_fanout(args):
    live = PROJECTS / GLOBAL_KEY / "memory"
    files = [f for f in sorted(live.glob("*.md")) if f.name != "MEMORY.md"]
    keys = fanout_targets(args.repos)
    print(f"fanned out {fan_out(files, keys, args.force)} copies of {len(files)} global notes into {len(keys)} folders")
    return 0


def cmd_restore(args):
    if not MEMORY.exists():
        print(f"nothing to restore: {MEMORY} missing", file=sys.stderr)
        return 1
    restored = skipped = 0
    targets = []
    for stored in sorted(MEMORY.iterdir()):
        if not stored.is_dir():
            continue
        dst = PROJECTS / to_local(stored.name) / "memory"
        dst.mkdir(parents=True, exist_ok=True)
        if stored.name != GLOBAL_STORED:
            targets.append(dst)
        for f in stored.glob("*.md"):
            target = dst / f.name
            if target.exists() and not args.force:
                skipped += 1
                continue
            shutil.copy2(f, target)
            restored += 1
    global_dir = MEMORY / GLOBAL_STORED
    fanned = 0
    if global_dir.exists():
        files = [f for f in sorted(global_dir.glob("*.md")) if f.name != "MEMORY.md"]
        keys = sorted({PROJECTS_KEY(t) for t in targets} | set(fanout_targets(args.repos)))
        fanned = fan_out(files, keys, args.force)
    print(f"restored {restored}, skipped {skipped} existing, fanned out {fanned} global notes (use --force to overwrite)")
    restore_wiki(args.force)
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    b = sub.add_parser("backup")
    b.add_argument("--dry-run", action="store_true")
    b.add_argument("--wiki", action="store_true", help="also save the ai-memory wiki")
    b.set_defaults(fn=cmd_backup)
    r = sub.add_parser("restore")
    r.add_argument("--force", action="store_true")
    r.add_argument("--repos", action="store_true", help="also fan out into every git repo")
    r.set_defaults(fn=cmd_restore)
    f = sub.add_parser("fanout")
    f.add_argument("--force", action="store_true")
    f.add_argument("--repos", action="store_true")
    f.set_defaults(fn=cmd_fanout)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
