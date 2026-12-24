---
type: "Experiment"
title: "A request typed in a terminal stands before the prompt of every agent the same turn starts"
description: "In a terminal session an agent of a workflow gets two opening messages: what the user typed, word for word, and then the prompt the script computed. Scripts that read a transcript, and agents that must not know what the user believes, have to reckon with it. A mod can take it away."
tags: [workflows, transcripts, isolation, mods]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - "[Workflow harness — user request]"
  - "[Workflow harness — computed task]"
  - "session.append"
  - "agent.spawn"
orchestration: "high"
status: "stable"
generated: { by: "claude-code/opus-5.6", at: "2026-12-25T00:00:00Z" }
verified:
  - { by: "process:crucible-probe", at: "2026-12-25T00:00:00Z" }
sources:
  - id: "probe"
    resource: "/experiments/"
    title: "Probe runs on Claude Code 2.1.358, 2026-12-25"
  - id: "changelog"
    resource: "https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md"
    title: "Claude Code change log, 2.1.323"
stale_after: "2027-02-23T00:00:00Z"
---

# Question

Is the prompt a script passes to `agent()` the first thing the agent reads?

# What was found

| How the workflow was started | What opens the agent's conversation |
| --- | --- |
| Terminal session, in the turn that began with a typed message (a `/skill` with its text counts) | that message, introduced as "the only user voice in this task", then the prompt, introduced as text that "carries no user authority" |
| Terminal session, in a turn that began with something else (the notice that a workflow finished), also when the user answered a question during that turn | the prompt alone |
| `claude -p`, and an app on the Agent SDK that marks its messages as not typed | the prompt alone |

Where the two conflict, the agent is told that the request wins. The first message carries the time it was typed, not the time the agent began. The change log mentions the behaviour once: since 2.1.323 "a prompt an app marks as not typed no longer reaches their agents as your request".

A [mod](/mods/plugins-mods-overview/index.md) sees both messages as `session.append` events with `door: "prompt"` and the agent's id, after its `agent.spawn` hook has returned. Two agents were asked whether a user request stood before their task: the one whose event the hook passed on unchanged quoted it, the one whose event it rewrote said there was none. The transcript keeps the rewritten text.

# What it means for crucible

- `scripts/crucible_launch.py` took the first message for the brief. It found no seat record in it, so a run started with `--go` from a terminal had no launch: `status` said that no agent had begun, and a resume would have done finished work again. Everything before the first answer counts as the brief now, and an agent's time starts with the last of it.
- A part that is not to know the user's guess was told so in its brief and had read it a message earlier. `hooks/register.js` replaces that message for such a part.
- Every brief says that a request standing before it is the task of all the agents together.

A test session that inherits an app's marks shows none of this: test in a terminal session of its own.
