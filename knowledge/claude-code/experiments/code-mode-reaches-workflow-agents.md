---
type: "Experiment"
title: "Code Mode reaches the agents of a workflow wherever the session itself has it"
description: "In a session with Code Mode on, a workflow agent has only the script tool and the result tool directly. A terminal session takes it from the variable, a headless one only from --settings; a session that carries the name of an app Claude Code does not accept never has it, and neither has what is started from it."
tags: [code-mode, workflows, tools, headless]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - "REPL"
  - "StructuredOutput"
  - "CLAUDE_CODE_EXPERIMENTAL_CODE_MODE"
  - "CLAUDE_CODE_ENTRYPOINT"
  - "--settings"
orchestration: "high"
status: "stable"
generated: { by: "claude-code/opus-5.6", at: "2026-12-25T00:00:00Z" }
verified:
  - { by: "process:crucible-probe", at: "2026-12-25T00:00:00Z" }
sources:
  - id: "probe"
    resource: "/experiments/"
    title: "Probe runs on Claude Code 2.1.325 and 2.1.329, 2026-11-19 and 2026-11-20, and on 2.1.358, 2026-12-25"
stale_after: "2027-02-23T00:00:00Z"
---

# Question

The documentation (read on 2026-12-25) names one place for [Code Mode](/model-and-responses/code-mode/code-mode-overview.md): an interactive session in a terminal. It does not say whether the agents a workflow starts get it. The start message of 2.1.358 names more places.

# Result on 2.1.358

| Session | What turns Code Mode on | Tools a workflow agent can call directly |
| --- | --- | --- |
| Terminal | `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1` in the shell or in the `env` of the user's settings | `REPL`, `StructuredOutput`; 89 others from inside a script |
| Headless (`claude -p`) | only `--settings '{"env":{"CLAUDE_CODE_EXPERIMENTAL_CODE_MODE":"1"}}'`. With the variable in the shell or the user's settings it starts with the ordinary tools and gives the reason on stderr, and that only with plain text output | the same |
| App on the Agent SDK | the same `env` block in the SDK's `settings` option, says that message; not tried | |
| `CLAUDE_CODE_ENTRYPOINT` set to an app's own name (T3 Code 0.1.17 sets `t3-code`) | nothing: "for now it only works in the terminal, with claude -p, and in Agent SDK apps", also with `--settings` | the ordinary tools |

- A command run by such an app's session inherits that name, so a `claude` started from there has no Code Mode either, in a terminal or headless. Without the name in its environment it has.
- Headless with `--settings`: `--json-schema` still gives `structured_output`, and a tool named in `--disallowedTools` is missing inside scripts too. The same small task took 3 turns with Code Mode and 4 without, at the same cost.
- [A helper session](/experiments/helper-sessions-counted-and-closed.md) and the helper it started both had it.

On 2.1.325 and 2.1.329 a headless session never had it.

A custom agent type with a `tools` list gets the script tool only when `REPL` is in that list; without it the agent has the listed tools and no Code Mode.

A transcript of a Code Mode agent holds an entry for every tool call a script made, with `isVirtual: true` and `"model": "<synthetic>"` and no token usage. Those are tool calls, not model calls: counting assistant entries over-counts the model calls of such an agent several times.

# What it means for crucible

Whether a run's agents work in Code Mode is decided by the session that starts it. `bin/crucible-claude` turns it on in a terminal and with `-p`, and drops the marks of a session it was started from. Helpers and the agents of the standalone runner have it when the user has it on. In an app that Claude Code does not accept the agents of a run work with the ordinary tools, and nothing in crucible depends on more. The efficiency log counts only entries with a real model behind them.

Where a result says "here", the probe ran as a workflow inside an app built on the Agent SDK; "terminal" means an interactive `claude` session in a terminal with Code Mode on. Each probe was a workflow script with one small agent per question, or one headless call. A result holds for that release only: run the probe again after an update.
