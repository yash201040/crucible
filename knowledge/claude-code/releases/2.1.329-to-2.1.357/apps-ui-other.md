---
type: "Release Digest"
title: "Apps, UI and other, 2.1.329 to 2.1.357"
description: "Release-note changes to VS Code, Desktop, cloud sessions, Remote Control, Claude Tag, Code Review and terminal UI between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [vscode, desktop, cloud, remote-control, ui, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: []
requires: ""
identifiers:
  - "connector-downloads"
  - "/config"
  - "/code-review --stack"
  - "/plugin"
  - "/code-review"
  - "--include-nits"
  - "--include-pre-existing"
  - "/remote-control"
  - "/rename"
  - "/schedule"
  - "/routines"
  - "/workflows"
  - "/fork"
orchestration: "low"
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
| 2.1.354 | 2026-12-21 | Files of connectors can be sent and saved in the terminal, VS Code and the desktop app; not in claude -p. | `connector-downloads` |
| 2.1.353 | 2026-12-18 | Notifications show the session's name and the start of the reply. | `/config` |
| 2.1.352 | 2026-12-17 | Code review covers a stack of branches in one run. | `/code-review --stack` |
| 2.1.349 | 2026-12-16 | Claude Platform documentation search is a built-in plugin on personal plans. | `/plugin` |
| 2.1.348 | 2026-12-15 | Code review looks for missed bugs and hides minor findings on Opus 5.5 and Fable below max effort. | `/code-review`, `--include-nits`, `--include-pre-existing` |
| 2.1.347 | 2026-12-14 | Remote Control: text after the command is sent as a message; renaming is a separate command. | `/remote-control`, `/rename` |
| 2.1.345 | 2026-12-10 | Cloud: a message box in a running subagent's panel. | |
| 2.1.341 | 2026-12-09 | Cloud: subagents resume by themselves after a restart. | |
| 2.1.333 | 2026-11-30 | VS Code: buttons to deny, deliver or always deliver held messages from other sessions. | |
| 2.1.332 | 2026-11-25 | The word routine becomes cloud scheduled task. | `/schedule`, `/routines` |
| 2.1.330 | 2026-11-20 | VS Code: a map of agents with running workflows, and forks of a conversation. | `/workflows`, `/fork` |

# Not found in the documentation pages

- `/code-review --stack`
