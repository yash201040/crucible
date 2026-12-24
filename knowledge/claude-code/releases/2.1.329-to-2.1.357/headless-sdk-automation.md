---
type: "Release Digest"
title: "Headless, SDK and automation, 2.1.329 to 2.1.357"
description: "Release-note changes to claude -p, the Agent SDK, self-hosted runner, scheduled tasks, /loop, /goal and unattended retries between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [headless, sdk, automation, self-hosted-runner, scheduled-tasks, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: [headless, sdk]
requires: ""
identifiers:
  - "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"
  - "--json-schema"
  - "--agent"
  - "/goal"
  - "--no-session-persistence"
  - "CLAUDE_CODE_SKIP_PROMPT_HISTORY"
  - "earlier_results"
  - "--output-format json"
  - "structured_output"
  - "--resume"
  - "context: fork"
  - "--fork-session"
  - "--release-idle-session-min"
  - "CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP"
  - "--allow-account-switch"
  - "timeout"
  - "--hooks-dir"
  - "CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG"
  - "/loop"
  - "BASH_DEFAULT_BACKGROUND_TIMEOUT_MS"
  - "keep_alive"
  - "isSynthetic"
  - "PushNotification"
  - "--hook-concurrency"
  - "spawn-runner"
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
| 2.1.354 | 2026-12-21 | claude -p no longer stops background subagents and workflows after ten minutes while a scheduled wake-up keeps the run open. | `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` |
| 2.1.354 | 2026-12-21 | claude -p no longer exits before a background subagent has reported. | |
| 2.1.354 | 2026-12-21 | claude -p no longer exits 1 with "No messages returned from query" when a usage update arrives after the result. | |
| 2.1.354 | 2026-12-21 | claude -p prints its reply when stopped by SIGTERM or Ctrl+C while it waits for background work. | |
| 2.1.354 | 2026-12-21 | Structured output works together with an agent that has a tool list. | `--json-schema`, `--agent` |
| 2.1.354 | 2026-12-21 | A chart hint in the system prompt no longer breaks the cache after a restart in claude -p and the SDK. | |
| 2.1.354 | 2026-12-21 | A goal may be 8,000 characters, and Claude stops sooner once it is met. | `/goal` |
| 2.1.354 | 2026-12-21 | Background output is removed at exit when no transcript is kept. | `--no-session-persistence`, `CLAUDE_CODE_SKIP_PROMPT_HISTORY` |
| 2.1.353 | 2026-12-18 | JSON output of claude -p carries the answers of earlier turns when background work starts another turn. | `earlier_results`, `--output-format json` |
| 2.1.353 | 2026-12-18 | Structured output is no longer missing when background work started a later turn. | `structured_output` |
| 2.1.353 | 2026-12-18 | No empty result when a reply switches to the fallback model partway. | |
| 2.1.352 | 2026-12-17 | Results of claude -p hold the whole answer, not only its last part. | |
| 2.1.352 | 2026-12-17 | Headless and SDK sessions keep their earlier conversation on resume. | `--resume` |
| 2.1.349 | 2026-12-16 | When a background command reaches its two-hour limit, Claude can keep waiting or resume the job (claude -p, SDK, cloud). | |
| 2.1.349 | 2026-12-16 | A forked skill returns its last text instead of a completion note in claude -p and the SDK. | `context: fork` |
| 2.1.349 | 2026-12-16 | A copy of a session no longer works on the original's goal. | `--fork-session` |
| 2.1.349 | 2026-12-16 | Self-hosted runner: an idle release also covers a session waiting at a nested subagent's permission prompt. | `--release-idle-session-min` |
| 2.1.348 | 2026-12-15 | claude -p can restore a damaged configuration file from its newest backup. | `CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP` |
| 2.1.348 | 2026-12-15 | claude -p stops before a plan's chat continues on an API key. | `--allow-account-switch`, `--fork-session` |
| 2.1.348 | 2026-12-15 | Shell lines of skills that use piped arguments are left for Claude in claude -p. | |
| 2.1.346 | 2026-12-11 | Commands with a timeout above ten minutes run their full time in claude -p, the SDK and cloud. | `timeout` |
| 2.1.346 | 2026-12-11 | claude -p exits 1 when a skill or command cannot build its prompt. | |
| 2.1.345 | 2026-12-10 | Self-hosted runner: a hooks folder that hangs or errors for a minute can stop a session from starting (breaking). | `--hooks-dir` |
| 2.1.341 | 2026-12-09 | claude -p stops before it continues a session of another account. | `--allow-account-switch`, `CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG` |
| 2.1.341 | 2026-12-09 | Resumed claude -p sessions no longer miss earlier messages. | |
| 2.1.340 | 2026-12-08 | claude -p warns when it cannot save its transcript. | |
| 2.1.339 | 2026-12-07 | On Vertex and Foundry, claude -p and subagents wait between retries. | |
| 2.1.337 | 2026-12-04 | A forked session no longer runs the original's loops and session tasks a second time. | `/loop` |
| 2.1.336 | 2026-12-03 | Default time limit of background commands can be raised in SDK and cloud sessions. | `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` |
| 2.1.336 | 2026-12-03 | One-shot claude -p runs started inside a Desktop, cloud or Remote Control session finish without waiting on a status request. | |
| 2.1.335 | 2026-12-03 | The result of a running command is in the transcript when claude -p is stopped with SIGTERM. | |
| 2.1.335 | 2026-12-03 | Plugins fetched during a first headless start may load only at a later start. | |
| 2.1.333 | 2026-11-30 | SDK sessions end background commands, monitors and wake-ups once their host is gone; the stream carries keep-alive lines. | `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`, `keep_alive` |
| 2.1.333 | 2026-11-30 | claude -p waits up to 30 seconds for a slow reader and warns when output is unread. | |
| 2.1.333 | 2026-11-30 | First prompt, subagents and claude -p go on after 30 seconds when git status stalls (was ten minutes). | |
| 2.1.332 | 2026-11-25 | Messages an app sends mid-turn count as the user's where feature flags are off; relayed text has to be marked. | `isSynthetic` |
| 2.1.332 | 2026-11-25 | Code Mode sessions in the SDK and claude -p keep the last reply on resume. | |
| 2.1.331 | 2026-11-23 | A scheduled run is told correctly whether a push notification was requested. | `PushNotification` |
| 2.1.330 | 2026-11-20 | Recurring session tasks and loops run up to 30 days instead of 7. | `/loop` |
| 2.1.330 | 2026-11-20 | claude -p exits 1 when its output file cannot be written on a full disk. | |
| 2.1.330 | 2026-11-20 | Self-hosted runner: spawn hooks run side by side, four per orchestrator by default. | `--hook-concurrency`, `spawn-runner` |
| 2.1.329 | 2026-11-19 | Leaving with "Exit and stop tasks" ends the session's scheduled tasks for good. | |
| 2.1.329 | 2026-11-19 | Tasks saved by earlier versions need scheduling again in new sessions. | |

# Not found in the documentation pages

- `CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG`
- `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS`
- `keep_alive`
