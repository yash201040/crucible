---
type: "Experiment"
title: "A plugin's hooks module sees every agent of a workflow, and can refuse, add and measure"
description: "Hooks written as a module in a plugin fire for the agents a workflow script starts: at the start, at every tool call and at the end. They can refuse a call, add a line to a result a running agent then reads, and put a field into what the script gets back."
tags: [mods, workflows, hooks, isolation]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - "hooks/hooks.json"
  - "agent.spawn"
  - "tool.call"
  - "turn.complete"
  - "session.measure"
  - "$.session.usage"
  - "$.session.send"
  - "claude plugin validate"
  - "claude plugin test"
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

Since v5 crucible could only tell agents what is closed to them and look afterwards. Can a plugin's hooks module ([mods](/mods/plugins-mods-overview/index.md)) act on the agents of a run while they work?

# What was tried

| The module | What happened |
| --- | --- |
| listened to `agent.spawn` | it fired for every agent the script started, with its prompt, label, model and the workflow's run id; `next(e)` returned the agent's id |
| refused a start | the script's `agent()` threw "Workflow agent spawn denied by a plugin: …" |
| listened to `tool.call` | it says which agent calls; a refusal reaches that agent as the tool's answer |
| added a line to a tool's result | the running agent quoted it in its own answer |
| added a field to the input of `StructuredOutput` | the script found it in the object `agent()` returned |
| sent a message with `$.session.send` to a running agent | refused: it is "still running in a workflow and takes no messages" |
| rewrote a message before it was stored (`session.append`, `door: "prompt"`) | the agent read the new text: this is how the user's own message, which a terminal session [puts before every prompt](/experiments/a-typed-request-reaches-every-agent.md), can be kept from an agent |
| asked `$.agent.list()` | agents of a workflow are not in it; how large a session is has to be read from the end of its transcript |
| asked `$.session.usage()` after the first answer | the percent of the week that is used, and when it resets |
| broke a rule of the validator (an event method not spelled `$.noun.event(…)` at the call, `process`) | the whole module was not loaded, and nothing said so in the session; `claude plugin validate <folder>` names the line |

Tried in a headless session with `--plugin-dir`, in a session of the kind an app on the Agent SDK starts, and in an interactive terminal session with [Code Mode](/model-and-responses/code-mode/code-mode-overview.md) on. There an agent makes its calls from inside a script, and each of them passes the hooks one by one: five calls of one script were refused within 40 milliseconds, the script went on after each, a line of a closed file was left out of what `Grep` returned to it, and a note reached an agent that was working.

# Result

What was only a rule in a prompt can be a refusal: a closed file, a path another agent has registered, a message that is not allowed. And agents that run side by side can be told something, by adding it to the next result they read. Only the engine's own record at the end of a prompt says whose agent it is: the module must read it there and nowhere else, because prompts quote other prompts.

# What it means for crucible

`hooks/register.js` (v6.0) is such a module: it holds each agent to the paths and the closed folders of its seat, passes on notes between parts, tells an agent when its session gets long, and measures what the run draws of the week. It guards against mistakes, not against intent: a command can always be written so that it is not recognised. The engine runs without it, in Codex for example, and then the rules are only told and checked afterwards.

Each probe was a workflow script with a few small agents, on Claude Code 2.1.358 on 2026-12-24, in a headless session (`claude -p`) unless the table says otherwise. A result holds for that release only: run the probe again after an update.
