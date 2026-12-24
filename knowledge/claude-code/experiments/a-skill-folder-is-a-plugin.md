---
type: "Experiment"
title: "A skill folder that holds a plugin manifest is loaded as a plugin, also through a link"
description: "With .claude-plugin/plugin.json in it, a folder under ~/.claude/skills is a skill and a plugin at once: its hooks module runs in every new session and the command keeps its short name."
tags: [skills, plugins, mods, install]
kind: "behavior"
maturity: "unlabelled"
since: ""
surfaces: [cli, sdk]
requires: ""
identifiers:
  - ".claude-plugin/plugin.json"
  - "hooks/hooks.json"
  - "~/.claude/skills"
  - "--plugin-dir"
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

A hooks module needs a plugin. Does that mean a second install step, a marketplace, and a longer command name for a skill that is one cloned folder?

# What was tried

| Folder | Result |
| --- | --- |
| `~/.claude/skills/<name>/` with `SKILL.md`, `.claude-plugin/plugin.json` and `hooks/hooks.json` | the next session loaded the skill as `/<name>` and ran the hooks module |
| the same, reached through a symbolic link | the same |
| a session that was already open | it does not have the module: plugins are read when a session starts |

# Result

One clone installs both. The module runs in every session of the user, so it has to do nothing at all for an agent that is not its own.

# What it means for crucible

The framework folder carries a manifest since v6.0. Installing stays one clone and one command.

Each probe was a workflow script with a few small agents, on Claude Code 2.1.358 on 2026-12-24, in a headless session (`claude -p`) unless the table says otherwise. A result holds for that release only: run the probe again after an update.
