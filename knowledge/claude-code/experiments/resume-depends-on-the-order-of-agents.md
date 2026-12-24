---
type: "Experiment"
title: "The host's replay of finished agents follows their order, so a script that starts agents by need keeps its own"
description: "Resumed with the same prompts in another order, a workflow ran the agents again from the first difference on. Crucible replays by label and prompt instead."
tags: [workflows, resume, replay]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - "resumeFromRunId"
  - "journal.jsonl"
orchestration: "high"
status: "stable"
generated: { by: "claude-code/opus-5.6", at: "2026-12-24T00:00:00Z" }
verified:
  - { by: "process:crucible-probe", at: "2026-12-24T00:00:00Z" }
sources:
  - id: "probe"
    resource: "/experiments/"
    title: "Probe runs on Claude Code 2.1.358, 2026-12-24"
stale_after: "2027-02-22T00:00:00Z"
---

# Question

A stopped workflow can be resumed and "completed agents return cached results" ([resume](/agents-and-parallel-work/workflows/resume-after-pause.md)). An organisation that starts each part when what it needs is ready does not start its agents in the same order twice. Does the replay survive that?

# What was tried

| Second run | Result |
| --- | --- |
| the same prompts in the same order | all from the cache |
| the same prompts, two of them the other way round | everything from the first difference on ran again |

# Result

The cache follows the position of an agent in the script's calls, not only its prompt. For a script whose order depends on how long agents take, a resume can redo most of the work.

# What it means for crucible

Since v6.0 the engine keeps its own replay: the results in the journals of earlier launches, found again by the agent's label and a hash of its prompt, model and effort. The order does not matter, another session can go on with a run, and a finished agent is never paid for twice. Every prompt must therefore be the same when it is built again: nothing in it may depend on the clock or on who finished first.

Each probe was a workflow script with a few small agents, on Claude Code 2.1.358 on 2026-12-24, in a headless session (`claude -p`) unless the table says otherwise. A result holds for that release only: run the probe again after an update.
