---
type: "Experiment"
title: "A workflow script can load a data file and wait without starting an agent"
description: "workflow({scriptPath}) runs a second script that only returns data, so a script can read large input without an agent and without passing it as arguments. A script file may hold 524,288 bytes. setTimeout works; the clock, randomness and the network do not."
tags: [workflows, data, limits]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - "workflow"
  - "scriptPath"
  - "setTimeout"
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

A script has no access to files. Must everything it needs go through the arguments of the `Workflow` call, where the front desk's model writes it out again?

# What was tried

| In the script | Result |
| --- | --- |
| `await workflow({ scriptPath: "<file>" })`, where the file is `export const meta = …` and a line `return { … }` | the object, with no agent started |
| the same with a file over 524,288 bytes | refused |
| `await new Promise(ok => setTimeout(ok, ms))` | it waits |
| `fetch`, `require`, `process`, `queueMicrotask`, `Date.now()`, `Math.random()` | not there, or they throw |

# Result

Code can write the input of a run to a file and hand the script one path: nothing is retyped by a model, which saves tokens and cannot lose a word.

# What it means for crucible

`crucible_run.py launch` writes such files (`<run>/.launches/`), split when they are large, and the front desk passes on two short values. The results of agents that finished earlier reach the engine the same way.

Each probe was a workflow script with a few small agents, on Claude Code 2.1.358 on 2026-12-24, in a headless session (`claude -p`) unless the table says otherwise. A result holds for that release only: run the probe again after an update.
