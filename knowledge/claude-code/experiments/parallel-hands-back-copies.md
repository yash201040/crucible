---
type: "Experiment"
title: "parallel() and pipeline() hand a script copies of what its steps returned"
description: "What comes back from parallel(), and from the last stage of pipeline(), is a plain copy: a Map, a Set or a Date is an empty object, functions are gone and nothing is identical to what was put in. Promise.all hands back the values themselves."
tags: [workflows, data, testing]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - "parallel"
  - "pipeline"
  - "Promise.all"
orchestration: "high"
status: "stable"
generated: { by: "claude-code/opus-5.6", at: "2026-12-24T00:00:00Z" }
verified:
  - { by: "process:crucible-probe", at: "2026-12-24T00:00:00Z" }
sources:
  - id: "probe"
    resource: "/experiments/"
    title: "Probe scripts on Claude Code 2.1.358, 2026-12-24"
stale_after: "2027-02-22T00:00:00Z"
---

# Question

In the first live run of crucible 6.0 every part that searches failed a few milliseconds after its last checker had answered, while the same answers went through the test harness without a fault. What does the host do to a value on its way through `parallel()`?

# What was tried

| In the script | What came back |
| --- | --- |
| `parallel([async () => new Map([["k", 1]])])` | `{}`: `.get` is not a function |
| the same with a `Set`, a `Date`, an instance of a class | a plain object with the fields that can be listed; for a `Set` and a `Date` none |
| an object that holds a function and a field set to `undefined` | the function is gone, the field is there |
| `NaN`, `Infinity`, a getter, the same object twice, a circle | kept (the getter as its value; twice the same object stays one object inside the copy) |
| `result === what the step returned` | false, also for plain objects |
| a step that throws | `null` in its place, the others stay |
| a `Map` from one stage of `pipeline()` to the next | the `Map` itself |
| the final result of `pipeline()` | a copy, as from `parallel()` |
| `Promise.all([...])` | the values themselves |

# Result

`parallel()` and `pipeline()` are safe for plain data only. A script that keeps its own objects or a `Map` in a step's result needs `Promise.all`.

# What it means for crucible

The engine runs its steps through a small function of its own over `Promise.all`, in which a step that throws counts as nothing. The harness of the tests copies as the host does, and `tests/host-probe.js` states the 15 facts about the host that engine and harness rest on. It runs on both: on the stand-in with every test run, on the real host by hand after an update. It starts no agent.
