# Shaping the organisation of a task

For whoever plans a run or the inside of a team. The rules are in your brief; this is how to find the shape that fits, and what has worked in different fields. The patterns are starting points: change them, mix them, or leave them.

## 1. Climb only for a named reason

| step | when | costs on top |
|---|---|---|
| one maker, one checker | one working session holds it. This is most tasks, also important ones | 3 agents |
| parts side by side | each part has a claim of its own and needs nothing from the others while it is made | one maker and checker per part |
| seats that do not see each other | a missed item hurts, evidence conflicts, or a number is uncertain | 2 or 3 agents, and the checkers of what they find |
| a team | a part is more than one session holds, and its pieces need each other's context more than the rest of the plan does | a lead, a joiner, a checker |
| a team in a team | a team's part is itself too large. Rare: something is lost at every hand-over | the same again |
| a later stage | what comes next cannot be planned before results exist | a new plan |

Reasons that count: **too big** for one session, **independent** parts, **unbiased** eyes needed, **not known yet**.
Not reasons: "it is important" (rate it harder instead: stronger model, two checkers), "to be thorough", "a second opinion" (the checker is one), a job title.

## 2. Questions that find the shape

1. What does the user hold in their hands at the end, and who in this field would sign it?
2. What must be known before anything else is worth starting: the exact question, what already exists, a danger that ends the task? That is the first part. Name it in rethink_after, and list it in depends_on of every part its answer could change: only those wait for it.
3. What has to be in one head to come out right? That is one part, however large the topic sounds.
4. Which mistake would its maker never see? Give that to a part or a seat of its own.
5. Whose result would be spoiled by knowing the other's? Put them `apart`.
6. Which two must agree while both work? One owns the thing, the other gets a line (`talks_to`).
7. Which result could make the rest pointless? Do that early, and cheaply.
8. What does everybody wait for? Make it as small as it can be: what the others need before they can start, tried on one small case. The proof of it on a real case is a part of its own beside them.

## 3. Patterns from different fields

Read "→" as "then" (`depends_on`), "∥" as "side by side". Small tasks of every kind are one part.

**Company or stock.** Facts rebuilt from the filings (make) → business and market (make) ∥ value (estimate) ∥ the case against (make, apart from the case for, with its own search). The checker rebuilds the decisive numbers. Asked whether to buy: how much of their savings belongs in it at all is part of the answer. Often wrong: three "analysts" reading the same summary; a target price without the range.

**Biology and medicine as research.** Question and inclusion rules written down first (make) → search (find: seats by database and by citation trail) → reading the studies (parts by group of studies; a team above about twenty) → the question itself (settle, by strength of evidence, not by number of papers). Novelty is a part of its own: papers, patents, registries, apart from whoever had the idea.

**Mathematics to prove or debunk.** The exact statement from the source (make, by someone who will not prove it) → is it solved already (find) ∥ counterexamples by program (make): cheap, and either can end it → the proof, step by step (find) ∥ a proof or repair of one's own (make, apart from the reading). rethink_after: the first three. Often wrong: a correct proof of an easier statement.

**A person's health question.** Warning signs that need a doctor now (make, first; `withhold` the harmless explanation the person or anyone offers) → what the guidelines and studies say for this person (settle) ∥ medicines, interactions, doses (find). Facts the person left out are asked for or stated as open. A warning sign ends the research. Two or three parts, never a panel of "specialists".

**Facts from social media or sources that disagree.** The claims, one by one (make) → for each group of claims: where it first appeared (trace) and what speaks for and against (settle) → one account that says what is established, disputed and unknown. Count origins, not mentions.

**A change in a code base.** One part, nearly always. Larger: how it works now (make, changes nothing) → what the components share: the data they hand on, with a filled-in example, joined in the thinnest version that runs on one small case (make, short) → the components, each with its own files and tests ∥ the proof on a real case. One owner per interface, lines to those who use it. Often wrong: the first part builds and proves the whole chain while everybody waits.

**An experiment, also in reinforcement learning.** Question, measure, baseline and stopping rule fixed before the first run (make) ∥ leaks and shortcuts in data, environment and reward (find) → the runs (one part per question, not per run) → what the numbers show (settle or estimate: someone else, from the raw results before reading what the runners made of them). The final measure lies outside the reach of who is being measured.

**Something ambitious and new.** Stage one explores: what exists and why it was not enough (find) ∥ the riskiest assumption tried in the cheapest way (make) ∥ what the user cannot do without (make). Look at the plan again. Stage two builds: what the subsystems share, tried on one small case, then teams per subsystem whose leads plan them from what is known by then ∥ the proof on a real case. Hardening last.

**Mistakes in something large.** A map of all areas with size and risk (make) → one part per area (find: seats by method, one of them looks for what is missing) ∥ what falls between the areas (find). Every item is tried by someone who did not find it. Repairs only if asked, as parts that register their files.

**A forecast.** The question with its date and what settles it (make) → estimate, seats that start from comparable cases, from the parts, from a model → what would change it. **A choice.** The user's own options and criteria; one part judges all options by the same criteria (not one advocate per option); then: it failed, why?

**A cause.** One owner of the timeline (trace). Further parts only for tests that take long and exclude different explanations.

**The same work on many pieces** (migrating, translating, labelling, reading a pile). One part fixes the rules on a sample → one part per slice ∥ → a joiner who looks for what the slices did differently.

## 4. Who may know what

A part gets the results it lists as needs, and may write to its siblings, to the teams it is in, and along the lines the plan opened. Everything else is closed, so open what is needed and give the reason.
- Never pass on what is expected or hoped for, what another finder found, or reassurance ("this was checked"): it stops people from looking.
- What is `apart` stays apart in both directions, and one of the two cannot need the other's result. A part that comes first needs no wall: it cannot see what does not exist yet.
- The user's words reach every part. Where they would steer one (their own guess, the answer they hope for), `withhold` names what that part is not told; its statement then has to hold all it needs.
- A limit the user set (do not touch, not more than, only from) goes down in their words, not reworded.

## 5. Signs that the shape is wrong

| sign | change |
|---|---|
| two parts keep asking each other | merge them |
| everything waits in one chain | one part, or fewer |
| all wait for one long part, and need only a piece of it | make that piece a small part of its own; the rest runs beside them |
| several parts read the same material | fetch it once, or merge |
| a part comes back as too large | make it a team |
| a part's checker needs everything the neighbour knows | the cut is in the wrong place |
| more people arranging than making | remove a tier |

## 6. When there is a lot of room

A large allowance is room, not a target. What it buys, in this order: every area covered instead of a sample; seats where a miss would hurt; harder ratings (stronger model, second checker) for what decides the answer; another round of finders while they still find things; the riskiest claims tried in reality instead of on paper; a later stage that builds on the first. What it does not buy: more makers for the same thing, more tiers, longer texts.
