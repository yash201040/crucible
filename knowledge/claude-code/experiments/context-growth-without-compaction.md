---
type: "Experiment"
title: "Capping context earlier saves little; since 2.1.334 the host cuts sessions short near 367K by itself"
description: "In the first large run agents grew to 677K tokens and only 4% of all cache reads happened above 400K. Since release 2.1.334 agents are compacted near 367K tokens, so a part that needs more than that loses detail on the way."
tags: [context, compaction, cost]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - "autoCompactWindow"
  - "CLAUDE_CODE_AUTO_COMPACT_WINDOW"
  - "compact_boundary"
orchestration: "high"
status: "stable"
generated: { by: "claude-code/fable-5.2", at: "2026-11-20T00:00:00Z" }
verified:
  - { by: "process:crucible-probe", at: "2026-11-20T00:00:00Z" }
sources:
  - id: "probe"
    resource: "/experiments/"
    title: "Probe runs on Claude Code 2.1.325 and 2.1.329, 2026-11-19 and 2026-11-20"
stale_after: "2027-01-19T00:00:00Z"
---

# Question

When this was tested, models with a one-million-token window compacted at about 967K by default ([auto-compact window](/model-and-responses/model-config/set-auto-compact-window.md); that page describes 2.1.328). Every model call re-reads the context. Would capping an agent's context at 300K or 400K ([per subagent](/agents-and-parallel-work/sub-agents/subagent-auto-compaction.md)) save much?

# What the first large run shows

| Figure | Value |
| --- | --- |
| Largest context per agent | median 193K, 90th percentile 412K, maximum 677K |
| Agents over 300K | 67 of 302 |
| Agents that compacted | none |
| Share of all cache reads above a context of 200K / 300K / 400K | 24% / 10% / 4% |
| Model calls per agent | median 60, 90th percentile 122, maximum 393 |

# Result

A cap at 400K could save at most 4% of the reading, less what the compaction itself costs, and a compacted solver has lost detail it worked for. Not adopted.

# What changed on the host

Since release 2.1.334 the default is a window of 400K, and a session is compacted at about 367K, also in `claude -p` and for the agents of a workflow. Counted in the transcripts on one machine (all work, not only crucible's):

| Release | Agents of workflows | Compacted | Tokens before it |
| --- | --- | --- | --- |
| 2.1.325 to 2.1.330 | 2,650 | 0 | |
| 2.1.337 to 2.1.346 | 1,171 | 39 | 366K to 442K |
| 2.1.348 to 2.1.353 | 670 | 68 | 362K to 390K |
| 2.1.355 to 2.1.358 | 696 | 197 | 345K to 408K |

`CLAUDE_CODE_AUTO_COMPACT_WINDOW` sets another window. Crucible leaves the default: an agent is told at 120K, 220K, 300K and 340K tokens to bring its notes up to date, to open nothing new, and to hand in; the digest counts the agents that were compacted all the same.

# What it means for crucible

Context is kept small by how a plan sizes its parts, which is measured as the share of solvers over 300K. If that share stays high after the planning rule, the cap is the next thing to try, and this page says what it can and cannot save.

Where a result says "here", the probe ran as a workflow inside an app built on the Agent SDK; "terminal" means an interactive `claude` session in a terminal with Code Mode on. Each probe was a workflow script with one small agent per question, on Claude Code 2.1.325 or 2.1.329. A result holds for that release only: run the probe again after an update.
