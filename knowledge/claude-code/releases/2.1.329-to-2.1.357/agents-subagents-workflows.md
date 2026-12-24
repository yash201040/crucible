---
type: "Release Digest"
title: "Agents, subagents and workflows, 2.1.329 to 2.1.357"
description: "Release-note changes to subagents, nested agents, teammates, messages between sessions, workflows, worktrees, background sessions and agent view between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [subagents, workflows, teammates, messaging, worktrees, background-agents, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: [cli, headless, sdk, desktop, ide]
requires: ""
identifiers:
  - "isolation: worktree"
  - "Ctrl+X Ctrl+K"
  - "TaskUpdate"
  - "Monitor"
  - "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS"
  - "TaskStop"
  - "--resume"
  - "parallel()"
  - "/branch"
  - "/cd"
  - "WebFetch"
  - "x-claude-code-request-class"
  - "claude agents"
  - "/workflows"
  - "SendMessage"
  - "/list-agents"
  - "CLAUDE_CODE_RETRY_WATCHDOG_MAX_SUBAGENT_MODEL_LIMIT_WAIT_MS"
  - "--no-session-persistence"
  - "--worktree"
  - "TaskCompleted"
  - "log()"
  - "Agent(model:*)"
  - "mcpServers"
  - "ExitWorktree"
  - "effort"
  - "/tasks"
orchestration: "high"
generated: { by: "claude-code/opus-5.6", at: "2026-12-24T00:00:00Z" }
sources:
  - id: "changelog"
    resource: "https://code.claude.com/docs/en/changelog"
    title: "Changelog 2.1.329 to 2.1.357"
stale_after: "2027-02-24T00:00:00Z"
---

# What changed

| Version | Date | What changed | Names |
|---|---|---|---|
| 2.1.354 | 2026-12-21 | An agent resumed after a usage limit is told that files may have changed meanwhile. | |
| 2.1.354 | 2026-12-21 | After a declined tool call a subagent is less likely to look for another way to do the same thing. | |
| 2.1.354 | 2026-12-21 | Asking for more subagents than may run at once no longer stops Claude: the rest start as others finish. | |
| 2.1.354 | 2026-12-21 | A resumed background subagent with its own worktree no longer edits the main checkout when it had changed nothing yet. | `isolation: worktree` |
| 2.1.354 | 2026-12-21 | Subagents limited to Read, Grep and Glob no longer receive the user's recent messages in auto mode (a leak since 2.1.347). | |
| 2.1.354 | 2026-12-21 | Worktrees and branches of agents that end at the same moment are cleaned up. | |
| 2.1.354 | 2026-12-21 | A workflow agent with a schema no longer reports success when the content filter stopped its reply (regression in 2.1.353). | |
| 2.1.354 | 2026-12-21 | In cloud sessions a nested subagent's result is no longer lost after two minutes. | |
| 2.1.354 | 2026-12-21 | Stopping all agents no longer lets Claude launch the next batch at once. | `Ctrl+X Ctrl+K` |
| 2.1.353 | 2026-12-18 | A resumed workflow no longer reruns agents that had finished out of order; in cloud and Remote Control sessions a workflow can continue by itself after a restart. | |
| 2.1.353 | 2026-12-18 | TaskUpdate warns when an agent claims a task that is still blocked. | `TaskUpdate` |
| 2.1.353 | 2026-12-18 | Subagents no longer start in an empty folder after the launch folder was renamed or removed. | |
| 2.1.353 | 2026-12-18 | Background sessions in a repository without commits edit the folder directly until the first commit. | |
| 2.1.352 | 2026-12-17 | Workflow agents continue from where they stopped after a usage-limit reset or a resume; before, they began again. | |
| 2.1.352 | 2026-12-17 | A subagent that Claude stopped can be continued; it is no longer told that its command was rejected. | |
| 2.1.352 | 2026-12-17 | Programs started by a stopped subagent end with it, and a message from another agent no longer loses a subagent's result (cloud providers, or telemetry off). | |
| 2.1.352 | 2026-12-17 | Background subagents in apps, claude -p and the SDK resume as soon as their command or Monitor ends, not only after the main agent's first turn. | `Monitor` |
| 2.1.352 | 2026-12-17 | A stopped teammate no longer runs its queued tool calls. | |
| 2.1.352 | 2026-12-17 | Where a subagent has a message waiting, a command over a minute old moves to the background (cloud providers or telemetry off; not claude -p). | |
| 2.1.349 | 2026-12-16 | Subagents running at once per session: default 64 instead of 20 (32 with 4 GB of memory or less). | `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` |
| 2.1.349 | 2026-12-16 | A subagent can stop background agents that it started itself. | `TaskStop` |
| 2.1.349 | 2026-12-16 | A very large starting prompt survives a subagent's compaction. | |
| 2.1.349 | 2026-12-16 | Background agents stopped with Ctrl+C at an idle prompt can be resumed on request, also after a resume of the session. | `--resume` |
| 2.1.349 | 2026-12-16 | Subagents no longer mix up facts between web pages fetched at the same time. | |
| 2.1.349 | 2026-12-16 | Restarted cloud sessions keep background agents running and do not start nested agents and forked skills over. | |
| 2.1.348 | 2026-12-15 | A workflow no longer fails at once with "parallel() expects an array of functions, not promises" when its script was right. | `parallel()` |
| 2.1.348 | 2026-12-15 | An earlier subagent can be messaged after a branch of the session or its copy to another account. | `/branch` |
| 2.1.348 | 2026-12-15 | Claude no longer waits forever when told to continue only after a background subagent completes. | |
| 2.1.348 | 2026-12-15 | After a change of folder, subagents get the new folder's CLAUDE.md. | `/cd` |
| 2.1.348 | 2026-12-15 | What the user stopped (command, agent, monitor, MCP call) is not started again after a restart. | |
| 2.1.347 | 2026-12-14 | Subagents may write .md files whose names start with report, summary, findings or analysis. | |
| 2.1.347 | 2026-12-14 | What the user tells a running subagent counts when auto mode decides. | |
| 2.1.347 | 2026-12-14 | A late message no longer restarts a stopped subagent. | |
| 2.1.347 | 2026-12-14 | WebFetch allow rules cover pages read through a subagent. | `WebFetch` |
| 2.1.347 | 2026-12-14 | Teammates in tmux or iTerm2 panes stay in their team and are marked as subagents in gateway headers. | `x-claude-code-request-class` |
| 2.1.346 | 2026-12-11 | Subagents that start a Monitor no longer end early without a result or lose their task on resume. | `Monitor` |
| 2.1.346 | 2026-12-11 | Deleting a background session no longer deletes a worktree that another session uses. | `claude agents` |
| 2.1.346 | 2026-12-11 | Claude stops starting workflows once Ultracode is off, also in a compacted conversation. | |
| 2.1.345 | 2026-12-10 | Failed or stopped workflows can be resumed from the workflow view; finished agents do not run again. | `/workflows` |
| 2.1.345 | 2026-12-10 | Bash commands of parallel subagents no longer wait minutes where git status is slow. | |
| 2.1.345 | 2026-12-10 | Subagents' worktrees are unlocked when their background work ends and are not deleted when a message arrives at the finish. | |
| 2.1.345 | 2026-12-10 | Subagents in worktrees may use loops, source and other ordinary shell. | |
| 2.1.345 | 2026-12-10 | Subagents of a scheduled task get their own part, not the whole task. | |
| 2.1.345 | 2026-12-10 | Subagents and workflows survive a wake from sleep on Windows. | |
| 2.1.341 | 2026-12-09 | With the agents view open, finished agents stay ready for up to four hours. | `claude agents` |
| 2.1.341 | 2026-12-09 | Claude asks before it uses a worktree of a repository that is not trusted. | |
| 2.1.341 | 2026-12-09 | Finished subagents get messages after the session moved to the background. | |
| 2.1.340 | 2026-12-08 | Esc also cancels a workflow whose resume was requested in the running turn. | |
| 2.1.340 | 2026-12-08 | Workflows no longer stop with "bad file descriptor". | |
| 2.1.340 | 2026-12-08 | Messages to a running subagent are no longer refused where the security-guidance plugin is on. | |
| 2.1.339 | 2026-12-07 | Claude is told when a message to another local session was lost because that session ended first. | `SendMessage` |
| 2.1.339 | 2026-12-07 | Claude is less likely to give a subagent a costlier model than the session's without being asked. | |
| 2.1.339 | 2026-12-07 | Worktrees are kept when work was just saved in them or a workflow runs in them. | |
| 2.1.337 | 2026-12-04 | Read-only helper processes of the apps no longer appear as sessions or accept messages. | `/list-agents` |
| 2.1.337 | 2026-12-04 | A subagent waiting on a Monitor wakes when the watch ends. | `Monitor` |
| 2.1.337 | 2026-12-04 | Restarted cloud and self-hosted sessions no longer call a resumable workflow lost. | |
| 2.1.337 | 2026-12-04 | Compaction and spinner of an in-process teammate use its own effort. | |
| 2.1.336 | 2026-12-03 | Unattended retry can end a subagent's wait at some usage limits instead of sleeping until the reset. | `CLAUDE_CODE_RETRY_WATCHDOG_MAX_SUBAGENT_MODEL_LIMIT_WAIT_MS` |
| 2.1.336 | 2026-12-03 | A teammate's permission prompt can be answered from Remote Control. | |
| 2.1.336 | 2026-12-03 | The usage-limit message is shown once, not after each agent or workflow that ends at the limit. | |
| 2.1.335 | 2026-12-03 | Several worktree agents can start at once without "failed to read commondir". | |
| 2.1.335 | 2026-12-03 | A background agent keeps its task when woken in a session that saves no transcript. | `--no-session-persistence` |
| 2.1.335 | 2026-12-03 | TaskUpdate no longer reports a dependency on a task that does not exist. | `TaskUpdate` |
| 2.1.334 | 2026-12-01 | A workflow's progress is saved after the session moved to another folder or worktree. | |
| 2.1.334 | 2026-12-01 | Worktrees start from the right branch, and resuming one keeps its unpushed commit. | `--worktree` |
| 2.1.334 | 2026-12-01 | Subagents in Code Mode survive a script of more than ten minutes (second fix of "Agent stalled"; the first was in 2.1.332). | |
| 2.1.334 | 2026-12-01 | Teammates and hooks get a task's new subject after an update. | `TaskCompleted` |
| 2.1.333 | 2026-11-30 | Claude can stop one running agent of a workflow while the others go on. | |
| 2.1.333 | 2026-11-30 | A held message from another session that expires unanswered now gives a notice. | |
| 2.1.333 | 2026-11-30 | Messaging a running workflow agent no longer starts a second copy of it outside the workflow. | `SendMessage` |
| 2.1.333 | 2026-11-30 | Agent-team inboxes: messages are not lost during a write, and a teammate no longer repeats turns without end. | |
| 2.1.333 | 2026-11-30 | SendMessage explains its rules: a busy teammate reads at the end of its turn, and a lead without a teammate is addressed as main. | `SendMessage` |
| 2.1.333 | 2026-11-30 | A workflow script that logs in a tight loop no longer uses gigabytes. | `log()` |
| 2.1.333 | 2026-11-30 | Subagents report their own effort to hooks after a model fallback. | |
| 2.1.332 | 2026-11-25 | A prompt for held messages offers to always deliver from that sender. | |
| 2.1.332 | 2026-11-25 | Resuming a paused workflow in Code Mode no longer waits minutes for other background work. | |
| 2.1.331 | 2026-11-23 | Claude is told when a permission rule dropped its message to a subagent that had ended. | |
| 2.1.331 | 2026-11-23 | A rule on a subagent's model no longer blocks follow-up messages to it. | `Agent(model:*)` |
| 2.1.330 | 2026-11-20 | A subagent's model fallback carries over to the agents and forks it starts. | |
| 2.1.330 | 2026-11-20 | An MCP server declared by subagents stays up while any of them uses it. | `mcpServers` |
| 2.1.330 | 2026-11-20 | A stopped background subagent stays stopped. | |
| 2.1.330 | 2026-11-20 | Leaving a worktree no longer deletes one that another session works in. | `ExitWorktree` |
| 2.1.329 | 2026-11-19 | The effort given in an Agent call applies to named teammates. | `effort` |
| 2.1.329 | 2026-11-19 | An agent stopped while it was being resumed really stops. | |
| 2.1.329 | 2026-11-19 | A background task list shows one number for shells, monitors, agents, workflows and scheduled tasks. | `/tasks` |
