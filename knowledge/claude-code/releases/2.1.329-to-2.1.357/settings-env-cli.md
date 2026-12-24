---
type: "Release Digest"
title: "Settings, environment variables and CLI, 2.1.329 to 2.1.357"
description: "Release-note changes to settings keys, environment variables, command-line flags, gateway and login settings between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [settings, environment-variables, cli, gateway, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: []
requires: ""
identifiers:
  - "forceLoginOrgUUID"
  - "forceRemoteSettingsRefresh"
  - "autoUpdatesChannel"
  - "/v1/messages"
  - "CLAUDE_CONFIG_DIR"
  - "@~/.claude/CLAUDE.md"
  - "CLAUDE_STREAM_IDLE_TIMEOUT_MS"
  - "customHeadersHelper"
  - "allowedAdminConsoleOrgUUIDs"
  - "~/.claude.json"
  - "~/.claude/settings.json"
orchestration: "medium"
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
| 2.1.354 | 2026-12-21 | A login of another organization can stop some sessions from starting when managed settings are forced. | `forceLoginOrgUUID`, `forceRemoteSettingsRefresh` |
| 2.1.353 | 2026-12-18 | From 2027-01-06 a native install stays on its version when the release channel moves back before 2.1.353. | `autoUpdatesChannel` |
| 2.1.352 | 2026-12-17 | From 2027-01-05 or later, paid subscriptions behind a proxy or custom certificate send some requests to further paths: match the prefix. | `/v1/messages` |
| 2.1.352 | 2026-12-17 | A configuration folder that starts with a tilde is warned about: it is not expanded. | `CLAUDE_CONFIG_DIR` |
| 2.1.347 | 2026-12-14 | With a configuration folder set, the instructions in the home folder's .claude stop loading (breaking). | `CLAUDE_CONFIG_DIR`, `@~/.claude/CLAUDE.md` |
| 2.1.347 | 2026-12-14 | The wait for a first response behind a gateway ends at five minutes. | `CLAUDE_STREAM_IDLE_TIMEOUT_MS` |
| 2.1.341 | 2026-12-09 | A command can supply headers for model requests. | `customHeadersHelper` |
| 2.1.339 | 2026-12-07 | Binaries need a stack limit of at least 540 KB on Linux and macOS. | |
| 2.1.336 | 2026-12-03 | A setting applies one organization's console settings after sign-in. | `allowedAdminConsoleOrgUUIDs` |
| 2.1.332 | 2026-11-25 | A configuration file being saved by another session is no longer reported as corrupted. | `~/.claude.json` |
| 2.1.330 | 2026-11-20 | User settings are no longer lost when several processes save at once. | `~/.claude/settings.json` |
