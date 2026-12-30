---
type: "Playbook"
title: "What crucible uses of the host, what it leaves, and why"
description: "The decision for each host feature that could matter to crucible, with the evidence behind it. Read this before proposing to use or drop one."
tags: [crucible, decisions, feature-map]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - "crucible-claude"
  - "crucible_run.py host"
orchestration: "high"
status: "stable"
generated: { by: "claude-code/opus-5.6", at: "2026-12-24T00:00:00Z" }
sources:
  - id: "probe"
    resource: "/experiments/"
    title: "Probe runs on Claude Code 2.1.325 to 2.1.358, 2026-11-19 to 2026-12-24"
stale_after: "2027-02-22T00:00:00Z"
---

# How to read this

One row per host feature that bears on running many agents. "Evidence" links to a test or names the run that showed it. A row is a decision made on 2026-11-20 for Claude Code 2.1.328 or, where it names v6.0, on 2026-12-24 for 2.1.358; it stands until evidence changes, and the last column says what would change it.

# Used

| Feature | How crucible uses it | Evidence |
| --- | --- | --- |
| [Dynamic workflows](/agents-and-parallel-work/workflows/dynamic-workflows-overview.md) | The engine is one workflow script: code starts every agent and decides when a part is settled. | two large runs |
| [Structured output per agent](/agents-and-parallel-work/workflows/workflow-script-format.md) | Every role returns a checked object. | suite |
| [Model and effort per agent](/agents-and-parallel-work/sub-agents/choose-subagent-model.md) | The routing table gives each role a model by the difficulty of its part. | calibration |
| [Mods](/mods/plugins-mods-overview/index.md): hooks written as a module | v6.0: `hooks/register.js`, "the office". It refuses a file that is closed to an agent or registered by another, keeps the user's message from a part that is not to know it, passes on notes between parts, says when a session gets long, and measures the week. The engine runs without it. | [test](/experiments/mods-see-every-agent-of-a-run.md), `claude plugin test` |
| [Plugin packaging](/plugins/plugins-overview/index.md), as a skill folder with a manifest | v6.0: it carries the module. Installing stays one clone; no marketplace. | [test](/experiments/a-skill-folder-is-a-plugin.md) |
| Data files loaded by the script | v6.0: `launch` writes the input of a run to files, and the front desk passes on a path instead of retyping it. | [test](/experiments/workflow-scripts-load-data-and-wait.md) |
| Records of finished agents (`journal.jsonl`) | Continue never redoes finished work. Since v6.0 the engine looks a finished agent up by its label and prompt, because [the host's own replay](/agents-and-parallel-work/workflows/resume-after-pause.md) follows the order of the calls. | [test](/experiments/resume-depends-on-the-order-of-agents.md), suite |
| [One-time scheduled prompts](/automation/scheduled-tasks/index.md) | v6.0: after a pause on a usage limit the front desk sets one for the reset, and the run goes on by itself if the session is still open. | suite |
| [Cap on agents at once](/agents-and-parallel-work/workflows/runtime-limits-and-concurrency.md) | `bin/crucible-claude` starts the session with 64 instead of the machine's default. | [test](/experiments/workflow-concurrency-cap.md) |
| [Cache lifetime for agents](/core-concepts/prompt-caching/cache-ttl-controls-reference.md) | `bin/crucible-claude` starts the session with one hour. | [test](/experiments/agent-cache-lifetime.md) |
| [Waiting for background work at exit](/automation/headless/background-work-at-exit.md) | A session of `claude -p` stops a run ten minutes after its last turn. `bin/crucible-claude` takes the limit away (v6.0); without it `desk` and `launch` say so. | a live run on 2.1.358 was stopped with its second agent at work, and went on with `launch --resume` |
| [Headless runs](/automation/headless/print-mode-basics.md) | The standalone runner starts one headless session per agent on hosts without the workflow tool. | suite, one small run |
| [Headless runs](/automation/headless/print-mode-basics.md) that agents start themselves to try out a prompt, a skill or an agent | v6.3: `<run>/bin/claude` stands before the real program in the path of such a command. It waits for a place on this machine, hands everything on unchanged, and counts what the session drew from its transcript. The office refuses the bare command to agents of a run. | live probes on 2.1.358, suite |
| Agent transcripts | The save step reads them for tokens, model calls, cache rebuilds and time. | [counting](/experiments/code-mode-reaches-workflow-agents.md) |
| [Nested subagents](/agents-and-parallel-work/sub-agents/nested-subagents.md), through [a headless child session](/automation/headless/index.md) | A workflow's agents get no tool that starts agents, so a solver hands bulk work with no claim of its own (a large body of reading, a wide search, a long build or test run) to a helper session started by `scripts/crucible_helper.py`, which may start another. The launcher caps how many work at once and how deep they go, holds them to an allowance inside the run's ceiling, records each and ends each. Solvers only. | [no tool](/experiments/workflow-agents-cannot-start-helpers.md), [the child session](/experiments/nesting-through-a-child-session.md), [counted and closed](/experiments/helper-sessions-counted-and-closed.md). Not yet measured on a real run. |

# Recorded, not relied on

| Feature | Why only recorded | What would change it |
| --- | --- | --- |
| [Code Mode](/model-and-responses/code-mode/code-mode-overview.md) | It reaches a run's agents where the session that starts the run has it, breaks nothing, and saved nothing on five small tasks and on one whole run, where the agents looked at more for the same price. `bin/crucible-claude` turns it on since v6.0, because the owner wants it, also with `-p`; helpers have it when the user's settings turn it on. The office holds inside its scripts. | [a run](/experiments/code-mode-model-calls-on-small-tasks.md) of agents that work for hours |
| [Waiting out a usage limit](/agents-and-parallel-work/workflows/workflow-usage-limit-pause.md) | The host does it only in a terminal session; elsewhere the engine pauses, keeps everything, and `launch --resume` goes on. | nothing: both paths stay |

# Left out, with reasons

| Feature | Why not | What would change it |
| --- | --- | --- |
| [Custom agent types per role](/agents-and-parallel-work/sub-agents/frontmatter-fields.md) | Work, but give nothing a session setting does not, and need an install step. | [an attacker changing a solver's files](/experiments/custom-agent-types-in-workflows.md) |
| [Another compaction window](/agents-and-parallel-work/sub-agents/subagent-auto-compaction.md) | Earlier saves at most 4% of the reading; later (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`) means longer, dearer sessions. Agents are told in time to write down what they have. | [agents compacted](/experiments/context-growth-without-compaction.md) in many runs although they were warned |
| [Agent teams](/agents-and-parallel-work/agent-teams/agent-teams-overview-and-enable.md) | Agents decide between themselves and talk freely: the opposite of code deciding and of an attacker who never sees the solver's reasoning. | nothing foreseeable |
| [Denying messaging tools for a whole session](/experiments/deny-messaging-tools-for-a-run.md) | It would bind the session's own agent too. The office refuses them to the agents of a run only (v6.0). | nothing foreseeable |
| [Fallback model chain](/model-and-responses/model-config/fallback-model-chains.md) | An agent would carry on with a weaker model, and a weaker model must never check a stronger one. | a way to see the switch in code and discard that agent's verdict |
| [/goal](/automation/goal/goal-command.md), [hooks that judge](/automation/hooks-guide/prompt-and-agent-hooks.md) | A model decides when work is done; in crucible code does. | nothing foreseeable |
| Starting every run from an app in [a session of its own](/experiments/code-mode-reaches-workflow-agents.md), so that its agents have Code Mode and the launcher's settings | By hand it is one command: `crucible-claude -p "/crucible --go …"`. As the rule it would take the progress view and the approval of the plan away from the app, for [no saving that could be measured](/experiments/code-mode-model-calls-on-small-tasks.md). | a real saving on a run of agents that work for hours |
| A plugin marketplace | A review commits in the clone, which a plugin cache would hide, and the command would become `/crucible:crucible`. | several users asking for it |
| [Background sessions](/agents-and-parallel-work/agent-view/dispatch-from-shell.md) | A running workflow does not move to a background session by itself. | the host carrying workflows over |

# Not yet looked at closely

Scheduled reviews ([routines](/platforms-and-integrations/routines/index.md)), usage figures from telemetry ([monitoring](/usage-and-costs/monitoring-usage/index.md)) instead of transcripts, the permission setting that denies instead of asking (`permissions.denyInsteadOfPrompting`) for sessions that are not in bypass mode, and everything about the Agent SDK as a host.
