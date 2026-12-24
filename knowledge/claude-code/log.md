# Bundle Update Log

## 2026-12-25
* **Creation**: [What opens an agent's conversation](/experiments/a-typed-request-reaches-every-agent.md): in a terminal session the user's typed message stands before every prompt of the same turn. Found on the first runs crucible made in a terminal session of its own; the earlier ones had inherited an app's marks and did not show it.
* **Update**: [Code Mode on a whole run](/experiments/code-mode-model-calls-on-small-tasks.md): the same share of a week, nearly six times as many tool calls.
* **Correction**: [Code Mode](/experiments/code-mode-reaches-workflow-agents.md) is open to headless sessions by now, through `--settings` only, and is refused in a session that carries the name of an app Claude Code does not accept. The pages on its requirements, on turning it on and on its error messages say so.

## 2026-12-24
* **Creation**: Added a digest of the release notes from 2.1.329 to 2.1.357 (310 rows, one reader). The documentation pages were not read again: concepts outside `releases/`, `experiments/` and `playbooks/` still describe 2.1.328.
* **Creation**: Added five experiments on 2.1.358: [hooks that see every agent](/experiments/mods-see-every-agent-of-a-run.md), [a skill folder as a plugin](/experiments/a-skill-folder-is-a-plugin.md), [data files and waiting](/experiments/workflow-scripts-load-data-and-wait.md), [the order a resume depends on](/experiments/resume-depends-on-the-order-of-agents.md). The fifth came out of the first live run of crucible 6.0: [what `parallel()` hands back](/experiments/parallel-hands-back-copies.md).
* **Correction**: Agents are compacted near 367K tokens since 2.1.334: [context growth](/experiments/context-growth-without-compaction.md) said they never are. [What crucible uses](/playbooks/what-crucible-uses.md) follows v6.0; the row on the advisor is gone because the host switches it off on 2027-01-05. It names the ten minutes after which `claude -p` stops a running workflow.

## 2026-11-20
* **Creation**: Added [helper sessions, counted and closed](/experiments/helper-sessions-counted-and-closed.md): the launcher that makes nesting safe to use, its live tests, and what solvers did with it. The playbook now lists nested helpers as used.
* **Correction**: Nesting is possible after all, through a child session started from the shell: added [the test](/experiments/nesting-through-a-child-session.md) and corrected [the earlier one](/experiments/workflow-agents-cannot-start-helpers.md), whose finding is only that an agent of a workflow has no helper tool.
* **Update**: [Code Mode](/experiments/code-mode-reaches-workflow-agents.md) now records that a headless session never has it, and that a terminal session gets it from the user's settings alone.
* **Creation**: Added seven experiments on workflows, Code Mode, the cap on agents at once, the agents' cache lifetime, agent types and context growth, starting with [nesting](/experiments/workflow-agents-cannot-start-helpers.md).
* **Creation**: Added two more on [long commands](/experiments/long-command-in-code-mode.md) and [messaging tools](/experiments/deny-messaging-tools-for-a-run.md).
* **Creation**: Added the playbooks [what crucible uses](/playbooks/what-crucible-uses.md) and [how to use this bundle](/playbooks/how-to-use-this-bundle.md).

## 2026-11-19
* **Initialization**: Built from the Claude Code documentation as of release 2.1.328: 205 pages read by 49 readers into about 1,630 concepts, plus digests of the release notes from 2.1.101 to 2.1.328 in three ranges. See [the pin](/release/pin.md).
* **Method**: The documentation's own index gave the folders. Pages were grouped by section, each group read in full by one reader (Sonnet 5.5) that wrote concepts with exact names, defaults, limits and release numbers, in its own words. Reference sections were read closely; administration, gateways, error lists and app pages as a survey. Every page has at least one concept; names that occur only in release notes are listed in each digest.
