---
type: "Release Digest"
title: "Models, effort, cost and usage, 2.1.329 to 2.1.357"
description: "Release-note changes to models, effort levels, fast mode, context windows, pricing, usage limits, prompt cache, retries and OpenTelemetry between 2.1.329 and 2.1.357."
resource: "https://code.claude.com/docs/en/changelog"
tags: [models, effort, cost, usage-limits, prompt-caching, opentelemetry, release-notes]
kind: "mixed"
maturity: "unlabelled"
since: ""
surfaces: []
requires: ""
identifiers:
  - "claude-opus-5-6"
  - "opus"
  - "claude-sonnet-5-6"
  - "sonnet"
  - "/effort"
  - "/autocompact"
  - "CLAUDE_CODE_EXTRA_BODY"
  - "/usage"
  - "--fallback-model"
  - "fallbackModel"
  - "CLAUDE_CODE_RETRY_WATCHDOG"
  - "CLAUDE_STREAM_IDLE_TIMEOUT_MS"
  - "OTEL_LOG_TOOL_NAMES"
  - "api_request"
  - "cost_usd"
  - "CLAUDE_CODE_WEB_SEARCH_MODEL"
  - "ultrathink"
  - "error.type"
  - "canonical_model"
  - "ANTHROPIC_BASE_URL"
  - "lockedEffortLevel"
  - "/model"
  - "/btw"
  - "promptCacheTtl"
  - "subagentPromptCacheTtl"
  - "used_percentage"
  - "remaining_percentage"
  - "CLAUDE_CODE_DISABLE_AGENT_PROGRESS_SUMMARIES"
  - "modelPricing"
  - "cacheWrite5m"
  - "cacheWrite1h"
  - "longPrompt"
  - "--system-prompt"
  - "__SYSTEM_PROMPT_DYNAMIC_BOUNDARY__"
  - "availableModels"
  - "max_tokens"
  - "CLAUDE_CODE_MAX_OUTPUT_TOKENS"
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
| 2.1.354 | 2026-12-21 | New default Opus: 1M context, 4 and 20 USD per million tokens in and out. The alias moves to it on most plans. | `claude-opus-5-6`, `opus` |
| 2.1.354 | 2026-12-21 | New default Sonnet: 1M context, 2 and 10 USD per million tokens. The alias moves to it. | `claude-sonnet-5-6`, `sonnet` |
| 2.1.354 | 2026-12-21 | Effort starts at medium on the 5.6 models; a level or compaction window saved for 5.5 does not carry over. | `/effort`, `/autocompact` |
| 2.1.354 | 2026-12-21 | On Enterprise the 5.6 models are off until an admin allows them. | |
| 2.1.354 | 2026-12-21 | Sonnet 5.6 gives an error when thinking is disabled or between tools through the extra body (breaking). | `CLAUDE_CODE_EXTRA_BODY` |
| 2.1.354 | 2026-12-21 | The Stats tab counts each response once (totals were two to three times too high) and includes workflow agents. | `/usage` |
| 2.1.354 | 2026-12-21 | When an alias and its whole fallback list are unavailable, an older version of the model answers (cloud providers). | `--fallback-model`, `fallbackModel` |
| 2.1.354 | 2026-12-21 | Bedrock waits up to 15 minutes and retries less with betas off, unless the retry watchdog is on. | `CLAUDE_CODE_RETRY_WATCHDOG`, `CLAUDE_STREAM_IDLE_TIMEOUT_MS` |
| 2.1.353 | 2026-12-18 | Opus 4.1 retires on Bedrock on 2027-01-08. | |
| 2.1.352 | 2026-12-17 | Tool, skill and plugin names can be logged without inputs. | `OTEL_LOG_TOOL_NAMES` |
| 2.1.349 | 2026-12-16 | Each try of an API request has its own event with its own cost: add up all events for a total. | `api_request`, `cost_usd` |
| 2.1.349 | 2026-12-16 | The model for web searches can be chosen. | `CLAUDE_CODE_WEB_SEARCH_MODEL` |
| 2.1.347 | 2026-12-14 | Changing effort keeps the prompt cache on Bedrock, Google Cloud and the apps gateway. | `/effort`, `ultrathink` |
| 2.1.346 | 2026-12-11 | Trace spans carry error type, request settings and tool names; failed turns have an error status. | `error.type` |
| 2.1.345 | 2026-12-10 | Messages that safeguards flag as cryptanalysis switch model by themselves: Fable 5.2 to 5.1, Opus 5.5 to Opus 5. | |
| 2.1.345 | 2026-12-10 | Telemetry names each model the same way everywhere and gives each request's cost and window size. | `canonical_model` |
| 2.1.345 | 2026-12-10 | Status lines of subagents use far fewer tokens behind a proxy. | `ANTHROPIC_BASE_URL` |
| 2.1.340 | 2026-12-08 | Admins can lock the effort level. | `lockedEffortLevel` |
| 2.1.339 | 2026-12-07 | Haiku 5.5 is offered on Bedrock, Vertex and Foundry. | `/model` |
| 2.1.339 | 2026-12-07 | Side questions follow the main cache lifetime, not the subagents'. | `/btw`, `promptCacheTtl`, `subagentPromptCacheTtl` |
| 2.1.336 | 2026-12-03 | Status line percentages count against the auto-compact window. | `used_percentage`, `remaining_percentage` |
| 2.1.335 | 2026-12-03 | Subagent progress summaries are written from short notes, for far fewer tokens (330: apps gateway; 335: Mantle and Claude Platform on AWS). | `CLAUDE_CODE_DISABLE_AGENT_PROGRESS_SUMMARIES` |
| 2.1.334 | 2026-12-01 | Price tables can hold separate cache-write prices per lifetime. | `modelPricing`, `cacheWrite5m`, `cacheWrite1h`, `longPrompt` |
| 2.1.334 | 2026-12-01 | A replaced system prompt with a boundary line gets its own cache for the part above it, also on cloud providers. | `--system-prompt`, `__SYSTEM_PROMPT_DYNAMIC_BOUNDARY__` |
| 2.1.333 | 2026-11-30 | A note says when a fallback model answered (VS Code). | |
| 2.1.332 | 2026-11-25 | A family name in the fallback list is kept when only an older version is allowed. | `--fallback-model`, `availableModels` |
| 2.1.332 | 2026-11-25 | The Sonnet alias moves to 5.5 on Vertex and Foundry, and Foundry's Opus alias to 5.5. | `sonnet`, `opus` |
| 2.1.330 | 2026-11-20 | The retry when an output limit is too high is back after its removal in 2.1.329. | `max_tokens`, `CLAUDE_CODE_MAX_OUTPUT_TOKENS` |
| 2.1.329 | 2026-11-19 | Usage and model screens say when usage credits have run out. | `/usage`, `/model` |

# Not found in the documentation pages

- `OTEL_LOG_TOOL_NAMES`
- `canonical_model`
- `lockedEffortLevel`
