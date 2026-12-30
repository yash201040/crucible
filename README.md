# crucible

You type `/crucible <task>`. It works out how that task should be organised, shows you the approach and what it will cost, and waits for your yes. Then a team shaped for the task does it: one agent for something small, several teams with teams inside them for something very large. Whoever makes something never checks it, whoever plans a part never does it, and code, not an agent, decides when something is settled. You get one direct answer. You can stop at any time and go on later.

It takes any work that deserves it: judging a company, a question about a medicine, a proof, an experiment, what is true among posts that contradict each other, a build, the mistakes in something large. For a quick question it is the wrong tool.

## Before your first run: what it costs

A run starts many agent sessions on your subscription or API account. You see its price before the work starts. Roughly, as a share of one week of the $200 plan, from a terminal session:

| The task | Agents | Share of a week |
|---|---|---|
| A narrow question with a checkable answer | 2 to 4 | under 0.2% |
| One piece of work that fits one session, from easy to hard | 7 to 15 | 0.4 to 4% |
| Five or six parts, up to two of them hard | 60 to 80 | 8 to 15% |
| Ten parts, a third of them hard, at `deep` | about 130 | 27% |
| Four teams of five, half of it hard, at `deep` | about 310 | 70% |

These are the engine's own estimates, from what 775 agents of earlier runs used, by role and by how hard their part was. Every run is measured, and the next estimate learns from it. They are for work with a lot to go through. A task with only a few pages or files costs far less, however tricky it is, and is shown at its own price. The two large runs so far (280 and 302 agents) come to about 64% and 88% of such a week.

What keeps this in hand:
- **You approve the approach first**, with its price and a rough time, and can change it, ask for less or cancel. A changed plan is priced again. Where the work goes in stages, the price holds the later ones as far as they can be foreseen.
- **Every run has a ceiling**: the estimate plus some room, or your own `--budget 5%`. Everything the run starts counts, also the sessions its parts start themselves to try out a prompt, a skill or an agent. Those are priced and shown separately, because they can cost more than all the agents: in the run of 27 December 2026 they drew two and a half times as much. (Under a ceiling given as a number of agents, what they draw beyond the plan counts as that many agents.) At the ceiling it starts nothing new, writes the best answer the finished work supports, and can be continued later.
- **You can stop it at any time** and lose nothing that is finished.
- **`--budget rest`** is for the opposite case, a week that ends with most of it unused: everything that is left is room for the task. It is room and not a target: a small task stays small. And it ends with that week: a run that is still at work at the reset writes its answer and does not go on into the new one.

Start with a small question at `--depth quick` to see a run on your account. On a smaller plan put `"week_factor"` into `~/.crucible/local/local.json` (about 4 for a quarter of the allowance), so that the percentages are yours.

## What the agents may do

They work unattended and can run commands and write files in the folder you start from: under Claude Code in your session's own permission mode, under the standalone runner with prompts off (`claude`) or in the `workspace-write` sandbox with network access (Codex). Run crucible in a project you would let an agent work in alone, and not in a folder that holds secrets. Agents are told that nothing leaves the machine (no push, post, message or order) unless you asked for it. That is a rule they are given, not a lock.

## Status

Version 6.3, December 2026.

- **Tested without a model:** 650 checks of the engine with scripted agents, 400 random organisations per run of the suite that must break none of its rules, 181 tests of the scripts and 35 of the office. Five reviewers who had not seen the work found 60 faults before the releases of v6 and v6.3; each has a test now.
- **Tested live, in small:** seventeen tasks with a known answer or one that can be checked line by line, among them a broken tool, a training reward that an agent can game, papers and posts that contradict each other, an insurance claim from a folder of bills, a business question whose obvious advice is wrong, a health question, a question each from biology and the stock market, a production line whose owner is sure of the wrong cause, a prompt settled by trying two wordings on real notes, and a booklet made by teams inside a team whose writers may not read each other's papers. They took 3 to 71 agents, one to 84 minutes and at most about 1.5% of a normal week each, and every answer was right. They also showed faults that the tests had not; `CHANGELOG.md` lists them, and the tests know them now.
- **Large runs:** the first on v6 (v6.1, 27 to 30 December 2026: 175 agents, 62 hours at work) delivered 16 of 19 parts that held up under review, but took twice the longest time it had shown. Its parts had waited for things they did not need, and tried things out one at a time. v6.3 mends that. It has been tried in small only: the next large run has to show it.
- **Codex:** written from the documented flags of its CLI and tested against a stand-in. It has not run against the real Codex yet. Expect to fix a detail, and please report it.

## Install

You need `node` 18, `python3` 3.9 and `git`, or later. There are no packages to install.

**Claude Code** (a version with the Workflow tool; tested on 2.1.358):

```bash
git clone https://github.com/yash201040/crucible ~/.claude/skills/crucible
python3 ~/.claude/skills/crucible/scripts/crucible_run.py install
```

Start a new session and type `/crucible <task>`. The folder is a skill and a plugin in one: the plugin part is the office (below) and is loaded with the session. For unattended work use auto mode, or allow Bash, Write and Edit.

**Codex:**

```bash
git clone https://github.com/yash201040/crucible ~/.crucible/framework
python3 ~/.crucible/framework/scripts/crucible_run.py install --host codex
```

Then ask for crucible by name ("use crucible to …"). Each agent is one `codex exec` session on your login, all on your Codex default model. To give hard parts a stronger model, say in `~/.crucible/providers.json` which of your models stands for Sonnet and which for Opus, and ask for the `balanced` profile. Opus has to be the stronger one: the engine never lets a weaker model check a stronger one, and goes by these names.

```json
{ "codex": { "model": "<default model id>", "models": { "sonnet": "<medium>", "opus": "<large>" }, "network": true } }
```

**To update:** `git pull` in the folder you cloned. For Codex run the `install` command again as well, because Codex reads a copy of the front desk.

**A plain terminal, without either:** `scripts/crucible_run.py new` and `launch` prepare a run, `runner/crucible-runner.mjs` carries it out with `--provider codex` or `claude`, and `save` takes in the result. `hosts/codex/SKILL.md` shows the commands.

## Use

| You type | What happens |
|---|---|
| `/crucible <task>` | Approach and price, your yes, the work, the answer |
| `--go` | Without the approval step |
| `--budget 5%`, `--budget 40`, `--budget rest` | A ceiling as a share of a week, in agents, or whatever is left of the week |
| `--depth quick\|standard\|deep\|max` | How thorough; chosen for you if you say nothing |
| `--profile balanced\|thorough\|economy\|session\|mixed` | Which models fill the roles: `balanced`, and `thorough` at `deep` and `max`, if you say nothing. `economy` takes about a third less for an easy part, a quarter less for a moderate one and a tenth less for a hard one |
| `/crucible --stop` | Wrap up now with the best answer the finished work supports |
| `/crucible --continue <handoff or folder>` | Go on with a stopped or wrapped-up run |
| `/crucible --review [<run> ...]` | Improve the framework from its own runs |
| `/crucible --improve [repo]` | A round of improvements on a product from its recorded feedback (`RSI.md`) |
| `/crucible --calibrate` | Check which models can fill the roles |

You can also just say it: "how far is it", "stop", "one more thing: …", "use what is left of my week". A run lives in `<project>/.crucible/runs/<time>-<name>/`: `answer.md` is for you, `crucible-handoff.md` is how to go on, the rest is the record. `crucible_run.py tree <folder>` shows how it was organised.

## How a run is organised

**The shape comes from the task.** A planner reads your own words and designs the organisation; code and a second agent look for what is wrong with it before you see it. There is no list of departments or job titles. An example, as the front desk gets it:

```
- facts: Five years of figures rebuilt from the filings (essential)
- against: The case against, with its own search (needs facts; kept apart from for)
- for: The case for: products, market, management (needs facts; kept apart from against)
- value: What a share is worth (independent estimates; 3 agents who do not see each other; essential; needs facts)
```

**One maker with one checker is the default.** Studies and our own runs say the same: a team does worse than one agent on what one agent can hold. Every step above that carries its reason in the plan, and there are four: too big for one session, independent parts, eyes that must not influence each other, or something that is not known yet. The steps:
- parts side by side, in the order in which they need each other. What the others need before they can start is a small part of its own, so that nobody waits for a long one;
- *seats*: two or three agents on one part who do not see each other, each with its own method, source or slice. For finding, settling a question and estimating only, never as several makers of the same thing;
- a *team*: parts that need each other's context, with a lead who plans them and a joiner who puts their results together. At `deep` a team can hold teams;
- a later *stage*, planned from the results of the first.

**The shape changes while it runs.** The lead of a team plans it when its turn comes, from what is known by then. A part that turns out to be several agents' work becomes a team, and a team that turns out to be one agent's work becomes a part. Parts that cannot be separated are merged. After a result that was named as decisive, one look at the plan may change what has not started; only the parts that need this result wait for it. Whoever adds a part later sees what the whole plan had agreed on, and writes into the new part's task what concerns it. At the end one agent asks what is missing.

**How a part is settled.** An agent that will not do the work writes the list of checks first. The list is about a page long. It says what a right answer must withstand, never which one it is, and leaves the method to the maker; what this agent came across on the way goes to the checker alone, as a second view. A maker works, and a checker tries its result without seeing the reasoning or who made it. Only a wrong behaviour or a failed check on the list sends it back, twice at most. Then a referee rules, one repair is tried, and only if that fails do further attempts start. What survives is attacked once more by reviewers with different questions. If that leads to a repair, the repair mends the smaller points as well, and someone else checks it. The answer is checked as well: whoever puts one together from several parts has it held against the record and your words by someone else, and where the whole task is one part, its maker writes the answer and the checkers read it with the rest. What stands only in a maker's own notes counts as checked by nobody.

**Who knows what.** A part gets the results it needs, your words, and nothing about what others expect. It can leave a note for the parts next to it, for the teams above it, and along the lines the plan opened; the engine and the office deliver it, and the receiver answers it on its evidence. Everything else is closed: a checker does not see the maker's reasoning, a maker gets what was found and not the report with the verdict, and units that were set apart see nothing of each other. Where your own words would steer a part (your guess, the answer you hope for), the plan can keep them from it, and the office takes them out of what the host itself sends to that part. Two parts that would change the same file never run at the same time, and parts that change different files of one project side by side know of each other: what they see there may be half finished.

## The office

A workflow script starts agents, but cannot see what they do. The office (`hooks/register.js`, a hooks module of the plugin) can. For the agents of a run, and for nobody else in your session, it
- keeps the register: who works for which part, and what came of it;
- refuses to open what is closed to that seat, to change a file its part has not registered, to end processes by a name that others on the machine use too, and to delete by a pattern right in the temporary folder that everybody shares;
- sends the sessions that agents start themselves to try something out through the run's pool (below);
- delivers notes to agents that are already working: a note to a team reaches everyone at work in it, an answer whoever asked;
- tells an agent when its session gets long, before the host cuts it short;
- measures what the run draws of your week, so that the ceiling is held by what was used and not by what was expected.

It is a guard against mistakes, not against intent: of a shell command it understands the plain forms. The engine works without it, in Codex for example. Then the agents are only told most of these rules, and a checker looks at the changed files afterwards.

## Limits, pauses and going on

What a run has finished is never done twice. Every launch hands the results of earlier ones back to the engine, so a stop, a crash, a closed laptop, a usage limit or another session next week cost only the agents that were in the middle of something. On a usage limit the run pauses, and the front desk sets itself a reminder for the reset. Results fetched from outside are kept for the run and fetched again with `--refresh-data`.

## Settings of the host that matter

Two settings of Claude Code matter more to a long run than anything in crucible's prompts. They are read when a session starts, so crucible can only report them. `bin/crucible-claude` starts a session with them.

| Setting | Default | What the first large run showed | `crucible-claude` sets |
|---|---|---|---|
| `CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS`: agents at once | 16, or CPUs minus two if that is less | six agents at once for 78% of 31 hours | 64 |
| `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL`: how long an agent's context stays cached | 5 minutes | 318 commands took longer, and the agent paid for its context again: 57% of all that was written to the cache | 1 hour |

Link `bin/crucible-claude` into a folder on your path, or put both into the `env` block of `~/.claude/settings.json`, which also covers apps. Take a lower number of agents if your machine struggles when many of them run builds.

**From a script** (`claude -p "/crucible --go …"`): such a session ends ten minutes after its last turn and stops a run that is still at work. `crucible-claude -p` waits for it (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`). A run that was stopped goes on where it was, in any session: `/crucible --continue <folder>`.

**Code Mode**, in which an agent writes one script for many tool calls, reaches the agents of a run when the session that starts the run has it. `crucible-claude` turns it on, in a terminal and with `-p` (where Claude Code 2.1.358 takes it only from `--settings`, so the launcher passes it there). Helper sessions have it whenever your own settings turn it on. An app would have to pass it itself, and Claude Code refuses it to apps it does not know, such as T3 Code 0.1.17: there, start the run from a terminal if you want it. crucible does not depend on it: on five small tasks it changed nothing, and in a run of eight agents they made six times as many tool calls for the same share of a week. The office holds inside such scripts as well, and every run records whether it was on.

## Helpers

Claude Code gives the agents of a run no tool to start agents. A maker with a very large body of files to read, a wide search or a long build can hand that to a helper: a session of its own, started by `scripts/crucible_helper.py`, which can start another below it. The script counts helpers against the run's ceiling, lets four work at once per level, records each with its cost, and ends each when its owner finishes, its time is up, or the run stops. Only makers may use them, and what a helper brings back is material to be checked. `--no-helpers` switches them off. Under Codex there are none.

## Trial sessions

Whoever makes a prompt, a skill or an agent has to try it on a model, and starts sessions of its own for that. They go through one pool: `<run>/bin/claude` takes the place of `claude`, waits until this machine has a place free and then becomes the session itself, so that input, output, signals and exit code are its own. A second process beside it keeps the place, ends the session when the run is stopped, and writes down what it drew. A time limit around such a call counts the wait for a place too. All parts draw their places from the same pool (one for each core, 4 to 12; a session that builds or runs test suites takes four), so nobody rations them in advance, and what can run side by side does. The number of places depends on the machine and never on the budget: using the week up faster is no reason to wait. `--trial-places N` sets another number. Sessions of other tools, those inside a container, and those a script starts past the pool are not counted.

## How it improves itself

- `expectation.md` is the standard: the owner's own lines on what crucible is for. Only the owner edits it. If you fork crucible, write your own.
- A run ends with one agent's notes on what the framework did badly; a run of a single part that went well skips them. Nothing changes during or after a run.
- `/crucible --review` reads the runs you name, or all runs on the current version, the way a person would after a long run (`references/run-audit.md`), with figures computed by code and with what you said after the result. It applies at most five changes, each with evidence a second agent has confirmed, tests, one commit, and one number it should move (`references/expectations.json`). Later reviews measure that number, and a change that did not move it is reworked or taken back. A changed prompt is also tried on small cases with known answers, before and after.
- `PROTECTED.md` lists what a review may never change by itself. Such findings go to `PROPOSALS.md` for you.
- `knowledge/claude-code/` holds about 1,680 notes on what the host can do, so that a review looks there before it invents something. `python3 scripts/crucible_okf.py refresh` says what changed since.

## Your own additions

The framework names no data tool and knows nothing about your setup. What is yours goes into `~/.crucible/local/`:
- `front-desk.md`: extra rules in plain words, shown to the front desk at the start of every run ("when the request contains `/mytool`, pass …");
- `local.json`, all optional: `paid_ledger` (a JSONL of paid calls), `fetch_cache` (a folder), `flags` (what a flag of your own adds to a run: `{"/mytool": {"dataTool": "…", "dataRules": "<file>"}}`), `args` (what every run gets, such as `hostNote`: a line about this machine that every agent should know) and `week_factor`.

`routing.json` says which model and effort fills each role, per profile. Every agent runs on one of four settings, Sonnet at low or medium effort or Opus at medium or high (only the profile `session` keeps your session's own model). In a normal run, profile `balanced`:

| How hard the part is | Makes it | Checks it | Reviews it |
|---|---|---|---|
| trivial | Sonnet, low | Sonnet, medium | nobody |
| easy | Sonnet, medium | Opus, medium | Opus, medium |
| moderate | Opus, medium | Opus, medium | Opus, high, and Opus, medium |
| hard, frontier | Opus, high | Opus, high | Opus, high (several) |

The plan, the rulings and the answer are made on Opus at high effort. A part that builds on two or more others is made like a moderate one at least. Where two rounds do not settle a part, the next attempt is made on the next stronger setting of the table; hard parts are at the top already. In `deep` and `max` runs moderate parts are checked and reviewed by Opus at high effort. The figures behind the table are in `references/orchestration-research.md` ("Which setting does what"). `scripts/crucible_agent.py` can run a single agent on any OpenRouter model (profile `mixed`, for a checker from another family); where its key is goes into `~/.crucible/providers.json`, never into this folder.

## What is where

```
SKILL.md                 the front desk for Claude Code; hosts/codex/SKILL.md for Codex
engine/                  the run engine and the self-review, as workflow scripts
hooks/, .claude-plugin/  the office, and the manifest that makes this folder a plugin
scripts/                 preparing, launching, saving and continuing runs; review pack; helpers; single agents
runner/                  runs the same scripts outside Claude Code
references/              organisation patterns, checks field by field, audit questions, the studies behind the design
knowledge/claude-code/   what the host can do; experiments; what crucible uses of it and why
calibration/             small cases with known answers, for models and for the engine's prompts
tests/                   the suite
routing.json             models and effort per role
CHANGELOG.md             every change and its reason
```

## Tests

`node tests/run.mjs` runs everything that needs no model, side by side, in about half a minute (`--engine` for the engine alone, about a second). The office has its own: `claude plugin validate .` and `claude plugin test`.

This repository is the working copy, and it is public: nothing about a problem, a client or a machine belongs in a commit. Install the guard once per clone with `ln -sf ../../bin/git-pre-commit .git/hooks/pre-commit`. Nothing here pushes by itself.

## Licence

MIT, see `LICENSE`.
