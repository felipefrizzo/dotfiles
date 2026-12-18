# Implement contract and inner loop

Moved out of AGENTS.md to keep always-loaded context small. Read before `/implement` or any implementer spawn.

## `/implement` contract

Slash `/implement` after plan/spec/tickets. Main orchestrates. Implementers
do not git.

1. **One branch** from `master`/`main` for the whole ticket set. Reuse the
   branch if this work already has one. Do not open a branch per ticket.
2. **One ticket at a time.** Matching named implementer (one slice) → inner
   loop. Implementer may load `tdd` at the plan's seams. Verifier owns
   typecheck/tests. Companion per slice. Cap 3.
3. **Commit per ticket** on the cheap git tier, only after the test gate is green
   and companion has no red. Conventional commit. Do not commit a red
   slice. Do not squash tickets together. Do not commit the env file,
   secrets, or unrelated junk.
4. Next ticket on the same branch.
5. After the last ticket: `principal-reviewer` (skip on a
   1-line fix). Then `git push -u` and `gh pr create` (or `glab` / `gl` `mr create`) on that same cheap tier.
6. **GitHub token:** `set -a; . <env-file the user named>; set +a`. Prefer
   `GH_TOKEN`, else `GITHUB_TOKEN`. Never print, echo, or log the file.
   Never commit it. Never copy it into the repo. If the path was not given
   this session, stop and ask. On `gh` auth failure: stop; do not change
   git remotes.

`/code-review` after `/implement` → `principal-reviewer`, not the mattpocock
review skill on main.

## Implement inner loop

Maker and checker are different agents. Implementer does not review itself.
Companion does not edit. Verifier does not design. Verifier owns lint/tests;
implementer does not re-run the suite.

After every implementer spawn:

1. Spawn `verifier` on the cheapest model. Fail → same implementer with the verifier output.
   Do not review red tests.
2. Pass → spawn `companion-reviewer` (cheapest model if diff under ~200 lines,
   else the default coding model). Red or slice-creep → implementer again. Yellow: fix if cheap,
   else record and continue.
3. Repeat until companion has no red and verifier passes, or **cap 3** on
   the same slice.
4. Cap hit → stop. Report last fail. No fourth attempt.
5. All slices green → spawn `principal-reviewer` once (Standards + Spec vs
   the assertive plan; `security-audit` if auth/input/secrets/cloud IAM).
6. Principal red → one more inner-loop pass, then principal again. Second
   principal red → escalate to the user.

Spawn payload: slice text + `git diff -- <paths>`. No file dumps. No
implementer narrative to companion.

Main reports: slice name, iteration count, verifier pass/fail, companion
totals, principal summary. Path +N/-N only. No diffs, no test logs.
Claude Code: `/ide` for hunks.
