# What the research on agent teams says, and what crucible does with it

Read on 2026-12-01 from the primary sources, after a talk that summarised them ("7 agent orchestration patterns backed by research", CS Dojo, 30 Nov 2026; its article version is "5 agent orchestration patterns backed by research", Google Cloud, 19 Nov 2026). A review that wants to add or remove an orchestration mechanism reads this first, and adds to it what it reads. Figures are the papers' own; "not verified" marks what was not read in the source.

## What was measured

| Question | Source | What it found | Where it stops holding |
| --- | --- | --- | --- |
| Can a model fix its own reasoning? | Huang et al., arXiv 2310.01798 (ICLR 2024) | Without outside feedback, reviewing its own answer made it worse (GPT-4 on GSM8K 95.5 to 89.0 in two rounds). With a signal that the answer is wrong, or a test that was run, it improved. Debate between agents scored below a plain majority vote of the same number of answers (83.0 against 88.2). | Reasoning questions, 2023 models, no tools |
| Does a model favour its own output? | Panickssery et al., arXiv 2404.13076 | Yes, and the more so the better it recognises its own text. | Summaries only; quality was not held equal |
| When does a team beat one agent? | Kim et al., Nature Machine Intelligence 2026 (arXiv 2512.08296) | 260 set-ups. With an orchestrator that verifies: up to 80.8% better on a task of independent parts. Every team form: 39 to 70% worse on a task where each step needs the one before, through "unnecessary decomposition". On average over all tasks: no gain. Agents working side by side with nobody checking let 17.2 times as many errors through as one agent; with a verifying orchestrator 4.4 times. Where one agent already solves about 45% or more, adding agents brought nothing or lost. Tokens: 1.6 to 6.2 times one agent. | The 45% rule is a rule of thumb by the authors' own account |
| Two agents on overlapping code | CooperBench, arXiv 2601.13295 | Two agents, one feature each, in code that overlaps, coordinating by messages: 30% fewer successes than one agent doing both (about half for the strongest models), and worse with three and four agents. Causes: ignoring what the other announced (42%), not doing what was promised (32%), communication (26%). A plan agreed in the first turn halved the merge conflicts. | Peers without an orchestrator or a merge step |
| Sub-agents on coding tasks | Li et al., arXiv 2610.10263 | On single bug fixes, turning sub-agents on lowered the pass rate for two of three agents (Claude Code 83 to 59) and cost 1.4 to 3.3 times the tokens. On long builds it sometimes helped. Failures: writes to shared state (33%, concurrent writes alone 27%), orchestration (29%), missing requirements and contracts at the handoff (9%). It helped where work was complementary, where alternatives were tried and selected, and for independent validation. | One run per cell |
| Many attempts, one winner | AlphaCode, arXiv 2203.07814; Brown et al., arXiv 2407.21787 | With a test that picks the winner, more attempts keep paying (15.9% at one attempt, 56% at 250, on real issues). Without one, choosing by vote or by a scoring model stopped improving within about a hundred attempts. Flawed tests admit wrong winners (11% of one benchmark's problems had flaky tests). | The 56% counts a pass by the hidden tests, which a run does not have |
| Several models, then a vote | Wang et al., arXiv 2406.04692; Li et al., arXiv 2502.00674; Verga et al., arXiv 2404.18796 | Mixing models beat one frontier model on a chat benchmark judged by a model. A later study found several samples of the single best model, merged, beating the mix. A panel of three smaller, different judges agreed with people better than one large judge, on questions with reference answers. | No evidence on plans, code or reasoning |
| Checkers with different jobs | Porter, Votta and Basili 1995 (IEEE TSE 21(6)); ChatEval, arXiv 2308.07201 | Inspectors each looking for one class of fault found about 35% more than inspectors with one general checklist; the checklist was no better than none. Model judges with different roles agreed with people more than one judge, and no more than one judge when all had the same role; more than four roles, or more rounds, did not help. | Replications of the 1995 study are mixed (not verified in full); ChatEval's sample is 80 questions |
| Why agent teams fail | MAST, arXiv 2503.13657 | 1,642 traces: repeated steps 16%, not knowing when to stop 12%, ignoring the task's specification 12%, wrong verification 9%, none or incomplete 8%. Verifiers often check only the surface. | |
| A weaker judge of a stronger model | Khan et al., arXiv 2402.06782; Kenton et al., arXiv 2407.04622 | Debate helps a judge that lacks information the debaters have, and the judge should trust only what a tool confirmed. With no such gap, on maths, code and logic, results are mixed. One persuasive advocate makes a judge worse the more persuasive it is. | |
| Rewriting the task for a worker | Stojanovska et al., arXiv 2611.16526; arXiv 2606.08878 | Orchestrators that rewrite a request for a sub-agent distort it; in the worst case accuracy fell from 0.89 to 0.35. Orchestration prompts written by models passed a check of who knows what 17% of the time on average. | No study compares handing over the words themselves with a rewording; the talk's advice to pass them on unchanged rests on these |

## What crucible takes from it

| Finding | In crucible |
| --- | --- |
| A fresh checker beats self-review; feedback must rest on a check that was run | Every result has an attacker in a fresh session; a finding counts only with its evidence and a failing check; a result survives only if checks were executed. Since v5.6 the merged reply has a checker too. |
| Split only what is independent; a step-by-step chain in one hand | Planner rules 2, 3, 9 and 11: parts are exclusive, sequential work is one part or staged parts, whatever two parts touch has one owner. Since v5.6 a part is told when the part it builds on did not hold. |
| Side-by-side agents with nobody checking multiply errors | No part's result reaches the merge unchecked; the merge itself is checked (v5.6). |
| Rounds of debate add little | Two rounds, then a ruling; further rounds only while what is open shrinks. |
| Checkers with different jobs | The review panel gives every member a different lens; panels of one to four. |
| The judge should not know whose work it is | The origin of a submission is withheld from every checker. |
| A weaker model is a poor judge of a stronger one | The floor: a checker is never below its solver, also against typed overrides (v5.6). |
| A rewording loses part of the request | The user's words go to every agent that works on them, and each item of the success definition quotes them (v5.6). |
| One capable agent often beats a team on a task it can do alone | A narrow question is one part with one checker (three agents). The owner calls crucible only for broad, deep or critical problems. |

## Weighed and left out

| Idea | Why not, and what would change that |
| --- | --- |
| Several attempts from the start, a test picks the winner | The gains need an automatic test; most parts of a research or design problem have none, and the first v5.0 run spent half of its busy agent time on attempts that were discarded. Worth a trial only for parts whose acceptance is a frozen executable test, with cheaper models, and only if a run shows such parts failing their first attempt often. |
| Two or three independent plans, judged blind | No evidence on plans; a second sample of the best model did as well as a mix of models; about three more of the strongest agents per run. A review may test it at depth deep if runs keep showing plans that had to be re-split. |
| A different lens for each attacker in the rounds | The panel already does this after the rounds; gains in the studies are small. A second attacker with another method exists in the mixed routing profile. |
| A model of another maker as one of the checkers | The mechanism exists (a `codex:` or `openrouter:` route for a role). Not a default: unmeasured here. |
| Separate working copies for parts that write code side by side | Concurrent writes were the largest single cause of failure in arXiv 2610.10263. Crucible relies on ownership and on each part writing in its own folder. Read `between_parts` in the digest of the first real build: requests nobody answered and boundary issues say whether that is enough. |
