---
type: "Experiment"
title: "Code Mode saved nothing on five small tasks and on one whole run"
description: "The same five tool-heavy tasks, all solved correctly both ways: 15 model calls and 322K tokens read without Code Mode, 17 and 301K with it. A run of eight agents drew the same share of a week with it and made nearly six times as many tool calls."
tags: [code-mode, cost, model-calls]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - "REPL"
  - "Bash"
orchestration: "high"
status: "stable"
generated: { by: "claude-code/fable-5.2", at: "2026-11-20T00:00:00Z" }
verified:
  - { by: "process:crucible-probe", at: "2026-12-25T00:00:00Z" }
sources:
  - id: "probe"
    resource: "/experiments/"
    title: "Probe runs on Claude Code 2.1.325 and 2.1.329, 2026-11-19 and 2026-11-20; a whole run on 2.1.358, 2026-12-25"
stale_after: "2027-02-23T00:00:00Z"
---

# Question

Does an agent that can write one script for many tool calls need fewer model calls than one that is told to work in few, large steps with the ordinary tools?

# What was tried

Sonnet 5.5 at medium effort, the same prompt both ways, including crucible's rule to work in few, large steps. Every answer was checked against a result computed by code, and the repairs by running the tests; all were right.

| Task | Without Code Mode (app): model calls, tokens read | With Code Mode (terminal): model calls, tokens read |
| --- | --- | --- |
| Count lines and functions in seven source files, name the three longest functions | 2, 29K | 2, 21K |
| Read frontmatter of 31 files and find the five most frequent names in 1,600 files | 4, 91K | 2, 21K |
| Write a module until 14 given tests pass | 3, 59K | 4, 69K |
| Find and fix 14 planted bugs in a four-module package (run 1) | 3, 62K | 5, 104K |
| The same (run 2) | 3, 81K | 4, 86K |
| Sum | 15, 322K | 17, 301K |

# Result

No measurable difference. Without Code Mode the agents already put many reads, edits and commands into one shell command or one short program, which is what the rule asks for. One run per cell, so single differences are noise.

# On a whole run

The same audit of a small training environment, planned at the same depth, with the same models and eight agents, once each way on 2.1.358 (2026-12-25). Both answers were right.

| Eight agents together | Without | With |
| --- | --- | --- |
| Model calls | 43 | 38 |
| Tool calls | 63 | 364 |
| Tokens read again from the cache | 2.08M | 1.64M |
| Tokens written to it | 0.55M | 0.57M |
| Output | 142K | 157K |
| Share of a week at the same price | 0.278% | 0.292% |
| Minutes of all agents | 22 | 33 |

The agents looked at nearly six times as many things, in somewhat fewer steps, for the same share of the week. They took longer. One run each way: a difference of a few percent is noise.

# What is not known

Whether it differs on agents that work for hours. The efficiency record of each run holds model calls per agent and says whether its agents ran scripts.

# What it means for crucible

It saves nothing that could be measured and costs nothing either. The owner wants it, so the launcher turns it on; nothing depends on it.

Where a result says "here", the probe ran as a workflow inside an app built on the Agent SDK; "terminal" means an interactive `claude` session in a terminal with Code Mode on. Each probe was a workflow script with one small agent per question, on Claude Code 2.1.325 or 2.1.329. A result holds for that release only: run the probe again after an update.
