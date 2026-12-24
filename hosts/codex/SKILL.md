---
name: crucible
description: "Hand over a task that deserves deep, thorough work, of any kind and size: research, a decision, a proof, a build, an audit. A team shaped for that task does it, every result is checked by someone who did not make it, and you get one direct answer. You see the approach and its cost first; you can stop at any time and go on later. Use only when the user asks for crucible by name."
---

# crucible, in Codex

The front desk is described once, in `{{CRUCIBLE_DIR}}/SKILL.md`. Read that file now and follow it, with the differences below. It needs `node` 18 or later and `python3`.

`cr` stands for `python3 {{CRUCIBLE_DIR}}/scripts/crucible_run.py`. The request is what the user asked crucible to do. Before anything else run `cr desk`: it prints what SKILL.md shows at its top, and this installation's own additions.

| SKILL.md says | here |
|---|---|
| `--session …` | leave it out |
| `cr launch <folder> --plan` | add `--profile session --code-mode yes` the first time: every agent then runs on your Codex default model. (The user can map the role names to models in `~/.crucible/providers.json`, see README.md there; then `--profile balanced`.) |
| call Workflow with `scriptPath` and `args` | `node {{CRUCIBLE_DIR}}/runner/crucible-runner.mjs --args <folder>/.launches/args.json --engine <folder>/crucible-engine.js --provider codex --jobs 4 --detach`, from the working directory |
| end your turn, the result comes as a notification | `node {{CRUCIBLE_DIR}}/runner/crucible-runner.mjs --status <folder>` every minute or two while a plan is made, until `finished` is true. A long run does not need this conversation: say it runs in the background and that the user can ask how far it is |
| `cr save <output file> <folder>` | `cr save <folder>/.runner/output.json <folder> --transcript <folder>/.runner` |
| AskUserQuestion | ask in plain text and wait for the answer |
| the cost in percent of a week | "about N agent sessions; I stop and wrap up at M". Above 50 sessions say that it can take hours and a large share of a subscription's limit. `--agents N` sets a ceiling |
| TaskStop | `node {{CRUCIBLE_DIR}}/runner/crucible-runner.mjs --stop <folder>` |
| CronCreate after a pause | tell the user when to say "go on"; then `--resume` |

If the runner is neither running nor finished, read the last lines `--status` prints and `<folder>/.runner/runner.log`.

What Claude Code adds and Codex does not have: the guard that refuses a file which is closed to an agent, the measuring of the week, and helper sessions. The rules are the same; here agents are told them and a checker looks at the changed files afterwards.

`--review`: `references/upkeep.md` there, with two differences. Instead of the Workflow call, write its `args` to `<pack>/launch.json` and start the runner with `--args <pack>/launch.json --engine {{CRUCIBLE_DIR}}/engine/crucible-evolve.js --provider codex --detach`; then `cr evolve-save <pack>/.runner/output.json <pack>`. And `cr probe-check <pack> --provider codex`.
