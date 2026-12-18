# RTK - Rust Token Killer

**Usage**: Token-optimized CLI proxy (60-90% savings on dev operations)

## Meta Commands (always use rtk directly)

```bash
rtk gain              # Show token savings analytics
rtk gain --history    # Show command usage history with savings
rtk discover          # Analyze Claude Code history for missed opportunities
rtk proxy <cmd>       # Execute raw command without filtering (for debugging)
```

## Installation Verification

```bash
rtk --version         # Should show: rtk X.Y.Z
rtk gain              # Should work (not "command not found")
which rtk             # Verify correct binary
```

⚠️ **Name collision**: If `rtk gain` fails, you may have reachingforthejack/rtk (Rust Type Kit) installed instead.

## Write the rtk form yourself

The Claude Code hook rewrites a plain command into its rtk form after the
permission check. Auto mode rejects any call the hook changed ("a hook changed
this call's input"), and the retry costs a turn. Commands that already start
with `rtk` are never rewritten, so type them that way:

| Instead of                    | Write                              |
| ----------------------------- | ---------------------------------- |
| `ls`, `tree`                  | `rtk ls`, `rtk tree`               |
| `cat FILE`                    | `rtk read FILE`                    |
| `find`                        | `rtk find`                         |
| `grep`, `rg`                  | `rtk grep`, `rtk rg`               |
| `diff`                        | `rtk diff`                         |
| `git`, `gh`, `glab`           | `rtk git`, `rtk gh`, `rtk glab`    |
| `curl`, `wget`, `wc`          | `rtk curl`, `rtk wget`, `rtk wc`   |
| `docker`, `kubectl`, `aws`    | `rtk docker`, `rtk kubectl`, `rtk aws` |
| `tsc`, `jest`, `vitest`, `cargo`, `npm run` | `rtk <same>`         |

Prefix every segment of a compound command: `rtk ls a; rtk grep x b`.
`rtk hook check "<cmd>"` prints how the hook would rewrite a command.
In a worktree-isolated session the harness refuses `rtk git ...` ("runs rtk with a git command among its operands"); use `/usr/bin/git <cmd>` there, subagents included.
If a call is rejected for a hook rewrite anyway, reissue exactly the rewritten
input once and put nothing else in that response.

Refer to AGENTS.md for full command reference.
