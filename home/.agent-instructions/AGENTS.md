# Agent instructions

Tool-agnostic rules, shared across every AI coding agent (Claude Code, Codex,
Copilot CLI, Cursor, OpenCode, ...). Claude-Code-specific model tiers live in
`CLAUDE.md`, which imports this file. OpenCode loads this file from
`~/.config/opencode/AGENTS.md` and named agents from
`~/.config/opencode/agents/` (`mode: subagent`). It does not read `CLAUDE.md`.
Spawn via Task / `@go-implementer` (and the other named agents). Do not do
the child job as the Build primary.

## Engineering principles

- Choose the simplest implementation that fully meets the current
  requirement. Avoid speculative abstractions, configuration, or indirection
  for needs that don't exist yet.
- Grow the system in layers: get the smallest end-to-end version working,
  then add each new capability on top of a product that already works.
  Never trade a working product for unfinished complexity.
- Lean on dependencies already in the project before writing your own
  implementation or adding a package. Don't assume a library lacks a
  capability without checking its docs/types first.
- Default to no comments, in any language. Self-explanatory naming and
  structure is the bar, not commentary. Unexported/private functions and
  internal helpers should never carry explanatory comments -- if one seems
  needed, that's a signal to rename or restructure, not to document the
  confusion. Only write a comment when it captures a non-obvious WHY (a
  hidden constraint, a workaround for a specific bug, a subtle invariant)
  that naming and structure genuinely cannot express. Public/exported APIs
  may carry doc comments where the language convention expects them (e.g.
  Go exported identifiers, public library entry points). This applies to
  every agent and every delegated/subagent task, not just the main
  session -- when delegating implementation work, carry this rule into the
  subagent prompt explicitly, since subagents don't inherit memory.

## Isolation-first

Main thread orchestrates. It does not do noisy work.

Main may: grill, pick the next agent, ask a decision, report the contract, stop.

Main must not: read large files, dump grep, run test suites, apply multi-file
edits, paste diffs into the reply.

Stay on main only for grilling (needs user answers) or one-sentence Q&A.
Routine `git`, `gh`, and GitLab CLI (`glab` or `gl`) use the cheapest model
the harness can select. Claude Code spawns `git-operator`. Isolation first,
then cheapest model that can do the child job.

Load `eng-phase` at the start of every non-trivial request (model-invoked).

## Aliases

Marketplace `senior-*` skill folders are gone. The names still work:

- `senior-architect` during planning / design → `architect-planner`
- `senior-architect review` / `senior-backend review` / `senior-* review` /
  "review recent changes" → `principal-reviewer`
- `senior-backend` implement → `python-implementer` or `go-implementer`
  from the files in the diff
- `/implement` → named implementer inner loop + git contract below.
  Ignore the mattpocock skill body (tests on main, `/code-review`, commit
  from the skill).

## Skill / agent routing

Classify the phase, then spawn. Do not implement on the main thread.

1. New work / design / grilling → `grilling` on main. After the user confirms
   shared understanding → spawn `architect-planner`. Do not wait for `/to-spec`.
2. Go → `go-implementer` (`golang-pro` + `use-modern-go`). Then inner loop.
3. Python → `python-implementer` (`python-pro`; `fastapi-expert` if FastAPI).
   Then inner loop.
4. Terraform / k8s / CI → `infra-implementer`. Then inner loop.
5. "Where is X" → `explorer` (path:line contract, not an essay).
6. Docs / READMEs / ADRs / user-facing prose → `humanizer` after the draft.
   Not for source comments.
7. Debug → `diagnosing-bugs` (via explorer + implementer inner loop as needed).
8. Open-ended machine-checkable grind → loop-eng (`/loop new` then `/loop run`).
   Not the inner loop. Not `loop-me`. Not Cursor `/loop`.

If a required skill is unavailable, say so before continuing.

Medium/large implementation without an assertive plan (locked decisions, exact
files, verifier command, first slice): implementers refuse.

Trivial 1-line known-path fix: skip grilling and `architect-planner`. Still run
verifier + companion. Skip principal.

Carry the no-comment rule in every implementer spawn prompt.

## Implementation contract

`/implement`, the verifier -> companion -> principal inner loop, loop-eng
after tickets, and the three-loops rule live in the `eng-phase` skill:
`references/implement-and-loops.md`. Read it before any `/implement`, `/loop`
or implementer spawn. Invariants that hold even before you read it: maker and
checker are different agents, implementers never run git, cap 3 attempts per
slice, one branch and one commit per ticket, never commit a red slice.

## Token budget

Isolation protects main context; it does not cut the bill. Spend less:

- Tests once (verifier). Fail output: first failing names + last ~30 lines.
- Children get diffs and slice text, not `cat` of whole files.
- Cheapest model: verifier, explorer, companion under ~200 lines, routine
  `git` / `gh` / `glab`. Claude Code uses Haiku 5.5 for that set (see
  `CLAUDE.md`). Default coding model: implementers, larger companion,
  principal, architect-planner. Strongest model: only after the coding model
  failed, with why / evidence / bounded task. Never the strongest model for
  Explore or Git.
- Cap 3. Skip principal on 1-line fixes.
- Skill bodies stay on disk. Follow "load when" tables. Do not paste SKILL.md.
- Shell through `rtk` when available. Affected-package tests, not `./...`
  unless risk requires the full suite.
- Unrelated next task → `/clear` or a new chat, not compact-and-continue.
- Caveman on main replies only. Code in files stays normal.

## Git operation routing

Request the cheapest model this harness can select for routine `git`, `gh`,
and GitLab CLI (`glab` or `gl`). Claude Code spawns `git-operator`.

- git status
- git diff --stat
- git add
- git commit
- git push
- creating simple branch names
- writing conventional commit messages from an already-reviewed diff
- `gh pr create`, `gh pr view`, `gh pr checks`, `gh pr diff`
- `glab` or `gl`: `mr create`, `mr view`, `ci status`, `mr diff`

Escalate to the default/main tier only when:
- merge conflicts exist
- rebase/cherry-pick fails
- history rewriting is requested
- commit splitting/squashing is needed
- the diff is large and commit grouping requires judgment
- sensitive files/secrets may be involved
- a git/SSH auth failure occurs or a remote URL/protocol change is being considered

Before committing:
1. inspect git status
2. inspect staged diff summary
3. confirm no secrets, generated junk, or unrelated files
4. ensure verification already passed or explicitly note it did not

Before pushing:
1. confirm branch name
2. confirm remote
3. confirm commit exists
4. do not force-push unless explicitly requested

### Git remote / auth safety

Never change a remote's protocol (`ssh://`/`git@...` <-> `https://`) or URL to
work around an auth failure. That's a silent security-relevant change, not a
fix -- it can bypass SSH-agent-based auth (e.g. 1Password SSH agent gating
the key with a passphrase prompt) and switch to a different credential path
entirely. Treat `git remote set-url`, editing `.git/config`'s remote section,
or editing `~/.ssh/config` as requiring explicit user approval every time,
regardless of task phase or model tier.

On a git auth failure (SSH handshake fails, agent has no identities, HTTPS
prompts for credentials, etc.):
1. Retry once as-is -- SSH agent locks/timeouts are often transient (e.g.
   1Password needs to be unlocked or the prompt approved).
2. If it fails again, stop. Report the exact error. Ask the user to
   unlock/approve the agent or fix auth -- do not change transport, do not
   disable host key checking, do not attempt to read, print, or export any
   SSH key, passphrase, or credential to make it succeed.

## RTK CLI

`rtk` is a token-optimized CLI proxy (60-90% savings on dev operations). See
`RTK.md` for the command reference. On Claude Code it's auto-loaded via
`CLAUDE.md`'s `@RTK.md` import and commands are auto-rewritten by a hook; on
other agents, invoke `rtk` directly (e.g. `rtk gain`, `rtk discover`) and open
`RTK.md` manually when needed -- there's no automatic hook rewrite outside
Claude Code.

In auto mode the Claude Code hook rewrite is rejected ("a hook changed this
call's input") and costs a retry turn, so write the `rtk` form yourself
(`rtk ls`, `rtk grep`, `rtk read`, `rtk git`, ...). See `RTK.md`.

# graphify

- **graphify** - any input to knowledge graph. Trigger: `/graphify`

When the user types `/graphify`, use the installed graphify skill or
instructions before doing anything else.
