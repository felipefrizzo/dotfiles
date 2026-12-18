#!/usr/bin/env python3
"""One-shot health check of the AI tooling. Run after setup.sh and now and then.

  ai-doctor.py        print ok / warn / FAIL per check, exit 1 on any FAIL
"""
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home()
HERE = Path(__file__).resolve().parent
results = []


def report(level, msg):
    results.append(level)
    print(f"{level:4} {msg}")


def run(*cmd, timeout=20):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return {}


def check_rtk(settings):
    if not shutil.which("rtk"):
        return report("FAIL", "rtk not installed (brew install rtk)")
    hooks = settings.get("hooks", {}).get("PreToolUse", [])
    wired = any("rtk hook claude" in h.get("command", "") for e in hooks for h in e.get("hooks", []))
    report("ok" if wired else "FAIL", "rtk PreToolUse hook wired in ~/.claude/settings.json")
    out = run("rtk", "hook", "check", "rtk ls")
    quiet = out is not None and "No rewrite" in (out.stdout + out.stderr)
    report("ok" if quiet else "FAIL", "rtk-prefixed commands are not rewritten (auto mode safe)")
    rules = (HOME / ".agent-instructions/RTK.md").read_text() if (HOME / ".agent-instructions/RTK.md").exists() else ""
    report("ok" if "Write the rtk form yourself" in rules else "warn", "RTK.md tells agents to write the rtk form")


def check_secrets(settings):
    env = settings.get("env", {})
    bad = [k for k, v in env.items() if re.search(r"TOKEN|KEY|SECRET|PASSWORD", k, re.I) and v]
    report("FAIL" if bad else "ok", f"no credentials in settings.json env{(' (' + ', '.join(bad) + ')') if bad else ''}")


def check_hooks(settings):
    missing = []
    for entries in settings.get("hooks", {}).values():
        for e in entries:
            for h in e.get("hooks", []):
                cmd = h.get("command", "")
                first = re.match(r'\s*"?([^"\s]+)', cmd)
                if first:
                    exe = os.path.expandvars(first.group(1))
                    if exe.startswith("/") and not Path(exe).exists():
                        missing.append(exe)
                    elif not exe.startswith("/") and not shutil.which(exe):
                        missing.append(exe)
    report("FAIL" if missing else "ok", "hook executables exist" + (f": missing {sorted(set(missing))}" if missing else ""))


def check_mcp():
    servers = load(HOME / ".claude.json").get("mcpServers", {})
    for name, cfg in servers.items():
        if cfg.get("type") in ("http", "sse"):
            try:
                urllib.request.urlopen(urllib.request.Request(cfg["url"], method="GET"), timeout=4)
                report("ok", f"mcp {name} reachable")
            except urllib.error.HTTPError:
                report("ok", f"mcp {name} reachable")
            except (urllib.error.URLError, OSError):
                report("FAIL", f"mcp {name} unreachable at {cfg['url']}")
        else:
            cmd = cfg.get("command", "")
            ok = shutil.which(cmd) or Path(cmd).exists()
            report("ok" if ok else "FAIL", f"mcp {name} command {cmd or '?'} {'found' if ok else 'missing'}")
    if not servers:
        report("ok", "no user-level mcp servers")


def check_docker():
    up = run("docker", "info", timeout=10)
    report("ok" if up and up.returncode == 0 else "warn", "docker engine running (needed by ai-memory)")
    store = load(HOME / "Library/Group Containers/group.com.docker/settings-store.json")
    if store:
        report("ok" if store.get("AutoStart") else "warn", "Docker Desktop starts at login")


def check_skills_and_state():
    r = run(sys.executable, str(HERE / "skills-doctor.py"), timeout=60)
    report("ok" if r and r.returncode == 0 else "warn", "skills match skills-manifest.txt" + ("" if r and r.returncode == 0 else " (run scripts/skills-doctor.py)"))
    r = run(sys.executable, str(HERE / "ai-state.py"), "list", timeout=30)
    if r and r.returncode == 0:
        report("ok", "ai-state: " + r.stdout.splitlines()[1])
    else:
        report("warn", "ai-state backup not available (clone dotfiles-confidential next to this repo)")


def check_harnesses():
    shared = HOME / ".agent-instructions/AGENTS.md"
    for name, path in {
        "claude": HOME / ".claude/AGENTS.md",
        "codex": HOME / ".codex/AGENTS.md",
        "copilot": HOME / ".copilot/copilot-instructions.md",
        "opencode": HOME / ".config/opencode/AGENTS.md",
    }.items():
        ok = path.is_symlink() and path.resolve() == shared.resolve()
        report("ok" if ok else "FAIL", f"{name} reads the shared AGENTS.md")
    cursor_rule = HOME / ".cursor/rules/eng-routing.mdc"
    report("ok" if cursor_rule.exists() else "FAIL", "cursor has the eng-routing rule (Cursor ignores a global AGENTS.md)")
    report("warn", "grok build reads AGENTS.md/CLAUDE.md per repo only; no global instructions file exists")
    ref = HOME / ".agents/skills/eng-phase/references/implement-and-loops.md"
    report("ok" if ref.exists() else "FAIL", "eng-phase implement reference present in ~/.agents/skills (shared by codex, opencode, cursor, grok)")
    counts = {t: len(list((HOME / p).glob("*"))) for t, p in {
        "claude": ".claude/agents", "codex": ".codex/agents", "cursor": ".cursor/agents", "opencode": ".config/opencode/agents"}.items()}
    report("ok" if len(set(counts.values())) == 1 else "warn", f"named agents per harness {counts}")
    unwired = [t for t, p in {"codex": ".codex/hooks.json", "cursor": ".cursor/hooks.json"}.items()
               if not (HOME / p).exists() or "rtk" not in (HOME / p).read_text()]
    if not (HOME / ".config/opencode/plugins/rtk.ts").exists():
        unwired.append("opencode")
    report("FAIL" if unwired else "ok", f"rtk hook missing for {unwired} (setup.sh wires it)" if unwired else "rtk hook wired for codex, cursor and opencode")


def check_ai_memory_wiring():
    home = HOME
    spots = {
        "claude": (home / ".claude/settings.json", "ai-memory"),
        "codex": (home / ".codex/hooks.json", "ai-memory"),
        "cursor mcp": (home / ".cursor/mcp.json", "ai-memory"),
        "cursor hooks": (home / ".cursor/hooks.json", "ai-memory"),
        "opencode": (home / ".config/opencode/opencode.jsonc", "ai-memory"),
        "grok hooks": (home / ".grok/hooks/ai-memory.json", ""),
    }
    missing = []
    for name, (path, needle) in spots.items():
        ok = path.exists() and (not needle or needle in path.read_text(errors="ignore"))
        if not ok:
            missing.append(name)
    report("warn" if missing else "ok", f"ai-memory not wired for {missing} (run install-ai-memory.sh with Docker up)" if missing else "ai-memory wired for claude, codex, cursor, opencode and grok")


def check_context(settings):
    sizes = {n: len((HOME / ".agent-instructions" / n).read_text()) for n in ("AGENTS.md", "CLAUDE.md", "RTK.md") if (HOME / ".agent-instructions" / n).exists()}
    total = sum(sizes.values())
    report("ok" if total < 20000 else "warn", f"always-loaded instructions {total} chars (~{total // 4} tokens): {sizes}")
    plugins = [p for p, on in settings.get("enabledPlugins", {}).items() if on]
    report("ok" if len(plugins) <= 2 else "warn", f"{len(plugins)} globally enabled plugin(s): {plugins}")
    skills = len(list((HOME / ".claude/skills").glob("*/SKILL.md")))
    report("ok" if skills <= 60 else "warn", f"{skills} skills loaded into every Claude session")


def main():
    settings = load(HOME / ".claude/settings.json")
    check_rtk(settings)
    check_secrets(settings)
    check_hooks(settings)
    check_mcp()
    check_docker()
    check_skills_and_state()
    check_harnesses()
    check_ai_memory_wiring()
    check_context(settings)
    fails = results.count("FAIL")
    print(f"\n{results.count('ok')} ok, {results.count('warn')} warn, {fails} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
