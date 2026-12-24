---
type: "Release Digest"
title: "MCP and tools, 2.1.329 to 2.1.357"
description: "Release-note changes to MCP servers, MCP tasks, Monitor, Read, web tools, Artifact and other built-in tools between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [mcp, tools, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: []
requires: ""
identifiers:
  - "CLAUDE_CODE_DISABLE_MCP_TASKS"
  - "anthropic/maxResultSizeChars"
  - "Grep"
  - "Read"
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
| 2.1.352 | 2026-12-17 | Subscriptions to MCP server events no longer end after 30 minutes in apps. | |
| 2.1.349 | 2026-12-16 | Events of MCP servers can be subscribed to (opt-in beta on personal plans). | |
| 2.1.349 | 2026-12-16 | Background commands stopped for low memory can be restarted by Claude. | |
| 2.1.348 | 2026-12-15 | An MCP call the user stopped is not started again after a restart. | |
| 2.1.347 | 2026-12-14 | Long-running MCP tasks work in forks and in subagents of the apps. | `CLAUDE_CODE_DISABLE_MCP_TASKS` |
| 2.1.346 | 2026-12-11 | Results of background MCP tools over 50,000 characters go to a file. | `anthropic/maxResultSizeChars` |
| 2.1.341 | 2026-12-09 | Limited claude.ai connectors ask before every use of a tool without a setting of its own. | |
| 2.1.334 | 2026-12-01 | Grep applies fewer ignore files in some sessions, so it can show files it used to hide. | `Grep` |
| 2.1.333 | 2026-11-30 | A subagent's own MCP server keeps its own tool descriptions when another server has the same name. | |
| 2.1.333 | 2026-11-30 | A remote MCP tool no longer runs twice when the session moves to the background. | |
| 2.1.333 | 2026-11-30 | Reading a large file no longer hangs when the token count gets no answer. | `Read` |

# Not found in the documentation pages

- `CLAUDE_CODE_DISABLE_MCP_TASKS`
