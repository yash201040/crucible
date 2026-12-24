---
type: "Release Digest"
title: "Permissions, sandbox and security, 2.1.329 to 2.1.357"
description: "Release-note changes to permission modes, auto mode, sandbox, allow, deny and ask rules, and what an unattended run may do between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [permissions, auto-mode, sandbox, security, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: []
requires: ""
identifiers:
  - "sandbox.filesystem.ask"
  - "permissions.deny"
  - "autoMode.soft_deny"
  - "autoMode.hard_deny"
  - "mcp__github__create_pull_request(repo:acme*)"
  - "sandbox.network.allowLocalPorts"
  - "--add-dir"
  - "dontAsk"
  - "Bash(rm *)"
  - "Bash(sed *)"
  - "xargs"
  - "Bash"
  - "rm"
  - "sandbox.allowNewRepositories"
  - "sandbox.autoAllowBashIfSandboxed"
  - "sandbox"
  - "sandbox.filesystem.allowRead"
  - "sandbox.credentials.preset"
  - "Bash(mv *)"
  - "CLAUDE_CODE_AUTO_MODE_SERVER"
  - "is_error"
  - "CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR"
  - "--allowedTools"
  - "--tools"
  - "/permissions"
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
| 2.1.354 | 2026-12-21 | Paths can be set so that sandboxed commands open them only after a prompt. | `sandbox.filesystem.ask` |
| 2.1.353 | 2026-12-18 | Auto mode shows Claude the block rules from the settings, so it runs into them less. | `permissions.deny`, `autoMode.soft_deny`, `autoMode.hard_deny` |
| 2.1.352 | 2026-12-17 | Deny and ask rules can name one parameter of an MCP tool. | `mcp__github__create_pull_request(repo:acme*)` |
| 2.1.352 | 2026-12-17 | Auto mode blocks a flagged recursive delete even when an ask rule covers it. | |
| 2.1.352 | 2026-12-17 | Sandboxed commands on macOS can reach named localhost ports. | `sandbox.network.allowLocalPorts` |
| 2.1.352 | 2026-12-17 | A command that first sets a shell variable is no longer refused early in a claude -p session. | |
| 2.1.349 | 2026-12-16 | git status, diff and log ask first outside auto mode when only a folder inside the repository is trusted. | `--add-dir` |
| 2.1.349 | 2026-12-16 | A sandboxed command to an unapproved site fails at once; the question comes after the turn. | |
| 2.1.349 | 2026-12-16 | After a subagent ends, auto mode can ask about a command it blocked in it. | |
| 2.1.349 | 2026-12-16 | Sandboxed sessions run shell start-up files in an empty folder, so project aliases do not load. | |
| 2.1.348 | 2026-12-15 | When a rule allows a program but not through xargs, Claude runs it directly instead of giving up (claude -p, dontAsk). | `dontAsk` |
| 2.1.347 | 2026-12-14 | Allow rules for a command no longer cover it when xargs runs it: it asks, or is refused in claude -p (breaking). | `Bash(rm *)`, `Bash(sed *)`, `xargs` |
| 2.1.347 | 2026-12-14 | SDK apps and GitHub Actions need a rule or the app's consent for read-only Bash with shell syntax (breaking). | `Bash` |
| 2.1.347 | 2026-12-14 | rm of the home folder, the whole disk or a top system folder is refused, also inside a script. | `rm` |
| 2.1.347 | 2026-12-14 | A prompt lets the user allow what auto mode blocked, when Claude stopped without it. | |
| 2.1.346 | 2026-12-11 | The sandbox keeps Claude Code's own program read-only. | |
| 2.1.346 | 2026-12-11 | Sandboxed commands can create repositories in the project on macOS when allowed. | `sandbox.allowNewRepositories` |
| 2.1.345 | 2026-12-10 | Auto mode checks sandboxed Bash commands like any other. | `sandbox.autoAllowBashIfSandboxed` |
| 2.1.345 | 2026-12-10 | Invalid managed sandbox values are no longer ignored and can stop the start (breaking). | `sandbox` |
| 2.1.341 | 2026-12-09 | Sandboxed commands no longer read saved SSH, cloud and similar logins by default. | `sandbox.filesystem.allowRead`, `sandbox.credentials.preset` |
| 2.1.341 | 2026-12-09 | Auto mode tells Claude to stop only programs it started. | |
| 2.1.340 | 2026-12-08 | Accept-edits mode asks before every mv; unattended runs need a rule. | `Bash(mv *)` |
| 2.1.340 | 2026-12-08 | Auto mode blocks flagged browser and simulator actions of MCP servers even when a rule allows them. | |
| 2.1.339 | 2026-12-07 | Sessions that do not get the server's check are warned that the built-in auto-mode check is ending (2027-02-16 per the documentation). | `CLAUDE_CODE_AUTO_MODE_SERVER` |
| 2.1.339 | 2026-12-07 | When its check cannot run, auto mode asks in more cases instead of refusing. | |
| 2.1.337 | 2026-12-04 | claude -p and SDK runs end as an error with exit 1 when auto mode could not check an action. | `is_error`, `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR` |
| 2.1.337 | 2026-12-04 | An old tool name or a bare star in a tool list no longer stops the launch (regression in 2.1.333). | `--allowedTools`, `--tools` |
| 2.1.336 | 2026-12-03 | Auto mode reviews more shell commands. | |
| 2.1.333 | 2026-11-30 | Some tool lists given as several values stop the launch: put the list in one value. | `--allowedTools`, `--tools` |
| 2.1.332 | 2026-11-25 | The permissions screen refuses rules that would be skipped at the next start. | `/permissions` |
| 2.1.330 | 2026-11-20 | More rm commands aimed at root, home or the working folder ask, and are refused where nobody can answer. | `rm` |
| 2.1.329 | 2026-11-19 | Auto mode runs git status less often; a command that discards changes may be blocked until the tree is checked. | |

# Not found in the documentation pages

- `mcp__github__create_pull_request(repo:acme*)`
- `sandbox.network.allowLocalPorts`
- `Bash(sed *)`
- `Bash(mv *)`
