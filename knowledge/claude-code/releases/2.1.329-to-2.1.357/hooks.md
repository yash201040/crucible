---
type: "Release Digest"
title: "Hooks, 2.1.329 to 2.1.357"
description: "Release-note changes to hook events, inputs, decisions, onFailure, limits and managed hooks between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [hooks, automation, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: []
requires: ""
identifiers:
  - "SubagentStop"
  - "PreToolUse"
  - "StructuredOutput"
  - "mcp_tool"
  - "onFailure"
  - "PostToolUse"
  - "SessionStart"
  - "Setup"
  - "CwdChanged"
  - "FileChanged"
  - "SubagentHandback"
  - "last_assistant_message"
  - "CLAUDE_CODE_STOP_HOOK_BLOCK_CAP"
  - "disableAllHooks"
  - "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"
  - "updatedInput"
  - "attachments"
  - "CLAUDE_ENV_FILE"
  - "model"
  - "context_window.context_window_size"
  - "async"
  - "Stop"
  - "built_in"
  - "Interrupt"
  - "asyncRewake"
  - "PreSkillShellCommand"
  - "PermissionDenied"
  - "retry"
  - "--continue"
  - "background_tasks"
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
| 2.1.354 | 2026-12-21 | Reverted: SubagentStop hooks can no longer block structured output or read it. Check it with a PreToolUse hook on StructuredOutput. | `SubagentStop`, `PreToolUse`, `StructuredOutput` |
| 2.1.354 | 2026-12-21 | MCP tool hooks retry when their server restarts, so they may run twice; block mode still refuses when the retry fails. | `mcp_tool`, `onFailure` |
| 2.1.354 | 2026-12-21 | A managed PostToolUse hook that rewrites the output of a failed call cannot turn it into a success. | `PostToolUse` |
| 2.1.354 | 2026-12-21 | Session and folder hooks run with a read-only configuration folder. | `SessionStart`, `Setup`, `CwdChanged`, `FileChanged` |
| 2.1.353 | 2026-12-18 | SubagentStop can block a subagent that reports through the hand-back tool, up to the stop-hook cap, and reads the report as the last message. | `SubagentStop`, `SubagentHandback`, `last_assistant_message`, `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` |
| 2.1.353 | 2026-12-18 | MCP tool hooks block the guarded action in some cases when the server is lost, unless set to continue. | `mcp_tool`, `onFailure` |
| 2.1.353 | 2026-12-18 | Turning all hooks off in user settings wins over a project's settings. | `disableAllHooks` |
| 2.1.352 | 2026-12-17 | PostToolUse sees an empty success for a command that was moved to the background because a message waited. | `PostToolUse`, `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` |
| 2.1.352 | 2026-12-17 | A managed PreToolUse hook may return an input field that the tool does not have. | `updatedInput` |
| 2.1.349 | 2026-12-16 | PostToolUse gets little or no output from a command with sleep that moves to the background. | `PostToolUse` |
| 2.1.349 | 2026-12-16 | When a PreToolUse hook defers several calls of one reply in claude -p, the first stays deferred and Claude retries the rest. | `PreToolUse` |
| 2.1.348 | 2026-12-15 | UserPromptSubmit hooks receive the images and documents sent with a prompt. | `attachments` |
| 2.1.348 | 2026-12-15 | claude -p warns on stderr when it goes on although a managed hook could not run. | |
| 2.1.347 | 2026-12-14 | SessionStart hooks no longer add the same environment lines at every resume and compaction. | `CLAUDE_ENV_FILE` |
| 2.1.346 | 2026-12-11 | Auto mode checks Claude's edits to scripts that PreToolUse and PermissionRequest hooks run. | |
| 2.1.345 | 2026-12-10 | Tool, permission and Stop hooks receive the model and the size of its context window. | `model`, `context_window.context_window_size` |
| 2.1.345 | 2026-12-10 | Auto mode ignores approvals from hooks of skills, commands and agents; hooks in settings and plugins still count. | |
| 2.1.345 | 2026-12-10 | A failing background hook is shown, and Claude gets the message of an async hook that exits with 2. | `async` |
| 2.1.341 | 2026-12-09 | On Windows, Bash refuses most commands whose backslashes a hook doubled. | |
| 2.1.339 | 2026-12-07 | Sessions warn what will change for hooks that edit tool input once the built-in auto-mode check ends. | |
| 2.1.339 | 2026-12-07 | Stop hooks no longer get an earlier turn's reply when a turn ends without text. | `Stop` |
| 2.1.337 | 2026-12-04 | Hooks see whether an MCP server is built into the app. | `built_in` |
| 2.1.335 | 2026-12-03 | New event when a turn is interrupted, saying whether a person, another session or the system did it. | `Interrupt` |
| 2.1.333 | 2026-11-30 | A hook that keeps waking Claude is stopped after eight wakes in a row. | `asyncRewake`, `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` |
| 2.1.333 | 2026-11-30 | Hook output without end no longer fills memory in claude -p. | |
| 2.1.332 | 2026-11-25 | New event that can refuse the inline shell commands of a skill or command while it loads. | `PreSkillShellCommand` |
| 2.1.332 | 2026-11-25 | A hook that blocks with a very large message is cut at about 50,000 characters. | |
| 2.1.331 | 2026-11-23 | Asking for a retry in a PermissionDenied hook now means: only if the user asked for that call. | `PermissionDenied`, `retry` |
| 2.1.331 | 2026-11-23 | SubagentStop hooks wait until the last reply is in the transcript. | `SubagentStop` |
| 2.1.330 | 2026-11-20 | Prompt hooks accept model aliases. | `model` |
| 2.1.330 | 2026-11-20 | Environment set by a SessionStart hook survives a continued claude -p. | `SessionStart`, `--continue` |
| 2.1.329 | 2026-11-19 | A PreToolUse hook that errors no longer refuses a Code Mode script's call unless told to. | `onFailure` |
| 2.1.329 | 2026-11-19 | Stop and SubagentStop hooks list a watch as monitor, not shell. | `background_tasks` |
