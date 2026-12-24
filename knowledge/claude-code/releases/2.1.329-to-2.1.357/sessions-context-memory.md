---
type: "Release Digest"
title: "Sessions, context and memory, 2.1.329 to 2.1.357"
description: "Release-note changes to resume, compaction, transcripts, memory and context handling between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [sessions, resume, compaction, memory, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: []
requires: ""
identifiers:
  - "MEMORY.md"
  - "idleCompaction"
  - "autoCompactWindow"
  - "--resume"
  - "/login"
  - "CLAUDE.md"
  - "/compact"
  - "/autocompact"
  - "CLAUDE_CODE_AUTO_COMPACT_WINDOW"
  - "/config"
  - "EnterWorktree"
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
| 2.1.354 | 2026-12-21 | A notice says when a resumed conversation is still open elsewhere, since the two do not see each other's work. | |
| 2.1.354 | 2026-12-21 | A warning says when the memory index is over its load limit of 200 lines or 25 KB. | `MEMORY.md` |
| 2.1.353 | 2026-12-18 | Auto-compaction no longer starts too late with code or non-English text on cloud providers. | |
| 2.1.353 | 2026-12-18 | Idle compaction no longer repeats for almost no gain. | `idleCompaction` |
| 2.1.352 | 2026-12-17 | Transcripts of very long sessions no longer grow by gigabytes from repeated tool lists. | |
| 2.1.352 | 2026-12-17 | A managed compaction window applies without cached settings and in running sessions. | `autoCompactWindow` |
| 2.1.349 | 2026-12-16 | After a crash in the middle of a reply, Claude is told that a command may already have run. | `--resume` |
| 2.1.349 | 2026-12-16 | Signing in to another account no longer resets a 400K compaction window to 1M. | `/login` |
| 2.1.348 | 2026-12-15 | The memory index is no longer presented as instructions to follow exactly; strict rules belong in CLAUDE.md. | `MEMORY.md`, `CLAUDE.md` |
| 2.1.347 | 2026-12-14 | Claude no longer overwrites memories it has not read or lines another session added. | `MEMORY.md` |
| 2.1.347 | 2026-12-14 | After a compaction Claude is no longer told to carry on and ask nothing. | `/compact` |
| 2.1.345 | 2026-12-10 | A remembered go-ahead of the user counts again. | |
| 2.1.341 | 2026-12-09 | Compaction writes its summary directly, without a draft first. | `/compact` |
| 2.1.341 | 2026-12-09 | Compaction works with many large images. | |
| 2.1.340 | 2026-12-08 | Messages are no longer missing after Claude Code was killed in the middle of a reply. | |
| 2.1.337 | 2026-12-04 | Git branch and status survive a compaction where git status is slow. | |
| 2.1.336 | 2026-12-03 | A line says when automatic compaction gives up. | |
| 2.1.335 | 2026-12-03 | The error for repeated compaction names instruction files when they fill the context. | |
| 2.1.334 | 2026-12-01 | Automatic compaction runs near 400K tokens on most current 1M models, also in claude -p and the SDK (rolled out over time). | `/autocompact`, `autoCompactWindow`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW` |
| 2.1.334 | 2026-12-01 | The compaction window can be seen and changed in the configuration screen. | `/config` |
| 2.1.334 | 2026-12-01 | Draft notes no longer stay in front of the summary. | |
| 2.1.333 | 2026-11-30 | Uploaded files and saved tool results are not attached again after a compaction. | |
| 2.1.332 | 2026-11-25 | CLAUDE.md is no longer sent twice after a move into a worktree. | `EnterWorktree` |
