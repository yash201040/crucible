// What the user is told before a run holds while it runs: the price of the stages to come, the ceiling they typed, the end
// of the week they gave it, how long it takes. And a part that is not to know what they guess does not learn it.
// Called from run.mjs; no model is called. Every check here failed on the engine as it was before the third review.
import fs from 'fs'
import os from 'os'
import path from 'path'
import { run } from './mock.mjs'
import { unit, planOf } from './organisation.mjs'

const clone = x => JSON.parse(JSON.stringify(x))
const claim = (text, more = {}) => ({ status: 'claim', claim: text, assertions: [`${text}: fact one`], provenance: 'computed', evidence: [{ kind: 'executed', detail: 'd', where: 'w' }], acceptance: [], objection_responses: [], avenues: [], confidence: 0.8, ...more })
const holds = { verdict: 'unrefuted', attack_surfaces: ['A1'], objections: [], checks_run: [{ check: 'c', executed: true, independent_method: true, kind: 'ran', result: 'r' }], integrity_ok: true, integrity_violation: '', exhaustion: { accept: false, untried_avenues: [] } }
const fine = [[/^(solver|repair):/, (p, l) => claim(`${l} claim`)], [/^critic2?:/, () => holds], [/^debunk:/, () => ({ core_verdict: 'core_holds', core_argument: 'a', fixable_flaws: [], checks_run: [], confidence: 0.8 })], [/completeness|race-check/, () => ({ task_satisfied: true, reasoning: 'r', new_scopes: [] })]]
const card = p => JSON.parse(/\nCRUCIBLE-SEAT (\{.*\})$/.exec(p)[1])

export async function promises(engine, check) {
  const go = (plan, answers = [], depth = 'standard', extra = {}) => run(engine, 'org', depth, { noReflect: true, ...(plan ? { plan: clone(plan) } : {}), answers: [...answers, ...fine], ...extra })
  const priced = async (plan, depth = 'deep', extra = {}) => (await go(plan, [], depth, { planOnly: true, ...extra })).res

  // ── a part that must not know what the user thinks ──
  { const said = 'My chest hurts when I climb stairs. I am sure it is only stress from work.'
    const asked = { problem: said, context: 'They told their partner it is only stress.' }
    const plan = planOf([unit('signs', { statement: 'Which signs in this account need a doctor today: chest pain on climbing stairs.', difficulty: 'moderate', withhold: 'their own explanation, stress', critical: true }),
      unit('advice', { depends_on: ['signs'], difficulty: 'moderate' }), unit('t', { team: true, difficulty: 'moderate', why: 'w', withhold: 'their own explanation' }), unit('in1', { parent: 't' }), unit('in2', { parent: 't' })],
    { problem_restatement: 'whether it is only stress', success_items: [{ id: 'S1', item: 'the signs are named', owner: 'signs', quote: 'I am sure it is only stress' }] })
    const x = await go(plan, [[/^debunk:signs/, () => ({ core_verdict: 'core_holds', core_argument: 'a', fixable_flaws: ['f'], material_flaws: ['f'], checks_run: [], confidence: 0.8 })]], 'standard', asked)
    const mine = Object.keys(x.prompts).filter(l => /^[a-z-]+2?:(signs|t|in1|in2)(:|$)/.test(l)), theirs = Object.keys(x.prompts).filter(l => /^(contract|solver|critic):advice(:|$)/.test(l))
    check('withhold: nobody who makes, joins, checks or repairs the part sees the user\'s words, their context or the planner\'s reading of them', mine.length >= 12 && ['contract:signs', 'solver:signs:r1', 'critic:signs:r1', 'debunk:signs:1', 'repair:signs', 'repair-check:signs', 'solver:in1:r1', 'join:t:r1'].every(l => mine.includes(l)) && !mine.some(l => /only stress/.test(x.prompts[l])), mine.filter(l => /only stress/.test(x.prompts[l])).join(' ') || mine.join(' '))
    check('withhold: they are told that something is kept from them, and not what', mine.every(l => /is kept from you on purpose/.test(x.prompts[l]) && !/their own explanation/.test(x.prompts[l])), mine.filter(l => !/is kept from you on purpose/.test(x.prompts[l]) || /their own explanation/.test(x.prompts[l])).join(' '))
    check('withhold: the files that hold it are closed to them', mine.every(l => ['request.md', 'problem.md', 'context.md', 'approved-plan.json'].every(f => (card(x.prompts[l]).closed || []).includes(`/tmp/run/${f}`))), mine.filter(l => !(card(x.prompts[l]).closed || []).includes('/tmp/run/request.md')).join(' '))
    check('withhold: every other part has the user\'s words as before', theirs.length >= 3 && theirs.every(l => /only stress/.test(x.prompts[l]) && !/kept from you on purpose/.test(x.prompts[l])), theirs.filter(l => !/only stress/.test(x.prompts[l]) || /kept from you on purpose/.test(x.prompts[l])).join(' '))
    check('withhold: the synthesis has them too', /only stress/.test(x.prompts.synthesizer)) }

  // ── whoever writes the checks does not hand the maker the answer (live on 2026-12-25: four contracts of five held it, one of them all nine faults the maker was to find) ──
  { const wrong = { ...holds, verdict: 'major_issues', objections: [{ id: 'o1', severity: 'major', blocks_acceptance: true, status: 'confirmed', where: 'w', class: 'behaviour', issue: 'wrong', evidence: 'e', failing_check: 'f' }] }
    const x = await go(planOf([unit('a', { difficulty: 'moderate' }), unit('n', { shape: 'find', difficulty: 'moderate', seats: [{ who: 'a', approach: 'x' }, { who: 'b', approach: 'y' }], why: 'w' }), unit('t', { team: true, difficulty: 'moderate', why: 'w' }), unit('t1', { parent: 't' }), unit('t2', { parent: 't' })]),
      [[/^critic:a:r1$/, () => wrong], [/^debunk:a/, () => ({ core_verdict: 'core_holds', core_argument: 'a', fixable_flaws: ['f'], material_flaws: ['f'], checks_run: [], confidence: 0.8 })]])
    const told = Object.keys(x.prompts).filter(l => /SEEN BEFORE any result/.test(x.prompts[l])).sort().join(' ')
    check('first look: what the writer of the checks came across is shown to the first check of that result, and to nobody else', told === 'critic:a:r1 critic:n:r1 critic:t:r1' && ['solver:a:r2', 'critic:a:r2', 'repair:a', 'seat:n:r1:1', 'join:n:r1', 'solver:t1:r1', 'join:t:r1'].every(l => x.calls.includes(l)), `${told} | ${x.calls.join(' ')}`)
    check('first look: the writer is told that nothing the maker reads may give the answer away, and where it goes instead', ['contract:a', 'contract:n', 'contract:t'].every(l => /never which answer it is/.test(x.prompts[l]) && /goes into first_look and nowhere else/.test(x.prompts[l])) && !/known items it has to contain/.test(x.prompts['contract:n']))
    // live on 2026-12-25: a contract had fixed which groups are compared, and only the last reviewers saw that the comparison misled; another asked a data question for 300 lines of checking program
    check('method: the choices on which the outcome hangs stay with the maker, and only what is built gets a program', ['contract:a', 'contract:n', 'contract:t'].every(l => /The method is the maker's too\. Do not settle a choice/.test(x.prompts[l]) && /a finding, a calculation or a text, write no program/.test(x.prompts[l])))
    // live on 2026-12-25: lists of 1,100 to 1,900 words for small questions, and a whole round spent on one row of an annex
    const hard = await go(planOf([unit('a', { difficulty: 'hard' })]), [[/^critic:a:r[12]$/, () => wrong]])
    check('one page: the list of checks has a length that follows the difficulty, and what fails only beside the result sends nothing back', /about 600 words long/.test(x.prompts['contract:a']) && /about 1,200 words long/.test(hard.prompts['contract:a']) && /only in what stands beside the result/.test(x.prompts['critic:a:r1']) && /only in what stands beside the result/.test(hard.prompts['referee:a'] || ''), Object.keys(hard.prompts).join(' '))
    check('blind: a checker makes its own reading before it opens the work, and so does the reviewer who reproduces it', /make it and write it down before you open any artifact/.test(x.prompts['critic:a:r1']) && /from scratch with your own code or sources before you open any artifact/.test(x.prompts['debunk:a:2']))
    // live on 2026-12-25: a repair mended all it was given and ended as flawed, for a sentence it had dropped; nobody had told it that this counts
    check('repair: it is told what its checker holds against it, and how to wait for a command', /counts a loss as a flaw/.test(x.prompts['repair:a']) && /says less than that one/.test(x.prompts['repair-check:a']) && ['solver:a:r1', 'repair:a'].every(l => /with no sleep beside it/.test(x.prompts[l])), Object.keys(x.prompts).join(' '))
    const sole = await go(planOf([unit('a', { difficulty: 'moderate' })]), [[/^contract:/, () => ({ pinned_statement: 'p', acceptance_tests: [], negative_tests: [], forbidden_shortcuts: [], frozen_dir: '', frozen_sha256: '', first_look: ['none'] })]])
    check('first look: with nothing to tell, the checker is told of no second view', !/second view/.test(sole.prompts['critic:a:r1']) && /artifacts\/answer\.md in the folder of the maker's round, about 500 words/.test(sole.prompts['contract:a']), sole.prompts['critic:a:r1'].slice(-1500))
    // live on 2026-12-25: replies of 600 words grew to 820 and 940, because every check asked for more and none for less
    check('reply: maker, checker and the list of checks know its longest length', ['contract:a', 'solver:a:r1', 'critic:a:r1'].every(l => /(at most|more than) 700/.test(sole.prompts[l])), ['contract:a', 'solver:a:r1', 'critic:a:r1'].filter(l => !/(at most|more than) 700/.test(sole.prompts[l])).join(' ')) }

  // ── a part that crucible's own code breaks on (live on 2026-12-24: every search part, on a value the host had copied) ──
  { const plan = planOf([unit('f', { shape: 'find', seats: [{ who: 'a', approach: 'x' }, { who: 'b', approach: 'y' }], why: 'w' }), unit('b'), unit('z', { depends_on: ['f', 'b'] })], { rethink_after: ['f'] })
    const x = await go(plan, [[/^seat:f/, () => ({ rows: 5, summary: 's', not_covered: [] })]])      // no list where the code expects one
    check('broken: the run goes on, and the record says that the fault is crucible\'s own', x.res.results.find(r => r.id === 'f').final === 'failed' && x.res.failedAgents.some(f => f.label === 'the part f' && /own code broke on it: .*iterable/.test(f.why)) && x.calls.includes('solver:z:r1'), JSON.stringify(x.res.failedAgents))
    check('broken: whoever looks at the plan again, or writes the answer, reads why', ['rethink:top', 'synthesizer'].every(l => /own code broke on it/.test(x.prompts[l])), ['rethink:top', 'synthesizer'].map(l => (/errors? \[failed\][^\n]*|\bf \[failed\][\s\S]{0,200}/.exec(x.prompts[l]) || [''])[0]).join(' // ')) }

  // ── a refutation that the appeal rejected is not carried out by the repair (live on 2026-12-24: a page was repaired into the reading just rejected) ──
  { const against = [/^debunk:a:/, () => ({ core_verdict: 'core_refuted', core_argument: 'it is 268', fixable_flaws: ['the count must be 268', 'the title is misspelt', 'a comma'], material_flaws: ['the count must be 268', 'the title is misspelt'], checks_run: [], confidence: 0.8 })]
    const plan = planOf([unit('a', { difficulty: 'easy' }), unit('b')]), appeal = standing => [/^appeal:a/, () => ({ per_refutation: [{ n: 1, verdict: 'DISAGREE_EVIDENCE', basis: 'the register says 21' }], refutation_stands: false, reasoning: 'r', ...(standing ? { flaws_standing: standing } : {}) })]
    const one = await go(plan, [against, appeal([2])]), none = await go(plan, [against, appeal([])]), silent = await go(plan, [against, appeal(null)]), r = x => x.res.results.find(y => y.id === 'a')
    const list = p => (/Flaws found:\n([\s\S]*?)\nOriginal files/.exec(p || '') || ['', ''])[1]
    check('appeal: it is asked about each flaw a refutation names, and only what it found to hold is repaired', /1\. the count must be 268\n2\. the title is misspelt/.test(one.prompts['appeal:a']) && list(one.prompts['repair:a']) === '- the title is misspelt', list(one.prompts['repair:a']) || one.calls.join(' '))
    check('appeal: what it did not confirm stays on record as a doubt, and buys no repair', [none, silent].every(x => !x.calls.includes('repair:a') && r(x).final === 'contested' && r(x).caveats.some(c => /did not confirm it: the count must be 268/.test(c))) && r(one).caveats.some(c => /did not confirm it: the count must be 268/.test(c)), JSON.stringify([r(none).caveats, r(one).caveats])) }

  // ── what only another unit can finish does not send a part back (live on 2026-12-24: two more attempts, a repair and a "flawed" for a file the part may not write) ──
  { const plan = planOf([unit('a', { difficulty: 'moderate' }), unit('b')]), missing = 'the message is not at scopes/b/message.txt: this part may not write there'
    const short = (blocks = true) => [/^solver:a:/, () => claim('the page is done', { status: 'progress', boundary_issues: [{ kind: 'mis_scoped', blocks_correctness: blocks, other_scopes: ['b'], detail: 'b has to place the message' }] })]
    const checker = cls => [/^critic:a:/, () => ({ ...holds, verdict: 'minor_issues', objections: [{ id: 'T5', severity: 'major', blocks_acceptance: false, status: 'confirmed', where: 'w', class: cls, owner: 'b', issue: missing, evidence: 'e', failing_check: 'f' }] })]
    const both = await go(plan, [short(), checker('out_of_part')]), r = both.res.results.find(y => y.id === 'a')
    check('outside: a part that lacks only what another unit must do is accepted when its checker says so too', !both.calls.includes('solver:a:r2') && r.pairOutcome === 'survived' && r.final === 'verified', `${r.pairOutcome} ${r.final} ${both.calls.filter(c => /:a(:|$)/.test(c)).join(' ')}`)
    check('outside: its reviewers are told, so that it does not come back as a flaw', both.prompts['debunk:a:1'].includes(missing) && /no flaw of this result/.test(both.prompts['debunk:a:1']), both.prompts['debunk:a:1'].slice(-900))
    const alone = await Promise.all([go(plan, [short(), checker('evidence')]), go(plan, [short(false), checker('out_of_part')])])
    check('outside: work that its maker calls unfinished goes on as before when only one of the two says so', alone.every(x => x.calls.includes('solver:a:r2')), alone.map(x => x.calls.join(' ')).join(' | '))
    const lint = (await priced(planOf([unit('t', { team: true, difficulty: 'moderate', why: 'w' }), unit('t.a', { parent: 't', owns: ['the page', 'scopes/t/message.txt'] }), unit('t.b', { parent: 't', owns: ['scopes/t.b/notes.md'] }), unit('u')]))).plan.lint
    check('outside: a plan that has a part write into another unit\'s folder is sent back', lint.filter(l => /lies in the folder of/.test(l)).length === 1 && lint.some(l => /^t\.a is to make "scopes\/t\/message\.txt", which lies in the folder of t:/.test(l)), JSON.stringify(lint)) }

  // ── what a joiner put together is corrected by no weaker model than the joiner's (live on 2026-12-24: the cheapest one did it) ──
  { const plan = planOf([unit('n', { shape: 'estimate', seats: [{ who: 'a', approach: 'x' }, { who: 'b', approach: 'y' }], why: 'w' }), unit('b')])
    const wrong = { ...holds, verdict: 'major_issues', objections: [{ id: 'o1', severity: 'major', blocks_acceptance: true, status: 'confirmed', where: 'w', class: 'behaviour', issue: 'wrong', evidence: 'e', failing_check: 'f' }] }
    const m = (await go(plan, [[/^critic:[nb]:r1$/, () => wrong]])).models
    check('models: a joined result is corrected, and checked, by no weaker model than the joiner\'s; a plain part keeps its own', m['join:n:r1'] === 'opus' && m['solver:n:r2'] === 'opus' && m['critic:n:r2'] === 'opus' && m['solver:b:r1'] === 'sonnet' && m['solver:b:r2'] === 'sonnet', ['join:n:r1', 'solver:n:r2', 'critic:n:r2', 'solver:b:r1', 'solver:b:r2'].map(l => `${l} ${m[l]}`).join(', ')) }

  // ── the attempt that repairs knows everything that was found, as any later round does (live on 2026-12-24: it was shown only what blocked) ──
  { const both = { ...holds, verdict: 'major_issues', objections: [{ id: 'o1', severity: 'major', blocks_acceptance: true, status: 'confirmed', where: 'w', class: 'behaviour', issue: 'the total is wrong', evidence: 'e', failing_check: 'f' },
      { id: 'o2', severity: 'major', blocks_acceptance: false, status: 'confirmed', where: 'w', class: 'behaviour', issue: 'the unit of the second table is missing', evidence: 'e', failing_check: 'f' }] }
    const x = await go(planOf([unit('b', { difficulty: 'moderate' }), unit('c')]), [[/^critic:b:r[12]$/, () => both], [/^referee:b/, () => ({ rulings: [{ id: 'o1', ruling: 'upheld', check_executed: true, reason: 'r' }], repairable: true })]])
    const p = x.prompts['solver:b:r3'] || ''
    check('repair: the attempt that repairs is shown every finding that stands, and which of them decide', /Yours: REPAIR/.test(p) && /o1 \(priority P1/.test(p) && /o2 \(priority P2, does not block acceptance\)[^\n]*\n[^\n]*the unit of the second table is missing/.test(p) && /only where the fix is small and certain/.test(p), (/FINDINGS about[\s\S]{0,600}/.exec(p) || [x.calls.join(' ')])[0]) }

  // ── the four settings the owner chose on 28 Dec 2026: an easy part is made on one model and checked on the stronger one ──
  { const x = await go(planOf([unit('a'), unit('m', { difficulty: 'moderate' }), unit('b')])), on = l => `${x.models[l]}@${x.efforts[l]}`
    const got = ['solver:a:r1', 'critic:a:r1', 'debunk:a:1', 'solver:m:r1', 'critic:m:r1', 'debunk:m:1', 'debunk:m:2'].map(on).join(' ')
    check('models: who makes, checks and reviews an easy and a moderate part', got === 'sonnet@medium opus@medium opus@medium opus@medium opus@medium opus@high opus@medium', got) }

  // ── a part that puts others' results together is not made on the lowest setting (live on 2026-12-24: three rounds on the user's file) ──
  { const { economy, balanced } = JSON.parse(fs.readFileSync(new URL('../routing.json', import.meta.url), 'utf8')).profiles
    const plan = planOf([unit('a'), unit('b'), unit('one', { depends_on: ['a'] }), unit('file', { depends_on: ['a', 'b'], writes: ['/repo/plan.md'] })])
    const on = async t => { const x = await go(plan, [], 'standard', { routing: t }); return ['a', 'one', 'file'].map(u => `${x.models[`solver:${u}:r1`]}@${x.efforts[`solver:${u}:r1`]}`).join(' ') }
    const m = await on(economy), n = await on(balanced)
    check('models: whoever puts the results of other parts together is no weaker than the maker of a moderate part', m === 'sonnet@low sonnet@low sonnet@medium' && n === 'sonnet@medium sonnet@medium opus@medium', `${m} | ${n}`)
    // a further attempt goes one step up from the maker that failed, also where that maker was raised (found by a reviewer on 28 Dec 2026: it went down)
    const no = [[/^critic:file/, () => ({ ...holds, verdict: 'major_issues', objections: [{ id: 'o1', severity: 'major', blocks_acceptance: true, status: 'confirmed', where: 'w', class: 'behaviour', issue: 'i', evidence: 'e', failing_check: 'f' }] })], [/^referee:/, () => ({ rulings: [{ id: 'o1', ruling: 'upheld', check_executed: true, reason: 'r' }], repairable: true })]]
    const z = await go(plan, no, 'standard', { routing: balanced }), made = Object.keys(z.models).filter(l => /^solver:file:/.test(l)).sort().map(l => `${z.models[l]}@${z.efforts[l]}`)
    check('models: a further attempt is made one step above the maker that failed', made.length > 2 && made.slice(0, 2).every(x => x === 'opus@medium') && made.slice(2).every(x => x === 'opus@high'), made.join(' ')) }

  // ── found by a review on 28 Dec 2026: who makes a further attempt, who checks what was mended, and what each of them is priced and booked at ──
  { const table = JSON.parse(fs.readFileSync(new URL('../routing.json', import.meta.url), 'utf8')).profiles, { balanced } = table, own = roles => ({ ...balanced, roles: { ...balanced.roles, ...roles } })
    const wrong = { ...holds, verdict: 'major_issues', objections: [{ id: 'o1', severity: 'major', blocks_acceptance: true, status: 'confirmed', where: 'w', class: 'behaviour', issue: 'i', evidence: 'e', failing_check: 'f' }] }
    const upheld = [/^referee:/, () => ({ rulings: [{ id: 'o1', ruling: 'upheld', check_executed: true, reason: 'r' }], repairable: true })], never = [[/^critic2?:a/, () => wrong], upheld], mend = [/^debunk:a/, () => ({ core_verdict: 'core_holds', core_argument: 'a', fixable_flaws: ['f'], material_flaws: ['f'], checks_run: [], confidence: 0.8 })]
    const on = (x, l) => `${x.models[l]}@${x.efforts[l]}`, made = (x, k = 'solver') => Object.keys(x.models).filter(l => l.startsWith(`${k}:a:r`)).sort((p, q) => +p.split(':r')[1] - +q.split(':r')[1]).map(l => on(x, l)), one = (difficulty, more = {}) => planOf([unit('a', { difficulty, ...more }), unit('b')])
    const steps = async (t, ...levels) => { const out = []; for (const d of levels) { const m = made(await go(one(d), never, 'standard', { routing: t, sessionId: 's' })); out.push(`${[...new Set(m.slice(0, 2))]} > ${[...new Set(m.slice(2))]}`) } return out.join(', ') }
    const got = {}; for (const [n, t] of Object.entries(table)) got[n] = await steps(t, 'easy', 'moderate', 'hard')
    const usual = 'sonnet@medium > opus@medium, opus@medium > opus@high, opus@high > opus@high'
    check('models: a further attempt gets the next setting the table really has, never the one that failed while there is a stronger one', JSON.stringify(got) === JSON.stringify({ balanced: usual, thorough: usual, session: '-@medium > -@high, -@medium > -@high, -@high > -@high', economy: 'sonnet@low > sonnet@medium, sonnet@medium > opus@medium, opus@medium > opus@high', mixed: 'sonnet@medium > opus@high, sonnet@medium > opus@high, opus@high > opus@high' }), JSON.stringify(got))
    const down = await steps(own({ solver: { ...balanced.roles.solver, easy: 'fable@high' } }), 'easy')
    check('models: on a table that makes easy parts on a stronger model than moderate ones, no further attempt goes down', down === 'fable@high > fable@high', down)
    const two = { shape: 'estimate', seats: [{ who: 'a', approach: 'x' }, { who: 'b', approach: 'y' }], why: 'w' }, seats = await go(one('easy', two), never), late = made(seats), next = made(await go(one('easy', { ...two, resume_from_round: 1, prior_state: 'p' })))
    check('models: nor below whoever joined the parts, in this session or in an earlier one', on(seats, 'join:a:r1') === 'opus@high' && late.length > 1 && late.every(x => x === 'opus@high') && made(seats, 'critic').every(x => x === 'opus@high') && next.join() === 'opus@high', `${on(seats, 'join:a:r1')} ${late} | ${next}`)
    const fixed = await go(one('moderate'), [mend], 'standard', { routing: own({ repair: 'opus@high' }) })
    check('models: whoever checks a repair is no weaker than whoever made it, on a table that repairs at a higher setting too', on(fixed, 'solver:a:r1') === 'opus@medium' && on(fixed, 'repair:a') === 'opus@high' && on(fixed, 'repair-check:a') === 'opus@high', ['solver:a:r1', 'repair:a', 'repair-check:a'].map(l => on(fixed, l)).join(' '))
    // a copy of the engine that says what it prices before a run and what it books while it runs: role, difficulty, setting, share of a week
    const spots = [['const more = (t, role, k, tn, light, on) => (', "k > 0 && log(['PRICED', role, tn, (r => `${r.model}@${r.effort}`)(on || eff(role, tn)), pctOf(role, tn, light, on).toFixed(5)].join(' ')), "], ["  if (REPLAY.has(id)) {", '']], src = fs.readFileSync(engine, 'utf8'), copy = path.join(os.tmpdir(), `crucible-priced-${process.pid}.js`)
    check('price: the test finds the two places it listens at', spots.every(([s]) => src.split(s).length === 2))
    fs.writeFileSync(copy, src.replace(spots[0][0], () => spots[0].join('')).replace(spots[1][0], () => "  log(['BOOKED', role, on, `${rest.model}@${rest.effort}`, exp.toFixed(5)].join(' '))\n" + spots[1][0]))
    const books = async (plan, answers, routing) => { const x = await run(copy, 'org', 'standard', { noReflect: true, plan, answers: [...answers, ...fine], sessionId: 's', ...(routing ? { routing } : {}) }), all = k => [...new Set(x.logs.filter(l => l.startsWith(`${k} `)).map(l => l.slice(7)))], priced = all('PRICED'); return { booked: all('BOOKED'), off: all('BOOKED').filter(l => !priced.includes(l)) } }
    const third = [[/^critic:a:r[12]$/, () => wrong], upheld, mend], cases = {   // no other part has the difficulty of the one that is looked at
      'a moderate part with a further attempt and a repair': [one('moderate'), third], 'an easy part that puts two others together': [planOf([unit('b', { difficulty: 'trivial' }), unit('c', { difficulty: 'trivial' }), unit('a', { depends_on: ['b', 'c'] })]), third],
      'a part with seats': [one('moderate', { shape: 'find', seats: [{ who: 'a', approach: 'x' }, { who: 'b', approach: 'y' }], why: 'w' }), third], 'a team': [planOf([unit('a', { team: true, difficulty: 'hard', why: 'w' }), unit('p', { parent: 'a' }), unit('q', { parent: 'a', difficulty: 'trivial' })]), third],
      'a table with checkers below their maker': [one('moderate'), third, own({ critic: 'sonnet@low', debunker: 'sonnet@low' })] }
    const off = []; for (const [name, c] of Object.entries(cases)) { const b = await books(...c); if (b.off.length || b.booked.length < 8) off.push(`${name}: ${b.off.join('; ') || `only ${b.booked.length} booked`}`) }
    check('price: every agent was priced, before the run, at the setting and the share it is booked at', !off.length, off.join(' | '))
    const back = await books(planOf([unit('a', { difficulty: 'hard', writes: ['/repo/x'] }), unit('b')]), [[/^critic:a:r/, (p, l) => (/r[12]$/.test(l) ? wrong : { ...wrong, verdict: 'refuted' })], upheld, [/^solver:a/, (p, l) => claim(l, { files_changed: ['/repo/x'] })]])
    check('price: whoever puts files back is booked as the small agent it is', back.booked.some(l => /^repair trivial /.test(l)) && !back.booked.some(l => /^repair hard /.test(l)), back.booked.join('; '))
    fs.unlinkSync(copy) }

  // ── whoever rules is on the strongest setting: the referee, and whoever rules on a refutation ──
  { const all = JSON.parse(fs.readFileSync(new URL('../routing.json', import.meta.url), 'utf8')).profiles, refute = [[/^debunk:/, () => ({ core_verdict: 'core_refuted', core_argument: 'a', fixable_flaws: [], material_flaws: [], checks_run: [], confidence: 0.8 })], [/^appeal:/, () => ({ per_refutation: [{ n: 1, verdict: 'DISAGREE_EVIDENCE', reason: 'r' }], flaws_standing: [] })]], got = []
    for (const [n, t] of Object.entries(all)) { const x = await go(planOf([unit('a'), unit('b', { difficulty: 'moderate' })]), refute, 'standard', { routing: t }); got.push(`${n} ${['a', 'b'].map(u => `${x.models[`appeal:${u}`] || 'session'}@${x.efforts[`appeal:${u}`]}`).join(' ')}`) }
    check('models: a ruling on a refutation comes from the strongest setting, in every profile', got.length === 5 && got.every(g => g === (/^session/.test(g) ? 'session -@high -@high' : `${g.split(' ')[0]} opus@high opus@high`)), got.join(' | ')) }

  // ── work in stages: the price names what is still to be planned ──
  { const one = planOf([unit('look', { shape: 'find', difficulty: 'moderate', why: 'w' }), unit('try')], { horizon: 'multi_layer' })
    const later = [{ what: 'the build, in about six components', parts: 6, difficulty: 'hard' }, { what: 'the proof on a real case', parts: 1, difficulty: 'moderate' }]
    const bare = await priced(one), told = await priced({ ...one, later })
    check('stages: the estimate holds the later stages, and names the share of the first', told.cost.first && Math.abs(told.cost.first.weeklyPct - bare.cost.estimate.weeklyPct) < 0.2 && told.cost.estimate.weeklyPct > 3 * told.cost.first.weeklyPct, JSON.stringify([bare.cost, told.cost]))
    check('stages: a plan that promises later stages and says nothing of them is sent back', bare.plan.lint.some(l => /later says nothing about them/.test(l)) && !told.plan.lint.some(l => /later says nothing/.test(l)), JSON.stringify(bare.plan.lint))
    const single = await priced({ ...one, horizon: 'single_pass', later })
    check('stages: a run of one stage is priced as one', !single.cost.first && !!told.cost.first && single.cost.estimate.weeklyPct < told.cost.first.weeklyPct + 1, JSON.stringify(single.cost)) }

  // ── the ceiling the user typed is the ceiling, helpers included ──
  { const plan = planOf([unit('a', { difficulty: 'hard' }), unit('b', { difficulty: 'hard' }), unit('c', { difficulty: 'hard' })])
    const help = { helpers: { cmd: 'python3 /opt/x/crucible_helper.py' } }
    const typed = await priced(plan, 'standard', { ...help, maxPct: 9 }), own = await priced(plan, 'standard', help), without = await priced(plan, 'standard')
    check('ceiling: a typed share is shown as typed, and the helpers come out of it', typed.cost.ceiling.weeklyPct === 9 && typed.cost.helpers.allowance > 0, JSON.stringify(typed.cost))
    check('ceiling: the plan\'s own ceiling has room for the helpers it promises', own.cost.ceiling.weeklyPct > without.cost.ceiling.weeklyPct, JSON.stringify([own.cost, without.cost])) }

  // ── a price that follows how hard a part is: earlier runs paid thirty times as much for the maker of a hard part as for that of a trivial one ──
  { const of = d => planOf([unit('a', { difficulty: d })], { complexity_tier: 'S' }), tiers = ['trivial', 'easy', 'moderate', 'hard'], shown = []
    for (const d of tiers) shown.push((await priced(of(d))).cost.estimate.weeklyPct)
    check('price: small work is shown as cheap, hard work as dear', shown[0] > 0 && shown[0] < 0.1 && shown.every((x, i) => !i || x > 2 * shown[i - 1]), JSON.stringify(shown))
    const [easy, hard] = [await go(of('easy')), await go(of('hard'))].map(x => x.res.meter.expected / x.calls.length)
    check('price: while a run goes on its agents are counted at the price of their part', hard > 3 * easy, JSON.stringify([easy, hard]))
    // the same work on each of the four settings, in the order of what it was measured to draw (references/orchestration-research.md, 28 December 2026)
    const table = JSON.parse(fs.readFileSync(new URL('../routing.json', import.meta.url), 'utf8')).profiles.balanced, four = ['sonnet@low', 'sonnet@medium', 'opus@medium', 'opus@high'], cost = []
    for (const r of four) { const all = Object.fromEntries([...tiers, 'frontier'].map(d => [d, r])); cost.push((await priced(of('moderate'), 'standard', { routing: { ...table, roles: { ...table.roles, solver: all, critic: all, debunker: all } } })).cost.estimate.weeklyPct) }
    check('price: it follows the model and the effort a part is given', cost.every((x, i) => !i || x > cost[i - 1]) && cost[3] > 2 * cost[0], JSON.stringify(cost))
    // two figures are held fast, so that a slip in the tables shows: parts on the very settings that the stored agents had cost what those drew
    const { thorough } = JSON.parse(fs.readFileSync(new URL('../routing.json', import.meta.url), 'utf8')).profiles, was = [(await priced(of('hard'), 'standard')).cost.estimate.weeklyPct, (await priced(of('moderate'), 'standard', { routing: thorough })).cost.estimate.weeklyPct]
    check('price: a part on the settings of the runs that were measured costs what those drew', was[0] > 4.05 && was[0] < 4.35 && was[1] > 1.6 && was[1] < 1.85, JSON.stringify(was))
    const on = async (r, ...say) => { const same = Object.fromEntries([...tiers, 'frontier'].map(d => [d, r])); return (await go(of('moderate'), say, 'standard', { routing: { ...table, roles: { ...table.roles, solver: same, critic: same, debunker: same } } })).res.meter.expected }
    const [low, high] = [await on('sonnet@low'), await on('opus@high')]
    check('price: a running agent is counted at the setting it runs on', high > 2 * low, JSON.stringify([low, high]))
    // every maker and checker on one setting: then a further attempt costs what a round of the main attempt costs, and the referee
    const until = k => [/^critic:a:r(\d+)$/, (p, l) => (+/r(\d+)$/.exec(l)[1] < k ? { ...holds, verdict: 'major_issues', objections: [{ id: 'o1', severity: 'major', blocks_acceptance: true, status: 'confirmed', where: 'w', class: 'behaviour', issue: 'i', evidence: 'e', failing_check: 'f' }] } : holds)]
    const [once, twice, thrice] = [await on('opus@high', until(1)), await on('opus@high', until(2)), await on('opus@high', until(3))]
    check('price: a further attempt is counted as work on its own part, not on a harder one', thrice - twice > twice - once && thrice - twice < 1.4 * (twice - once), JSON.stringify([once, twice, thrice])) }

  // ── much to think is not much to read (live on 2026-12-24: shown at 4% and four to twelve hours, took 0.33% and 20 minutes) ──
  { const of = (...marks) => planOf(marks.map((light, i) => unit('abc'[i], { difficulty: 'hard', ...(light === undefined ? {} : { light }) }))), many = { host: { max_live: 64 } }
    const [full, few, mixed] = [await priced(of(false, false, false), 'standard', many), await priced(of(true, true, true), 'standard', many), await priced(of(true, true, undefined), 'standard', many)].map(x => x.cost)
    check('price: tricky parts with little to go through are shown cheap and quick', few.estimate.weeklyPct < full.estimate.weeklyPct / 4 && few.minutes[1] < full.minutes[1] / 4 && few.estimate.agents === full.estimate.agents, JSON.stringify([full, few]))
    check('price: one part with a lot to go through is priced as such, whatever the others are', mixed.estimate.weeklyPct > 2 * few.estimate.weeklyPct && mixed.estimate.weeklyPct < full.estimate.weeklyPct / 2 && mixed.minutes[1] > 3 * few.minutes[1], JSON.stringify([mixed, few]))
    check('price: the mark moves what is shown and nothing else: the ceiling stays', JSON.stringify([few.ceiling, mixed.ceiling]) === JSON.stringify([full.ceiling, full.ceiling]), JSON.stringify([full.ceiling, few.ceiling, mixed.ceiling]))
    const teams = [], team = light => planOf([unit('t', { team: true, difficulty: 'hard', why: 'w', expected_parts: 4, ...(light ? { light } : {}) }), unit('u', { difficulty: 'hard', ...(light ? { light } : {}) })])
    for (const light of [false, true]) teams.push((await priced(team(light), 'standard', many)).cost)
    check('price: the parts a team will be given count as light when the team does', teams[1].estimate.weeklyPct < teams[0].estimate.weeklyPct / 3 && teams[1].minutes[1] < teams[0].minutes[1] / 4, JSON.stringify(teams))
    const dear = await go(of(true, true, true), [], 'standard', { office: (l, n) => ({ spent: n * 0.25, n, week: 30 }) }), plain = await go(of(false, false, false))
    check('price: a mark that was wrong ends no run early', !dear.res.budget.wrapped && ['a', 'b', 'c'].every(i => dear.calls.includes(`debunk:${i}:1`)) && dear.calls.includes('synthesizer'), JSON.stringify([dear.res.budget, dear.calls.length]))
    check('price: the mark changes no agent and no model', JSON.stringify(dear.models) === JSON.stringify(plain.models), JSON.stringify([dear.models, plain.models])) }

  // ── how long ──
  { const side = planOf(['a', 'b', 'c', 'd'].map(i => unit(i, { difficulty: 'moderate' }))), chain = planOf(['a', 'b', 'c', 'd'].map((i, n, all) => unit(i, { difficulty: 'moderate', depends_on: n ? [all[n - 1]] : [] })))
    const many = { host: { max_live: 64 } }, s = (await priced(side, 'standard', many)).cost.minutes, c = (await priced(chain, 'standard', many)).cost.minutes, few = (await priced(side, 'standard', { host: { max_live: 1 } })).cost.minutes
    check('time: the plan names a span of minutes, longer where parts wait for each other or few agents work at once', [s, c, few].every(m => m && m.length === 2 && m[0] > 0 && m[0] < m[1]) && c[1] > 2 * s[1] && few[1] > 2 * s[1], JSON.stringify({ side: s, chain: c, few }))
    const half = (await priced(side, 'standard', { ...many, calib: { factor: 1, pace: 0.5 } })).cost.minutes
    check('time: what earlier runs took corrects it', Math.abs(half[0] - s[0] / 2) <= 1 && Math.abs(half[1] - s[1] / 2) <= 1, JSON.stringify([half, s])) }

  // ── the rest of a week ends with that week ──
  { const plan = planOf([unit('a', { priority: 1 }), unit('b', { depends_on: ['a'] }), unit('c', { depends_on: ['b'] })])
    const end = 1798347600, office = ends => l => (/^solver:a/.test(l) ? { week: 3, ends } : undefined)
    const over = await go(plan, [], 'standard', { restUntil: end, office: office(end + 7 * 86400) }), same = await go(plan, [], 'standard', { restUntil: end, office: office(end + 60) }), free = await go(plan, [], 'standard', { office: office(end + 7 * 86400) })
    check('rest of the week: once a new week has begun the run finishes with what it has', over.res.budget.wrapped && /the week whose allowance/.test(over.res.budget.why) && !over.calls.includes('solver:c:r1') && over.calls.includes('synthesizer') && /the week whose allowance/.test(over.prompts.synthesizer), JSON.stringify([over.res.budget.why, over.calls]))
    check('rest of the week: within that week, and in a run that was given no such rest, nothing changes', [same, free].every(x => !x.res.budget.wrapped && x.calls.includes('solver:c:r1')), JSON.stringify([same.res.budget.why, free.res.budget.why]))
    const store = Object.fromEntries(Object.entries(over.results)), x = await go(plan, [], 'standard', { wrapUp: 'the week is over', files: { 'replay.js': {} }, replay: ['replay.js'] })
    check('finish now: a launch told to wrap up starts no part and still gives an answer and a handoff', Object.keys(store).length > 0 && !x.calls.some(c => /^(solver|contract|critic):/.test(c)) && x.res.budget.wrapped && /the week is over/.test(x.res.budget.why), JSON.stringify([x.calls, x.res.budget.why])) }

  // ── side by side in one project (named by a planner on 2026-12-24: four repairs at once, each running the whole suite over the others' half-finished files) ──
  { const at = (id, path, more = {}) => unit(id, { difficulty: 'moderate', writes: [path], ...more })
    const plan = planOf([unit('look', { writes: [] }), at('api', '/repo/api'), at('ui', '/repo/ui'), at('docs', '/repo/docs', { depends_on: ['api', 'ui'] }), at('t', '/repo/db', { team: true, why: 'w' }), at('t1', '/repo/db/a', { parent: 't' }), at('t2', '/repo/db/b', { parent: 't' }), at('t3', '/repo/db/c', { parent: 't', depends_on: ['t1'] })])
    const x = await go(plan, [[/^debunk:api/, () => ({ core_verdict: 'core_holds', core_argument: 'a', fixable_flaws: ['f'], material_flaws: ['f'], checks_run: [], confidence: 0.8 })]])
    const told = (l, y = x) => (/While this part is worked on, (.*?) may be changing files of their own in the same project: what you see of those can be half finished/.exec(y.prompts[l] || '') || ['', '-'])[1]
    const who = { 'solver:api:r1': 'ui, t', 'critic:api:r1': 'ui, t', 'debunk:api:1': 'ui, t', 'repair:api': 'ui, t', 'repair-check:api': 'ui, t', 'solver:ui:r1': 'api, t', 'solver:docs:r1': 't', 'solver:t1:r1': 'api, ui, docs, t2', 'solver:t3:r1': 'api, ui, docs, t2', 'join:t:r1': 'api, ui, docs', 'solver:look:r1': '-', 'critic:look:r1': '-' }
    check('side by side: whoever makes, joins, checks or repairs a part knows which others may be changing files meanwhile, inside its team and outside', Object.entries(who).every(([l, w]) => x.prompts[l] && told(l) === w), Object.entries(who).filter(([l, w]) => told(l) !== w).map(([l, w]) => `${l}: ${told(l)} instead of ${w}`).join(' | '))
    check('side by side: a part that changes files is told how to see its own change alone', /only in a copy of the project that holds its change and none of theirs/.test(x.prompts['solver:api:r1']) && /only in a copy of the project/.test(x.prompts['debunk:api:1']))
    const alone = await go(planOf([at('one', '/repo')])), row = await go(planOf([at('a', '/repo/a'), at('b', '/repo/b', { depends_on: ['a'] }), at('c', '/repo/c'), at('d', '/repo/b/x')]))
    check('side by side: a part that is alone with the files hears nothing of it, and nobody is named who works before or after', !Object.values(alone.prompts).some(p => /While this part is worked on/.test(p)) && JSON.stringify(['a', 'b', 'c', 'd'].map(i => told(`solver:${i}:r1`, row))) === JSON.stringify(['c', 'c', 'a, b, d', 'c']), JSON.stringify(['a', 'b', 'c', 'd'].map(i => told(`solver:${i}:r1`, row)))) }

  // ── what agents are told ──
  { const x = await go(planOf([unit('a', { difficulty: 'moderate' }), unit('t', { team: true, difficulty: 'moderate', why: 'w' })]), [], 'standard', { hostNote: 'the command foo is refused' })
    const y = await run(engine, 'multi', 'standard')
    const orders = Object.entries({ ...y.prompts, ...x.prompts }).filter(([l]) => /planner|plan-critic|lead|strategist/.test(l))
    check('plans: whoever plans returns the plan, and writes no copies of it', orders.length >= 4 && !orders.some(([, p]) => /plan-v\d|plan-vN|review-v|strategy\.md/.test(p)), orders.filter(([, p]) => /plan-v\d|plan-vN|review-v|strategy\.md/.test(p)).map(([l]) => l).join(' '))
    check('long commands: a maker starts them apart from itself and looks again', /longer than about eight minutes/.test(x.prompts['solver:a:r1']) && /Never start it a second time before/.test(x.prompts['solver:a:r1']), (x.prompts['solver:a:r1'].match(/[^\n]*eight minutes[^\n]*/) || [''])[0].slice(0, 700))
    check('this machine: what the installation knows about it reaches every agent, and nothing stands there otherwise', Object.values(x.prompts).filter(p => /Rules for every crucible agent/.test(p)).every(p => /On this machine: the command foo is refused/.test(p)) && !Object.values(y.prompts).some(p => /On this machine/.test(p))) }
}
