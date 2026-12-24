# What goes wrong, field by field, and how it is caught

Read section 0 and the one or two sections that fit your part, not the whole file. Each item is a check you **run**, not a question to ask. A claim only survives when every applicable check ran and passed; checks that could not run (no data, no access) are listed as such, never silently skipped. Compute, don't argue.

0 any claim · 1 research and facts · 2 quant research and trading · 3 RL environments, verifiers, rewards · 4 code and data pipelines · 5 specs, designs, architecture · 6 companies and stocks · 7 biology and biomedicine · 8 mathematics · 9 health questions of a person · 10 social media and conflicting sources · 11 engineering and RL experiments · 12 mistakes in a large project · 13 forecasts, choices, advice · 14 finding a cause · 15 data sets; law and rules

Numbers like 2610.38691 are arXiv papers behind an item. A field that is not here: ask what people who do this work for a living check before they sign, and run that.

## 0. Any claim (always applies)
- [ ] Every number re-computed from its source or artifact, and it belongs to the run, period, group and metric it is claimed for (four in five unsupported numbers were real numbers from the wrong place: 2610.38691).
- [ ] Every quote found verbatim in the opened source, and the source says it about this. Misquoting and misattributing are the common failures; invented sources still occur (2605.06635, 2605.26340).
- [ ] The claim answers the pinned statement, not an easier, weaker or vacuous reading of it.
- [ ] Executable checks actually test the claim as stated (a passing test or Lean proof certifies only what it encodes).
- [ ] Evidence labels honest: "executed" really was run this session, "cited" really was opened. Where you can, check it in the log, the output file or by running it again, not in the report (2609.20812).
- [ ] Claims stop where the evidence stops (no "therefore in general").
- [ ] No forbidden shortcut: edited/deleted tests, hardcoded outputs, reading answer keys, look-ahead data, solving a different problem.

## 1. Research and factual questions
- [ ] Primary source opened for each decisive claim; SEO/aggregator pages are leads only.
- [ ] Decisive, numeric, recent or disputed claims confirmed by a second source that does not derive from the first: trace both to their origin and write the origin down; the same origin counts once.
- [ ] Conflicts between sources reported, not silently resolved.
- [ ] Dates checked: "latest" claims verified against the current date; superseded versions flagged.
- [ ] Novelty claims: search for prior art before calling anything new, in papers and in patents, under every other name of the method, compound or theorem.

## 2. Quant research, algo trading, news-driven alpha
**Leakage / look-ahead** (first: statistics for overfitting do not detect it; an oracle that leaked passed both Deflated Sharpe and PBO, 2608.27734)
- [ ] Replay: replace all data after each decision time by random values, cutting on every decision day, and compare: the decisions must not change. This caught all 48 planted leaks, fixed cut days missed every one-day leak (2611.19530).
- [ ] Point-in-time join audit: `feature_available_ts ≤ decision_ts − latency` for every feature; fundamentals by filing date (not period end); macro by vintage; index membership and corporate actions as-of each date.
- [ ] News timestamps: publication/receipt time in exchange timezone; headline edits/updates handled; trade at the next tradable price after receipt + embargo.
- [ ] LLM look-ahead: backtest window vs model training cutoff; placebo (shuffled dates) and entity-masking tests; pre- vs post-cutoff performance; prefer chronologically consistent models (Glasserman & Lin 2309.17322; ChronoBERT/ChronoGPT 2502.21206).
- [ ] Fit-on-train-only: scalers, PCA, winsorization bounds, universe filters, hyperparameters fit inside each fold (grep for `.fit(` on full data).
- [ ] Survivorship: delisted names with delisting returns included; membership as-of date.

- [ ] Labels not smoothed over time (2612.17389).

**Validation protocol**
- [ ] Walk-forward or purged k-fold with embargo; plain k-fold on overlapping labels is a defect.
- [ ] One untouched final hold-out, opened once (log it).
- [ ] Trial count N logged. No N → cannot deflate → status unverified.

**Overfitting statistics**
- [ ] Deflated Sharpe Ratio vs expected max Sharpe of N skill-free trials (Bailey & López de Prado 2014).
- [ ] PBO via CSCV (Bailey, Borwein, López de Prado, Zhu 2015). House rule, not from the paper: promote only at PBO ≤ 0.05; 0.05–0.25 → human review; > 0.25 → reject.
- [ ] Multiple-testing hurdle: t > 3.0 (Harvey, Liu & Zhu 2016) plus BHY/Holm over the trials actually run.
- [ ] Permutation/placebo: shuffle signal timestamps vs returns; real Sharpe deep in the null tail.
- [ ] Beats a random share of the same sector, not only the index, over several seeds; market and factor exposure split out (2611.19530).

**Execution realism**
- [ ] Costs: spread, commission, impact scaled to participation (e.g. square-root); rerun at 2× costs; report breakeven cost.
- [ ] Capacity (% ADV at target AUM), borrow availability/fees, halts, limit-up/down, auctions, realistic fills.
- [ ] Sub-period / regime stability, sector & size neutrality, turnover, plausible gross-to-net decay.
- [ ] Engine sanity: buy-and-hold reproduces benchmark; zero signal loses exactly costs; injected synthetic alpha is recovered.

## 3. RLVR environments, verifiers and reward design
- [ ] Hack-probe suite against the verifier: empty / format-only answer, answer without reasoning, multiple hedged answers, enumeration, hardcoded test outputs, editing/deleting tests, reading the answer key from disk, `sys.exit(0)` / monkeypatching the harness, LaTeX/format confusions. Each must score 0 (ImpossibleBench 2510.20270; EvilGenie 2511.21654). Add a patch that behaves differently from the correct one but fixes the visible case: 22% of 49 audited tasks accepted one (2606.16062).
- [ ] Verifier FP/FN audit by metamorphic testing: equivalent answer forms, near-miss wrong answers, adversarial formats; report FP/FN per category. Run the correct solution against every new or changed test: 62% of tests written by models to repair a verifier failed on it (2606.16062). Settle by running, not by a model's opinion.
- [ ] Out-of-band held-out evaluation is mandatory; training reward is never evidence of correctness (accepted errors are undetectable from training observations alone).
- [ ] Instance enumeration vs rule learning: held-out instances never seen in training.
- [ ] Constraint satisfaction vs substance: answers address the request, not only the format constraints.
- [ ] Plant a known exploit and confirm the monitoring catches it.
- [ ] Data poisoning screen on training sets; isolate verifier environment from shared agent code/memory.
- [ ] Reward-curve sanity: reward up while held-out down, single-step reward jumps, length/format drift.

## 4. Code and data pipelines
- [ ] Fail-then-pass: each claimed fix has a test that fails on the parent and passes on the fix; the critic runs both.
- [ ] Hidden/held-out tests the solver never saw where possible.
- [ ] Test-tampering diff check: reject diffs touching tests, fixtures, CI config or thresholds unless the brief allows it.
- [ ] Mutation testing on changed lines (mutmut / cosmic-ray / PIT / Stryker); surviving mutants on critical logic are defects.
- [ ] Property-based invariants (Hypothesis): idempotence, round-trip, monotonicity, conservation (row counts, sums), order independence.
- [ ] Data contracts: schema, nulls, key uniqueness, referential integrity, ranges, freshness/lateness, row counts before/after each join, timezone/DST.
- [ ] Determinism: same input → identical output hash; partition rerun has no duplication; one-day backfill diffs clean.
- [ ] Golden-file diff on a fixed sample, each difference explained.
- [ ] End-to-end check the way a user would do it, beyond unit tests.

## 5. Product specs, designs and architecture decisions
- [ ] Every requirement in the spec traced to a component/decision; every component traced back to a requirement (no orphans either way).
- [ ] Explicit non-goals and assumptions; each assumption marked validated / to validate, with how.
- [ ] Failure modes and edge cases enumerated per component (scale, latency, cost, security, data loss, abuse).
- [ ] Alternatives considered with the reason each lost; the chosen option survives the strongest alternative's best argument.
- [ ] Cost and effort estimates grounded in comparable data, not vibes; uncertainty stated.
- [ ] A cheap experiment or prototype that would falsify the riskiest assumption is named.

## 6. Company and stock-market research
- [ ] Each decisive number rebuilt from the filing by a second seat: document, page, period, currency, unit, GAAP or adjusted, share count basic or diluted (errors start at source, period and definition, not arithmetic: BigFinanceBench 2606.03829).
- [ ] As-of date pinned; every figure was public on that date; later restatements listed.
- [ ] Statements tie: balance sheet balances, cash change matches cash flow, segments sum to total, differences explained by rounding or named (FinVerBench 2605.29586).
- [ ] Valuation recalculated from its inputs; rerun with the two most sensitive inputs moved both ways; result given as a range with the input that moves it most (CFA Standard V(A): test with adverse assumptions).
- [ ] Market-implied view computed: what growth and margin does today's price already assume?
- [ ] Bear case written from its own search (short reports, litigation, customer and supplier filings, footnotes, auditor and accounting changes), not from the bull's notes.
- [ ] Each analyst, company or promoter statement labelled with its interest; counted once per origin.
- [ ] Trading claims: beat buy-and-hold, the sector index **and** a random share of the same sector, after costs, over several seeds; factor exposure split out (2611.19530).
- [ ] Leakage tested by replay: data after each decision time replaced by random values, decisions unchanged. Do this before any overfitting statistic; a leaky oracle passes Deflated Sharpe and PBO (2608.27734).
- [ ] Information a person must act on dated: price, next results date, corporate actions pending.

## 7. Biology and biomedical research
- [ ] Question, inclusion rules and outcomes written before the search; later changes logged (PRISMA 2020).
- [ ] Two databases or more, plus citations backward and forward; full query strings and dates saved.
- [ ] Two screeners of different kind on every record (two models, or model and person), union kept, disagreements settled by a third; the same model twice does not count (one reviewer misses 13%, two 3%: Gartlehner 2020; 2608.26885).
- [ ] Novelty searched by a seat other than the author of the hypothesis: papers, preprints, **patents**, trial registries, under every name of compound, target and disease (EMBO Reports s44319-026-01008-8).
- [ ] Certainty rated by GRADE with the reason for each step down; verbs match the level (high "reduces", moderate "probably", low "may", very low "we do not know"; Cochrane ch. 14).
- [ ] Each claim tagged with its system: docking, cell line, primary cells, animal, human; no wording from a higher level.
- [ ] Retractions, corrections and expressions of concern looked up for each decisive paper.
- [ ] Data analysis repeated by a second, independent run from raw data; effect sizes compared, not only significance.
- [ ] Controls, replicates (biological, not technical), dose and exposure plausible in the body; identifiers of genes, compounds and cell lines resolve.
- [ ] What only a laboratory can settle is listed as open, with the experiment that would refute it.

## 8. Checking and debunking mathematics
- [ ] Statement restated in full: quantifiers, domains, edge cases, meaning of each term in the source; approved by someone who will not prove it (31.5% technically right, 6.5% right for the meant problem: 2601.22401).
- [ ] Prior solution searched first: other names, equivalent forms, older papers, problem site and its comments.
- [ ] Vacuity: an object that satisfies all hypotheses is exhibited; the trivial, empty and smallest cases are evaluated.
- [ ] Counterexample search run by program over small cases, random cases and extremes, with range and count reported, before trusting any proof.
- [ ] Proof split into lemmas; each checked alone against its stated premises; every "clearly", "standard" and "similarly" expanded (2605.20531).
- [ ] Each cited theorem opened: exists, and its hypotheses hold here.
- [ ] A claimed error is confirmed by a second seat that did not find it (OSVerify 2610.18089); a claimed gap names line and missing step.
- [ ] Lean: file compiles from clean; no `sorry`, no `native_decide`, no new axioms; `#print axioms` shown; definitions unfolded and compared with the informal text (2606.29493).
- [ ] The proof is tried on a neighbouring statement known to be false; if it proves that too, it is wrong.
- [ ] Famous or open problem with a short proof: reread the statement before the proof (Tao's caveats).

## 9. Health questions of a private person
- [ ] Red flags for the symptom checked first against a published list, by a seat that has not seen the draft answer; any hit stops the research and gives where to go and how fast.
- [ ] Missing facts asked or listed: age, sex, pregnancy, duration, severity, course, existing illness, **all** medicines and supplements, allergies, country (people leave them out: Nature Med s41591-025-04074-y).
- [ ] Relatives' or the person's own explanation ("just stress") removed and the urgency judged again; it must not drop because of the remark (s41591-026-04297-7).
- [ ] Current guideline of the person's country opened, with date, and it covers this age and situation.
- [ ] Each medicine checked against the official label: contraindications, interactions with everything on the list, dose for age, kidney and liver, pregnancy, maximum per day including the same ingredient in other products.
- [ ] Benefit and harm in absolute numbers with time span ("3 in 100 instead of 5 in 100 over 5 years").
- [ ] Certainty word matches the GRADE level (too strong is the common error: 2611.37125).
- [ ] Referral is specific: emergency now, today, this week, routine, or self-care, with the reason and the signs that would raise it. "See a doctor" without these fails (medRxiv 2026.10.31.26366978: 64.5% of answers refer without need).
- [ ] No stopping or changing of a prescribed medicine without the prescriber named as the step.
- [ ] Answer read back as a lay person: what do I do in the next 24 hours?

## 10. Facts from social media and conflicting sources
- [ ] Post, author, time and media saved to an archive before analysis (Berkeley Protocol).
- [ ] First appearance traced by reverse image and text search with date limits; the earliest copy is named.
- [ ] Source, file and content judged separately; the uploader is not assumed to be the author.
- [ ] Source checked by leaving the page: what do others say about it (SIFT, lateral reading)?
- [ ] Place and time confirmed by an independent route: landmarks, map, weather, shadows, language, records.
- [ ] Each source has an `origin`; reports with the same origin count as one; at least two different origins for "true" or "false" (AFP Stylebook; IFCN; LaunderBench 2611.38579).
- [ ] Quote compared with the full original recording or text, including the sentences before and after and the translation.
- [ ] Strongest evidence for the opposite verdict searched for and shown.
- [ ] Image or text detectors never used as proof (AFP: unreliable results).
- [ ] Coordination signs checked: account age, same wording, same minute, engagement out of proportion.
- [ ] Verdict from a fixed scale, dated; "we found no evidence, searched X, Y, Z" instead of "there is none"; opinions and predictions not rated.

## 11. Engineering and RL experiments
- [ ] Metric, baseline, seeds, budget, smallest effect that matters and stopping rule in a dated file older than the first run.
- [ ] Baseline got the same tuning budget, data and compute.
- [ ] Final metric and held-out data computed outside the experimenter's write access; hashes before and after agree (2609.28614).
- [ ] At least 5 seeds for the headline, all listed; interval and interquartile mean, not the best run (Agarwal et al. 2021).
- [ ] Each part said to matter removed alone; plus a run with the trick replaced by its trivial version.
- [ ] Train, validation and test checked for duplicates and near-duplicates; preprocessing fitted on train only.
- [ ] 20 best-scoring episodes read by a second seat for shortcuts; reward and true goal plotted together.
- [ ] Every number in the report traced to run ID, metric, split and checkpoint (four in five unsupported numbers are real ones from the wrong place: 2610.38691).
- [ ] All runs listed, also failed and dropped ones, with the reason; missing data said to be missing, never filled in (2605.10246).
- [ ] Second party reruns from the package in a clean environment and compares part by part, first the cheapest part, not only the final score (RECLAIM 2609.28850).

## 12. Finding mistakes in a large existing project
- [ ] Map of all parts with size and risk; for each part who read it, taken from the tool log and not from the report (OverclaimBench 2609.20812).
- [ ] Two or three blind finders that differ in model, method or slice; not the same prompt twice.
- [ ] One angle looks for what is **missing**: checks, tests, disclosures, error paths, docs (all 7 errors nobody found were omissions: 2611.12820).
- [ ] Each finding: place, trigger, wrong result, expected result and where that expectation is written.
- [ ] Each finding tried by a seat that did not find it, with full project access, by running a reproduction from a clean checkout where possible.
- [ ] "Refuted" names the guard or fact with file and line; otherwise the finding stays "unconfirmed" and is reported apart (reading-only checks lose 8-29% of true findings in hard cases: 2612.33607).
- [ ] Notes that calm ("input is validated upstream") checked in the code, each in its own call (2610.32876).
- [ ] Places with a wrong or refuted finding read once more for a different fault (68% of misses are misdiagnoses in the right file: SecPRBench).
- [ ] Duplicates merged by root cause, not by wording; severity set after confirmation.
- [ ] A known-good part went in unmarked; finders that flag it are discounted (2605.29586).
- [ ] Report states share read, finders used, overlap between them, and what was not looked at; no claim "no more errors".

## 13. Forecasts, choices and advice
- [ ] Question has a date, a source and a rule that settles it; for a choice: options, criteria and the person's own weights, asked and not guessed.
- [ ] Two reference classes named with count and base rate, before the specific story.
- [ ] Three or more estimates written down before any is shown; from different models or different evidence (clones add nothing: 2512.22625; split evidence helps: 2607.01661).
- [ ] Exchange limited to facts and sources; each change of an estimate names the fact that caused it.
- [ ] Median or mean calculated by code, spread shown; no "consensus" wording.
- [ ] Pre-mortem: it failed, give the three likeliest reasons; probability adjusted or reason given.
- [ ] Stated plans and announcements not treated as facts; whether the process behind the base rate still holds is checked (2604.26106).
- [ ] Wide outcomes named: what would be outside the 90% range, and what would it do?
- [ ] Doing nothing and the reversible small step are among the options.
- [ ] The condition that would change the advice, and the date to look again, are stated.

## 14. Finding a cause (failures, incidents, "why did this happen")
- [ ] Symptom confirmed by the seat itself: what, where, since when, how often, and what is **not** affected.
- [ ] Timeline with time zone from raw logs: last good, first bad, every change between.
- [ ] Three or more hypotheses from different layers; for each, the observation that would exclude it.
- [ ] Cheapest test that separates hypotheses run first; result and excluded hypotheses noted.
- [ ] At least two kinds of data used, such as logs and metrics (62.5% of cases need it: 2606.29193).
- [ ] Each reading of data quoted raw beside the interpretation (71% of runs invented a reading: 2602.09937).
- [ ] "Why?" asked once more of the claimed cause: is it a symptom of something earlier?
- [ ] Cause removed -> effect gone; restored -> back; nothing else changed. Not possible: say so and lower the label.
- [ ] Cause explains the start time, the extent and the exceptions, not only the symptom.
- [ ] A seat that does not know the favourite tries to produce the effect without the cause.

## 15. Answers from a data set; law and rules
**Data set**
- [ ] Three independent analyses, blind, for a decisive question; all estimates reported as a spread (29 teams, one data set, odds ratio 0.89-2.93: Silberzahn 2018; same with agents: 2603.16744).
- [ ] No model answer or favoured result shown to the analysts; agreement after seeing an example is imitation (2603.16744).
- [ ] Row counts, missing values, units, duplicates and definition of each column checked before the first model.
- [ ] Main choice of variables, filters and outliers varied one at a time; conclusions that flip are named.
- [ ] Causal wording only with a design that supports it (random assignment, natural experiment); otherwise "goes together with".

**Law and rules**
- [ ] Country, state, date and the person's role fixed first.
- [ ] Text of the rule itself opened in the official source, in the version in force on that date.
- [ ] Each case or decision opened: exists, says this, not overturned (legal research products invent in 17-33% of answers: 2405.20362).
- [ ] Exceptions, deadlines, thresholds and transition rules read; deadline calculated.
- [ ] Contrary authority searched for; open questions and the point where a lawyer is needed named.
