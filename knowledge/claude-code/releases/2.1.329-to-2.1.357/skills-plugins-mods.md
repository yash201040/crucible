---
type: "Release Digest"
title: "Skills, plugins and mods, 2.1.329 to 2.1.357"
description: "Release-note changes to skills, plugins, marketplaces, mods and Code Mode between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [skills, plugins, mods, code-mode, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: []
requires: ""
identifiers:
  - "model"
  - "enabledPlugins"
  - "extraKnownMarketplaces"
  - "$ARGUMENTS"
  - "context: fork"
  - "maxTurns"
  - "/release-notes"
  - "/changelog"
  - "/status"
  - "/reload-plugins"
  - "/background"
  - "/fork"
  - "$.model.complete"
  - "$.model.stream"
  - "from"
  - "background: false"
  - "$.process.open"
  - "/claude-api harness-audit"
  - "session.stop"
  - "session.start"
  - "source"
  - "via"
  - "$.agent.spawn"
  - "cwd"
  - "$.store"
  - "$.fs.write"
  - "$.fs.stat"
  - "ifVersion"
  - "next.origin"
  - "agentId"
  - "tool_use_id"
  - "$.session.waitUntil"
  - "$.session.messages"
  - "$.session.load"
  - "session.load"
  - "session.state"
  - "$.prompt.submit"
  - "wait: false"
  - "$.state.set"
  - "schema"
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
| 2.1.354 | 2026-12-21 | Skills and commands with a family alias use the session's version of that family on cloud providers. | `model` |
| 2.1.349 | 2026-12-16 | Interactive sessions stop loading plugins that a project enables but that are not installed. | `enabledPlugins`, `extraKnownMarketplaces` |
| 2.1.347 | 2026-12-14 | In skills a dollar number has one digit, and one written after capitals stays as written. | `$ARGUMENTS` |
| 2.1.346 | 2026-12-11 | A forked skill no longer reports success at its turn limit or runs the wrong agent. | `context: fork`, `maxTurns` |
| 2.1.345 | 2026-12-10 | The command for release notes has a new name. | `/release-notes`, `/changelog` |
| 2.1.340 | 2026-12-08 | Skill, command and agent files with more than 64 KB of frontmatter do not load. | `/status` |
| 2.1.340 | 2026-12-08 | Code Mode waits up to five minutes for a file read or edit. | |
| 2.1.339 | 2026-12-07 | Open sessions load newly installed plugins by themselves. | `/reload-plugins` |
| 2.1.339 | 2026-12-07 | Resuming a Code Mode session where Code Mode is off moves it to the ordinary tools. | |
| 2.1.339 | 2026-12-07 | Code Mode works with Remote Control and with moving or forking a session. | `/background`, `/fork` |
| 2.1.339 | 2026-12-07 | Mods: model calls take messages and tools and can continue from a conversation's cached prefix. | `$.model.complete`, `$.model.stream`, `from` |
| 2.1.337 | 2026-12-04 | A running skill can be sent to the background in some apps. | `background: false` |
| 2.1.336 | 2026-12-03 | Mods can hold a long-lived child process. | `$.process.open` |
| 2.1.335 | 2026-12-03 | A bundled skill audits agent harness code written for older models: loop limits, subagents, context handling. | `/claude-api harness-audit` |
| 2.1.335 | 2026-12-03 | Mods hear who stopped a session, and may register hooks while the session starts. | `session.stop`, `session.start`, `source`, `via` |
| 2.1.334 | 2026-12-01 | Code Mode no longer counts a script's calls toward the context, which compacted early. | |
| 2.1.333 | 2026-11-30 | Code Mode works with OpenTelemetry tracing. | |
| 2.1.333 | 2026-11-30 | Mods: a folder given when starting an agent is honoured, or the start is refused with a reason. | `$.agent.spawn`, `cwd` |
| 2.1.333 | 2026-11-30 | Mods: compare-and-set on stored keys and files. | `$.store`, `$.fs.write`, `$.fs.stat`, `ifVersion` |
| 2.1.333 | 2026-11-30 | Mods: events say which subagent or tool call caused them. | `next.origin`, `agentId`, `tool_use_id` |
| 2.1.333 | 2026-11-30 | Mods: claude -p and the SDK wait up to 30 seconds at exit for registered work. | `$.session.waitUntil` |
| 2.1.333 | 2026-11-30 | Mods: read the running session's rows or another saved session of the project. | `$.session.messages` |
| 2.1.333 | 2026-11-30 | Mods: resume, clear, branch or rewind a conversation; load can be vetoed. | `$.session.load`, `session.load` |
| 2.1.333 | 2026-11-30 | Mods: a session state event (busy, waiting, idle). | `session.state` |
| 2.1.333 | 2026-11-30 | Mods: a prompt can enter the running turn at its next step. | `$.prompt.submit`, `wait: false` |
| 2.1.333 | 2026-11-30 | Mods: state that follows resume, fork and rewind. | `$.state.set`, `lasts: "transcript"` |
| 2.1.333 | 2026-11-30 | Mods: JSON replies and extended thinking in model calls; the answer names its model. | `$.model.complete`, `schema`, `thinking` |
| 2.1.333 | 2026-11-30 | Mods: whether the prompt cache is warm, when it expires and why it missed. | `$.session.usage()`, `promptCache` |
| 2.1.333 | 2026-11-30 | Mods can send their own telemetry records. | `claude_code.plugin_event` |
| 2.1.333 | 2026-11-30 | Mods can take back a registered command, tool or agent. | `$.agent.register`, `dispose()` |
| 2.1.330 | 2026-11-20 | A skill's model setting leaves subagents, forks and compaction on the session's model. | `model` |
| 2.1.329 | 2026-11-19 | Code Mode works with OpenTelemetry events and metrics. | |

# Not found in the documentation pages

- `$.model.stream`
- `/claude-api harness-audit`
- `session.stop`
- `$.fs.stat`
- `ifVersion`
- `$.session.waitUntil`
- `$.session.load`
- `session.load`
- `session.state`
- `wait: false`
- `lasts: "transcript"`
- `$.session.usage()`
- `claude_code.plugin_event`
- `dispose()`
