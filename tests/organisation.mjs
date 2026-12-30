// Tests of the organisation (v6): teams, blind seats, parts that grow, the look at the plan, who sees and reaches what,
// putting a plan in order, finished work reused by a later launch, and the budget as a share of the week.
// Called from run.mjs. Each case gives the engine a plan and scripted answers; no model is called.
import { run } from './mock.mjs'
import { shuts } from '../hooks/register.js'

export const unit = (id, more = {}) => ({ id, title: `${id} title`, statement: `${id} statement`, in_scope: 'i', out_of_scope: 'o', success_criterion: 'c', verification_oracles: ['t'], domain_checks: ['d'], debunk_lenses: ['L1'], starting_angle: 'a', depends_on: [], priority: 2, difficulty: 'easy', writes: [], owns: [`${id} surface`], ...more })
export const planOf = (scopes, more = {}) => ({ problem_restatement: 'p', deliverable: 'd', complexity_tier: 'M', strategy: 'exhaustive', strategy_rationale: 'r', horizon: 'single_pass', success_definition: 's', why_split: 'w', success_items: [], scopes, integration_notes: 'n', shared_data: [], assumptions: [], risks: [], ...more })
const claim = (text, more = {}) => ({ status: 'claim', claim: text, assertions: [`${text}: fact one`, `${text}: fact two`], provenance: 'computed', evidence: [{ kind: 'executed', detail: 'd', where: 'w' }], acceptance: [], objection_responses: [], avenues: [], confidence: 0.8, ...more })
const holds = { verdict: 'unrefuted', attack_surfaces: ['A1'], objections: [], checks_run: [{ check: 'c', executed: true, independent_method: true, kind: 'ran', result: 'r' }], integrity_ok: true, integrity_violation: '', exhaustion: { accept: false, untried_avenues: [] } }
const open = (n = 1) => ({ ...holds, verdict: 'major_issues', objections: [{ id: `o${n}`, severity: 'major', blocks_acceptance: true, status: 'confirmed', where: 'w', class: 'behaviour', issue: `wrong ${n}`, evidence: 'e', failing_check: 'f' }] })
// every maker claims, every checker is satisfied, unless a test says otherwise before this line
const fine = [[/^solver:/, (p, l) => claim(`${l} claim`)], [/^critic2?:/, () => holds], [/^debunk:/, () => ({ core_verdict: 'core_holds', core_argument: 'a', fixable_flaws: [], checks_run: [], confidence: 0.8 })], [/completeness|race-check/, () => ({ task_satisfied: true, reasoning: 'r', new_scopes: [] })]]
const clone = x => JSON.parse(JSON.stringify(x))
const card = p => JSON.parse(/\nCRUCIBLE-SEAT (\{.*\})$/.exec(p)[1])

export async function organisation(engine, check) {
  const go = (plan, answers = [], depth = 'standard', extra = {}) => run(engine, 'org', depth, { noReflect: true, ...(plan ? { plan: clone(plan) } : {}), answers: [...answers, ...fine], ...extra })
  const res1 = (x, id) => x.res.results.find(r => r.id === id) || {}
  const before = (x, a, b) => x.calls.indexOf(a) >= 0 && x.calls.indexOf(b) >= 0 && x.calls.indexOf(a) < x.calls.indexOf(b)
  const said = (x, re) => x.logs.some(l => re.test(l))

  // ── a team whose parts were planned with the run, one its lead plans later, a need across teams ──
  { const plan = planOf([unit('core', { team: true, difficulty: 'moderate', why: 'too_big' }), unit('a', { parent: 'core' }), unit('b', { parent: 'core', depends_on: ['a'] }), unit('solo'),
      unit('late', { team: true, difficulty: 'moderate', depends_on: ['core'], expected_parts: 3, why: 'unknown_terrain' }), unit('uses-a', { depends_on: ['a'] })])
    const x = await go(plan)
    check('team: its parts are made and judged first, then a joiner that made none of them, then the joined result is judged', before(x, 'debunk:b:1', 'join:core:r1') && before(x, 'join:core:r1', 'critic:core:r1') && before(x, 'critic:core:r1', 'debunk:core:1') && !x.calls.includes('solver:core:r1'), x.calls.join(' '))
    check('team: the contract of the whole is written before any part starts', before(x, 'contract:core', 'solver:a:r1'))
    check('team: a part is told that what the contract of its team fixes for all holds for it from the start', /judged by: \/tmp\/run\/scopes\/core\/contract\.md[\s\S]*Read the contract of team core before you start: what it fixes for every part/.test(x.prompts['solver:a:r1']) && !/Read the contract of team/.test(x.prompts['solver:solo:r1']))
    check('team: what its parts must have in common is fixed word for word in the contract of the team, and by the plan where no team holds them', /not see each other: what they must have in common \(names, headings, labels, layout, units, formats\) you fix here word for word/.test(x.prompts['contract:core']) && !/what they must have in common/.test(x.prompts['contract:solo'] || ''))
    check('team: the parts and the team each have a result, and the parts name their team', res1(x, 'core').final === 'verified' && res1(x, 'core').team === true && res1(x, 'a').parent === 'core' && res1(x, 'a').final === 'verified' && res1(x, 'core').made.by === 'team' && res1(x, 'core').made.items === 4)
    check('team: a team without parts is planned by its own lead, and only when its turn has come', before(x, 'debunk:core:1', 'lead:late') && before(x, 'lead:late', 'solver:late.one:r1') && before(x, 'debunk:late.two:1', 'join:late:r1'), x.calls.join(' '))
    check('team: the parts a lead plans carry the name of the team, so ids never clash', x.res.results.some(r => r.id === 'late.one' && r.parent === 'late') && x.prompts['solver:late.two:r1'].includes('late.one'))
    check('team: a need across teams becomes an order between the teams, and the part still gets the result it needs', x.res.org.fixes.some(f => /uses-a waits for core, because uses-a needs a/.test(f)) && before(x, 'debunk:core:1', 'solver:uses-a:r1') && /- a \[verified\] solver:a:r1 claim/.test(x.prompts['solver:uses-a:r1']))
    check('team: a part is told where it sits, what its team is judged by and who hands the parts together', /WHERE THIS PART SITS[\s\S]*team core[\s\S]*judged by: \/tmp\/run\/scopes\/core\/contract\.md[\s\S]*joiner puts the parts of team core together/.test(x.prompts['solver:a:r1']) && /PLAN MAP \(the other scopes of team core/.test(x.prompts['solver:a:r1']) && !/solo title/.test(x.prompts['solver:a:r1']))
    check('team: a unit directly under the task has no such text', !/WHERE THIS PART SITS/.test(x.prompts['solver:solo:r1']))
    check('team: the joiner gets every part with its status and its numbered items', /### a: a title \[verified\][\s\S]*a#1 [\s\S]*### b: b title \[verified\][\s\S]*b#2 /.test(x.prompts['join:core:r1']) && /You made none of it/.test(x.prompts['join:core:r1']))
    check('team: checkers are told how the result came about and to attack what only the whole can show', /HOW THIS RESULT CAME ABOUT: a team made it in parts/.test(x.prompts['critic:core:r1']) && /Attack what only the whole can show/.test(x.prompts['critic:core:r1']) && /Attack what only the whole can show/.test(x.prompts['debunk:core:1']))
    check('team: the synthesis works from the teams and the parts beside them, not from what is inside a team that held', /### core: [\s\S]*made by a team: a \[verified\], b \[verified\]/.test(x.prompts.synthesizer) && !/### a: /.test(x.prompts.synthesizer))
    check('team: the record shows the organisation', x.res.org.units === 8 && x.res.org.teams === 2 && x.res.org.tiers === 2 && x.res.org.edits.some(e => e.op === 'lead' && e.id === 'late') && x.res.plan.scopes.find(s => s.id === 'b').parent === 'core', JSON.stringify(x.res.org))
    check('team: nothing is left out or failed', x.res.skipped.length === 0 && x.res.failedAgents.length === 0 && !said(x, /ERR/), x.logs.filter(l => /ERR/.test(l)).join(' | '))
    // the joiner says nothing about an item: code tells the checker
    const lost = await go(plan, [[/^join:core/, () => claim('joined', { item_fates: [{ item: 'a#1', fate: 'used' }, { item: 'a#2', fate: 'merged', why: 'a#1' }, { item: 'b#1', fate: 'dropped', why: 'twice' }] })]])
    check('join: an item the joiner says nothing about is found by code and passed to the checker', res1(lost, 'core').made.unaccounted.join() === 'b#2' && /CODE CHECK: the joiner says nothing about these numbered items: b#2/.test(lost.prompts['critic:core:r1']) && /Dropped by the joiner[^\n]*b#1[^\n]*twice/.test(lost.prompts['critic:core:r1']))
    // a joined result that does not hold gets the repair attempt and no other
    const stuck = await go(plan, [[/^critic:core:/, (p, l) => open(+l.split(':r')[1])]])
    check('team: a joined result that does not hold gets one repair attempt and is never made a second time from scratch', stuck.calls.filter(c => /^(solver|join):core:/.test(c)).join() === 'join:core:r1,solver:core:r2,solver:core:r3' && res1(stuck, 'core').fanout.attempts.map(a => a.strategy).join() === 'repair' && res1(stuck, 'core').final === 'unconverged', stuck.calls.filter(c => /core/.test(c)).join(' '))
    check('team: when its joined result did not hold, the synthesis sees the parts as well', /### core: [\s\S]*### a: a title \[verified\] \(part of core/.test(stuck.prompts.synthesizer))
    check('team: a later round knows the pieces are finished and not its to redo', /These pieces are finished and are not yours to redo/.test(stuck.prompts['solver:core:r2'])) }

  // ── the lead of a team ──
  { const one = planOf([unit('t', { team: true, difficulty: 'moderate', why: 'too_big' }), unit('u')])
    const alone = await go(one, [[/^lead:t$/, () => planOf([unit('all')])]])
    check('lead: when it finds one agent enough, one agent does the unit', alone.calls.includes('solver:t:r1') && !alone.calls.some(c => /^join:t/.test(c)) && res1(alone, 't').final === 'verified' && res1(alone, 't').team === false, alone.calls.join(' '))
    const dead = await go(one, [[/^lead:t$/, () => null]])
    check('lead: when it returns nothing, one agent does the unit', dead.calls.includes('solver:t:r1') && res1(dead, 't').final === 'verified')
    const big = await go(planOf([unit('t', { team: true, difficulty: 'hard', why: 'too_big', critical: true }), unit('u')]), [[/^lead:t/, () => planOf([unit('p1'), unit('p2'), unit('p3'), unit('p4')])], [/^lead-critic:t:v1/, () => ({ verdict: 'revise', issues: [{ kind: 'overlap', scope_ids: ['p1'], detail: 'x', fix: 'y' }] })]])
    check('lead: the division of a hard or critical unit into four or more parts is attacked by another agent and revised once', before(big, 'lead:t', 'lead-critic:t:v1') && before(big, 'lead-critic:t:v1', 'lead:t:v2') && before(big, 'lead:t:v2', 'solver:t.p1:r1'), big.calls.join(' '))
    check('lead: it plans its own unit only, and does not judge the result', /LEAD of one unit of a larger run/.test(big.prompts['lead:t']) && /you will not judge its result/.test(big.prompts['lead:t']) && /ACCEPTANCE CONTRACT/.test(big.prompts['lead:t'])) }

  // ── a part that turns out to be more than one agent's work ──
  { const plan = planOf([unit('g', { difficulty: 'moderate' }), unit('u')])
    const back = [/^solver:g:r1$/, () => claim('', { status: 'blocked', assertions: [], evidence: [], boundary_issues: [{ kind: 'too_big', blocks_correctness: true, other_scopes: [], detail: 'four parsers and a store' }] })]
    const x = await go(plan, [back])
    check('grow: a part handed back as too big becomes a team, and its lead starts from what the first agent saw', before(x, 'solver:g:r1', 'lead:g') && /handed it back as too big: four parsers and a store/.test(x.prompts['lead:g']) && before(x, 'lead:g', 'solver:g.one:r1') && before(x, 'debunk:g.two:1', 'join:g:r2'), x.calls.join(' '))
    check('grow: the handed-back round is not attacked, and the joined result is judged like any other', !x.calls.includes('critic:g:r1') && x.calls.includes('critic:g:r2') && res1(x, 'g').final === 'verified' && x.res.org.edits.some(e => e.op === 'grew' && e.id === 'g'))
    const flat = await go(plan, [back], 'quick')
    check('grow: a run with one tier does not grow teams', !flat.calls.some(c => /^lead:/.test(c)) && !/too_big boundary issue that says how you would divide it/.test(flat.prompts['solver:g:r1'])) }

  // ── blind seats: a search ──
  { const plan = planOf([unit('f', { shape: 'find', difficulty: 'moderate', why: 'independent_check', seats: [{ who: 'a reader', approach: 'read every file in order' }, { who: 'a tester', approach: 'run it with odd inputs' }] }), unit('u')])
    const row = (text, more = {}) => ({ text, where: 'x.js:1', evidence: 'e', kind: 'executed', ...more })
    const seats = [/^seat:f:r1:(\d)/, (p, l) => ({ rows: { 1: ['leak', 'race', 'typo', 'overflow'], 2: ['leak again', 'crash', 'slow', 'ghost'], 3: ['the forgotten one'], 4: [] }[l.split(':')[3]].map(t => row(t)), summary: 's', not_covered: l.endsWith(':1') ? ['the build scripts'] : [] })]
    const sort = [/^sort:f/, () => ({ same: [{ keep: 'F1', drop: ['F5'] }], order: ['F6', 'F1', 'F2'] })]
    const judge = [/^(verify|look):f/, (p, l) => ({ verdicts: [...p.matchAll(/^(F\d+): (.*)$/gm)].map(([, id, t]) => (l.startsWith('look') ? { id, verdict: t === 'typo' ? 'confirmed_by_reading' : 'refuted_by_reading', where: 'x.js:3', basis: 'read it again' }
      : t === 'ghost' || t === 'typo' ? { id, verdict: 'refuted_by_reading', where: 'x.js:2', basis: 'not there' } : t === 'slow' ? { id, verdict: 'refuted_by_running', where: '', basis: 'felt fast' } : t === 'race' ? null : { id, verdict: 'confirmed_by_running', where: 'x.js:1', basis: 'ran it', corrected: t === 'overflow' ? 'overflow above 2^31 only' : '' })).filter(Boolean) })]
    const x = await go(plan, [seats, sort, judge])
    check('find: the finders work at the same time and are told nothing of each other', x.calls.includes('seat:f:r1:1') && x.calls.includes('seat:f:r1:2') && x.beside['seat:f:r1:2'].includes('seat:f:r1:1') && /None of you sees the others/.test(x.prompts['seat:f:r1:1']) && !/odd inputs/.test(x.prompts['seat:f:r1:1']))
    check('find: what each seat must not open is on its card', card(x.prompts['seat:f:r1:1']).closed.some(c => c.endsWith('/seat-2/')) && !card(x.prompts['seat:f:r1:1']).closed.some(c => c.endsWith('/seat-1/')) && card(x.prompts['seat:f:r1:1']).reach.length === 0)
    check('find: every item is judged by agents that did not find it, in batches of at most five', x.calls.filter(c => /^verify:f:r1:1\./.test(c)).length === 2 && !/^F5: /m.test(x.prompts['verify:f:r1:1.1'] + x.prompts['verify:f:r1:1.2']) && /also reported as: leak again/.test(x.prompts['verify:f:r1:1.1'] + x.prompts['verify:f:r1:1.2']), x.calls.filter(c => /:f/.test(c)).join(' '))
    const j = x.prompts['join:f:r1']
    check('find: an item refuted by reading alone is read a second time, and is kept when the second reader confirms it', /F3: typo/.test(x.prompts['look:f:r1:1']) && /F3 typo[^\n]*\n  verdict: confirmed_by_reading \(disputed/.test(j))
    check('find: refuted items are listed as refuted and are no items of the result', /REFUTED[^\n]*\n(- F\d+[^\n]*\n)*- F8 ghost/.test(j) && !x.res.results.find(r => r.id === 'f').made.unaccounted.length)
    check('find: an item its checker says nothing about, or refutes without a place, is not confirmed, never refuted', /F2 race[^\n]*\n  verdict: unconfirmed/.test(j) && /F7 slow[^\n]*\n  verdict: unconfirmed/.test(j))
    check('find: a corrected wording replaces the first one', /F4 overflow above 2\^31 only/.test(j))
    check('find: a second round looks for what is missing, knows what was found, and a third does not start at this depth', x.calls.includes('seat:f:r1:3') && /ALREADY FOUND[\s\S]*leak[\s\S]*/.test(x.prompts['seat:f:r1:3']) && /the build scripts/.test(x.prompts['seat:f:r1:3']) && x.calls.some(c => /^verify:f:r1:2\./.test(c)) && !x.calls.some(c => /^verify:f:r1:3\./.test(c)))
    check('find: the checker of the list is asked for what is not on it', /the likeliest fault is what is not on it/.test(x.prompts['critic:f:r1']) && /The result is a list, and a list is never provably complete/.test(x.prompts['contract:f']))
    const q = await go(plan, [seats, sort, judge], 'quick')
    check('find: a quick run searches once and does not look twice', !q.calls.includes('seat:f:r1:3') && !q.calls.some(c => /^look:/.test(c)))
    const none = await go(plan, [[/^seat:f/, () => ({ rows: [], summary: 'nothing', not_covered: [] })]])
    check('find: nothing found is a full answer', res1(none, 'f').final === 'verified' && !none.calls.some(c => /^verify:f/.test(c)) && /\(none\)/.test(none.prompts['join:f:r1']))
    const gone = await go(plan, [[/^seat:f/, () => null]])
    check('find: finders that all fail are a failed part, not an empty list', res1(gone, 'f').final === 'failed' && !gone.calls.some(c => /^join:f/.test(c)), res1(gone, 'f').final)
    const half = await go(plan, [[/^seat:f:r1:2$/, () => null], seats, sort, judge])
    check('find: a finder that came back with nothing is named as a way in that was not covered', /run it with odd inputs \(came back with nothing: its way in was not covered\)/.test(half.prompts['join:f:r1'])) }

  // ── blind seats: a question on which evidence conflicts, and an estimate ──
  { const x = await go(planOf([unit('q', { shape: 'settle', difficulty: 'moderate', why: 'independent_check' }), unit('n', { shape: 'estimate', difficulty: 'moderate', why: 'independent_check' })]), [
      [/^seat:q:r1:1/, () => ({ rows: [{ text: 'it works', where: 'page1', evidence: 'e', kind: 'cited', side: 'for', origin: 'Study A' }, { text: 'it works too', where: 'page2', evidence: 'e', kind: 'cited', side: 'for', origin: 'study a' }], summary: 's', not_covered: [] })],
      [/^seat:q:r1:2/, () => ({ rows: [{ text: 'it does not', where: 'page3', evidence: 'e', kind: 'cited', side: 'against', origin: 'Trial B' }], summary: 's', not_covered: [] })],
      [/^seat:n:/, (p, l) => ({ rows: [{ text: 'my number', where: 'calc', evidence: 'e', kind: 'derived', value: { 1: 10, 2: 40, 3: 12 }[l.slice(-1)], low: 5, high: 60 }], summary: 's', not_covered: [] })]])
    check('settle: the organisation adds the sides the plan did not name', x.calls.filter(c => /^seat:q:/.test(c)).length === 2 && /makes the case for/.test(x.prompts['seat:q:r1:1']) && /makes the case against/.test(x.prompts['seat:q:r1:2']))
    check('settle: evidence is counted by first source, not by mention', /for: 2 piece\(s\) from 1 origin\(s\); against: 1 piece\(s\) from 1 origin\(s\)/.test(x.prompts['join:q:r1']) && /never the number of voices/.test(x.prompts['join:q:r1']), x.prompts['join:q:r1'].match(/for: [^\n]*/)?.[0])
    check('estimate: three estimates are written down apart, and the median and the spread are computed in code', x.calls.filter(c => /^seat:n:/.test(c)).length === 3 && /median 12, from 10 to 40 \(3 independent number\(s\); they lie far apart\)/.test(x.prompts['join:n:r1']) && res1(x, 'n').made.median === 12)
    check('seats: what blind seats made gets one reviewer fewer, because its items were judged already', x.calls.filter(c => /^debunk:q:/.test(c)).length === 1) }

  // ── the look at the plan once the first parts have reported ──
  { const plan = planOf([unit('survey', { difficulty: 'trivial' }), unit('m1', { writes: ['/repo/a'] }), unit('m2', { writes: ['/repo/b'] }), unit('m3', { writes: ['/repo/c'] }), unit('docs', { depends_on: ['m2'] })], { success_items: [{ id: 'S1', item: 'one works', owner: 'm1' }, { id: 'S2', item: 'two works', owner: 'm2' }] })
    const stands = await go(plan)
    check('look: between exploring and changing files another agent holds the plan against the results, and a plan that stands is left alone', before(stands, 'critic:survey:r1', 'rethink:top') && before(stands, 'rethink:top', 'solver:m1:r1') && said(stands, /the plan stands after the first results/) && stands.res.org.edits.length === 0, stands.calls.join(' '))
    check('look: it reads the results against the user\'s words before it reads the plan', stands.prompts['rethink:top'].indexOf('FIRST RESULTS') < stands.prompts['rethink:top'].indexOf('THE PARTS THAT HAVE NOT STARTED') && /You did not make this plan/.test(stands.prompts['rethink:top']))
    const x = await go(plan, [[/^rethink:/, () => ({ plan_stands: false, reading: 'a and b share one state', drop: [{ id: 'm3', why: 'the survey shows it exists' }], parts: [unit('m12', { supersedes: ['m1', 'm2'], writes: ['/repo/a', '/repo/b'] })] })]])
    check('look: two waiting parts found to be one piece of work become one part, and a part no longer needed is dropped', x.calls.includes('solver:m12:r1') && !x.calls.some(c => /^solver:m[123]:/.test(c)) && x.res.skipped.length === 0 && x.res.plan.scopes.map(s => s.id).join() === 'survey,docs,m12', x.calls.join(' ') + ' | ' + x.res.plan.scopes.map(s => s.id))
    check('look: what waited for a merged part waits for its successor, and the successor answers for its items', before(x, 'solver:m12:r1', 'solver:docs:r1') && x.res.plan.successItems.every(i => i.owner === 'm12') && /S1: one works[\s\S]*S2: two works/.test(x.prompts['solver:m12:r1']))
    check('look: every change is on record with its reason', x.res.org.edits.map(e => `${e.op} ${e.id}`).join() === 'drop m3,merge m12' && x.res.org.edits[1].from.join() === 'm1,m2' && /share one state/.test(x.res.org.edits[1].why))
    const y = await go(planOf([...plan.scopes, unit('late1', { depends_on: ['survey'] })], { rethink_after: ['survey'] }), [[/^rethink:/, () => ({ plan_stands: false, reading: 'premise refuted', drop: [], parts: [unit('m1', { statement: 'the new statement', writes: ['/repo/a'] }), unit('survey', { statement: 'try to change what is finished' }), unit('extra', {})] })]])
    check('look: a waiting part can change and a missing one can be added, but what has started stays as it is', /the new statement/.test(y.prompts['solver:m1:r1']) && y.calls.includes('solver:extra:r1') && !y.prompts['solver:survey:r1'].includes('try to change') && y.res.plan.scopes.filter(s => s.id === 'survey').length === 1 && y.res.org.edits.map(e => e.op).join() === 'change,add', JSON.stringify(y.res.org.edits))
    const many = await go(planOf([unit('s0', { difficulty: 'trivial' }), ...['1', '2', '3', '4', '5', '6'].map(n => unit('w' + n, { depends_on: ['s0'] }))], { rethink_after: ['s0'] }), [[/^rethink:/, () => ({ plan_stands: false, reading: 'r', drop: ['1', '2', '3', '4', '5'].map(n => ({ id: 'w' + n, why: 'x' })), parts: [] })]])
    check('look: at most a third of what waits (and never more than three things in a small plan) changes at once', many.res.org.edits.length === 3 && many.calls.filter(c => /^solver:w/.test(c)).length === 3, JSON.stringify(many.res.org.edits.length))
    const quick = await go(plan, [], 'quick')
    check('look: a quick run does without', !quick.calls.some(c => /^rethink/.test(c)))
    const small = await go(planOf([unit('a'), unit('b', { depends_on: ['a'] }), unit('c', { depends_on: ['a'] })]))
    check('look: a small plan that changes no files does without', !small.calls.some(c => /^rethink/.test(c)))
    const seven = await go(planOf([unit('root'), ...['1', '2', '3', '4', '5', '6'].map(n => unit('w' + n, { depends_on: n < '4' ? ['root'] : [] }))]))
    check('look: a large plan gets one after the first parts that others wait for, and the parts that wait for nothing run meanwhile', before(seven, 'debunk:root:1', 'rethink:top') && before(seven, 'solver:w5:r1', 'rethink:top') && before(seven, 'rethink:top', 'solver:w1:r1'), seven.calls.join(' '))
    // v6.3: a part waits for the change points it needs and for no others
    const slowB = { delay: l => (/:b(?::|$)/.test(l) ? 12 : 0) }, two = planOf([unit('a'), unit('b'), unit('x', { depends_on: ['a'] }), unit('mid', { depends_on: ['a'] }), unit('y', { depends_on: ['b'] }), unit('z', { depends_on: ['x', 'y'] }), unit('c', { depends_on: ['mid'] }), unit('w', { depends_on: ['c'] })], { rethink_after: ['a', 'b', 'c'] })
    const nested = await go(two, [], 'standard', slowB), first = 'rethink:top:after:a', looks = nested.calls.filter(c => /^rethink/.test(c))
    check('look: a part starts when the change points it waits for have reported and been looked at, not when the last of all has', before(nested, 'debunk:a:1', first) && before(nested, first, 'solver:x:r1') && before(nested, 'solver:x:r1', 'debunk:b:1') && before(nested, 'debunk:b:1', 'solver:y:r1'), nested.calls.join(' '))
    check('look: each later look has seen all that the one before it saw, and the last one everything', looks.length === 3 && looks[0] === first && looks[1] === 'rethink:top:after:a+c' && looks[2] === 'rethink:top' && before(nested, looks[1], 'solver:w:r1') && before(nested, looks[2], 'solver:z:r1'), looks.join(' '))
    check('look: what a change point needs is under way and not held', nested.calls.indexOf('solver:mid:r1') > 0 && !/"id": "mid"/.test(nested.prompts[first]) && /mid: mid title/.test(nested.prompts[first]))
    check('look: it is told which change points are still at work, and the last one that none is', /still at work \(b, c\)[^\n]*leave to that look what hangs on them/.test(nested.prompts[first]) && /"id": "y"/.test(nested.prompts[first]) && !/still at work/.test(nested.prompts['rethink:top']) && !/"id": "x"/.test(nested.prompts['rethink:top']) && /rethink-after-a\.md/.test(nested.prompts[first]) && /plan\/rethink\.md/.test(nested.prompts['rethink:top']))
    const again = { files: { r: nested.results }, replay: ['r'] }
    check('look: a later launch takes the same looks, whatever comes in first this time', (await go(two, [], 'standard', again)).calls.length === 0)
    const cutOff = Object.fromEntries(Object.entries(nested.results).filter(([k]) => !/^rethink|:(?:x|y|z|w)(?::|\|)/.test(k))), late = await go(two, [], 'standard', { files: { r: cutOff }, replay: ['r'] })
    check('look: results that are at hand after a pause are looked at together, not one by one', late.calls.filter(c => /^rethink/.test(c)).join() === 'rethink:top', late.calls.join(' '))
    const adds = await go(two, [[/^rethink:top:after:a$/, () => ({ plan_stands: false, reading: 'one is missing', drop: [], parts: [unit('n1', { depends_on: ['b'] }), unit('n2')] })]], 'standard', slowB)
    check('look: a part it adds waits for the change points that part needs, and for no others', before(adds, 'solver:n2:r1', 'debunk:b:1') && before(adds, 'rethink:top', 'solver:n1:r1') && adds.res.skipped.length === 0, adds.calls.join(' '))
    const seen = await go(two, [[/^rethink:top:after:a$/, () => ({ plan_stands: false, reading: 'z does too much', drop: [], parts: [unit('z', { title: 'Z AFTER THE FIRST LOOK', depends_on: ['x', 'y'] })] })]], 'standard', slowB)
    check('look: a part is shown the plan as it stood when it was let go', /Z AFTER THE FIRST LOOK/.test(seen.prompts['solver:x:r1']) && !/Z AFTER THE FIRST LOOK/.test(seen.prompts['solver:mid:r1']))
    const onlyLast = Object.fromEntries(Object.entries(late.results).concat(Object.entries(cutOff)).filter(([k]) => !/^debunk:b:/.test(k)))
    check('look: when the last one is on record, a later launch goes straight to it and takes no new one before it', !(await go(two, [], 'standard', { files: { r: onlyLast }, replay: ['r'], ...slowB })).calls.some(c => /^rethink/.test(c)))
    const free = planOf([unit('a', { critical: true }), unit('b'), unit('x', { depends_on: ['a'] }), unit('y', { depends_on: ['b'] }), unit('f1'), unit('f2', { depends_on: ['f1'] })], { rethink_after: ['a', 'b'] }), marked = await go(free, [[/^rethink:top:after:a$/, () => ({ plan_stands: false, reading: 'y decides it', drop: [{ id: 'y', why: 'planned anew' }], parts: [unit('y', { critical: true, depends_on: ['b'] })] })]], 'standard', { delay: l => (/:(?:b|f1)(?::|$)/.test(l) ? 12 : 0) })
    check('look: a part that waited for no change point is shown the plan and its marks as they stood at the start, also when it starts after a look', before(marked, first, 'solver:f2:r1') && /- a \[critical\]: /.test(marked.prompts['solver:f2:r1']) && /- y: /.test(marked.prompts['solver:f2:r1']) && /- y \[critical\]: /.test(marked.prompts['solver:x:r1']), marked.calls.join(' '))
    const empty = await go(two, [[/^rethink:top:after:a$/, () => null]], 'standard', slowB)
    check('look: one that returned nothing lets nothing go; the next one, which sees more, does, and nobody is told that something is missing', before(empty, first, 'rethink:top:after:a+c') && before(empty, 'rethink:top:after:a+c', 'solver:x:r1') && !/AGENTS THAT FAILED/.test(empty.prompts.synthesizer), empty.calls.join(' '))
    check('look: a later launch does not take that one again', (await go(two, [], 'standard', { files: { r: empty.results }, replay: ['r'] })).calls.length === 0)
    // where the plan names none, code picks one and no more: v6.3 as first written took a look after each of them (found in review)
    const chains = n => planOf([...Array(n).keys()].flatMap(i => [unit('a' + i), unit('b' + i, { depends_on: ['a' + i] })])), stairs = { delay: l => { const m = /:a(\d)(?::|$)/.exec(l); return m ? 6 * +m[1] : 0 } }
    const five = await go(chains(5), [], 'standard', stairs)
    check('look: where the plan names no change point there is one look and no more, and the other parts do not wait for it', five.calls.filter(c => /^rethink/.test(c)).join() === 'rethink:top' && before(five, 'solver:b1:r1', 'debunk:a4:1'), five.calls.join(' '))
    const most = await go(planOf([...chains(3).scopes, unit('c', { depends_on: ['a2'] })]), [], 'standard', stairs)
    check('look: it comes after the part that most others wait for', before(most, 'debunk:a2:1', 'rethink:top') && before(most, 'solver:b0:r1', 'rethink:top') && before(most, 'rethink:top', 'solver:c:r1'), most.calls.join(' '))
    const three = more => go(planOf(chains(3).scopes, more), [], 'standard', { planOnly: true })
    check('look: the price counts one for each group of parts that waits for other change points', (await three({ rethink_after: ['a0', 'a1', 'a2'] })).res.cost.estimate.agents === (await three({ rethink_after: ['a0'] })).res.cost.estimate.agents + 2)
    const meet = await go(planOf([unit('a'), unit('x', { depends_on: ['a'], writes: ['/repo/x'] }), unit('y', { depends_on: ['a'], writes: ['/repo/y'] })], { rethink_after: ['a'] }), [[/^rethink:/, () => ({ plan_stands: false, reading: 'both need it', drop: [], parts: [unit('y', { depends_on: ['a'], writes: ['/repo/x/part'] })] })]])
    check('look: files a change makes two parts share put them in a row', before(meet, 'debunk:x:1', 'solver:y:r1'), meet.calls.join(' '))
    // who has begun when a run goes on: the unit an agent worked for, not any word of its label; and what starts is no longer open to change
    const odd = planOf([unit('a'), unit('b'), unit('r1', { depends_on: ['a'] }), unit('y', { depends_on: ['b'] })], { rethink_after: ['a', 'b'] }), of = (x, re) => Object.fromEntries(Object.entries(x.results).filter(([k]) => re.test(k)))
    const named = await go(odd, [], 'standard', { ...slowB, files: { r: of(await go(odd, [], 'standard', slowB), /:a:/) }, replay: ['r'] })
    check('look: a part whose name is a word of other labels has not begun because of them', before(named, 'rethink:top:after:a', 'solver:r1:r1'), named.calls.join(' '))
    const teamed = planOf([unit('a'), unit('t', { team: true, difficulty: 'moderate', why: 'too_big', depends_on: ['a'] }), unit('p1', { parent: 't' }), unit('p2', { parent: 't', depends_on: ['p1'] }), unit('x', { depends_on: ['a'] })], { rethink_after: ['a'] })
    const drops = id => [[/^rethink/, () => ({ plan_stands: false, reading: 'r', drop: [{ id, why: 'not needed' }], parts: [] })]]
    const part = await go(teamed, drops('t'), 'standard', { files: { r: of(await go(teamed, [[/^rethink/, () => null]]), /:a:|:p1:/) }, replay: ['r'] })
    check('look: a team has begun when one of its parts has', part.res.results.some(r => r.id === 't') && part.res.plan.scopes.some(s => s.id === 'p1'), part.calls.join(' '))
    const line = planOf([unit('a'), unit('x', { depends_on: ['a'] }), unit('y', { depends_on: ['x'] }), unit('z', { depends_on: ['a'] })], { rethink_after: ['a'] })
    const again2 = await go(line, drops('x'), 'standard', { files: { r: of(await go(line, [[/^rethink|^solver:x|^critic:x/, () => null]]), /:a:|:y:/) }, replay: ['r'] })
    check('look: a part that had come to nothing and starts again with one that needs it is not open to change either', again2.res.results.map(r => r.id).sort().join() === again2.res.plan.scopes.map(s => s.id).sort().join() && again2.calls.includes('solver:x:r1'), again2.calls.join(' '))
    const none = await go(plan, [[/^rethink:/, () => null]])
    check('look: when it fails the plan runs as it was', none.calls.includes('solver:m1:r1') && none.calls.includes('solver:m3:r1'))
    check('look: what an earlier launch began without it is under way, and no longer open to change', (await go(plan, [[/^rethink:/, () => ({ plan_stands: false, reading: 'r', drop: [{ id: 'm3', why: 'w' }], parts: [] })]], 'standard', { files: { r: none.results }, replay: ['r'] })).calls.length === 0)
    // the same inside a team whose parts were planned with the run: the team works on a snapshot of the plan, the change must reach the units themselves
    const inside = await go(planOf([unit('t', { team: true, difficulty: 'moderate' }), unit('scan', { parent: 't', difficulty: 'trivial' }), ...['1', '2', '3'].map(n => unit('p' + n, { parent: 't', writes: ['/repo/p' + n, '/repo/both'], depends_on: n === '3' ? ['p1'] : [] })), unit('beside')], { success_items: [{ id: 'S1', item: 'one works', owner: 'p1' }] }),
      [[/^rethink:t/, () => ({ plan_stands: false, reading: 'one piece', drop: [], parts: [unit('p3', { statement: 'p3 as it is now', writes: ['/repo/p3', '/repo/both', '/elsewhere'], depends_on: ['p1', 'p3'] }), unit('new', { supersedes: ['p1', 'p2'], writes: ['/repo/p1', '/repo/both'], depends_on: ['p3'] })] })]])
    const now = id => inside.res.plan.scopes.find(s => s.id === id) || {}
    check('look: inside a team too, a change leaves no two parts waiting for each other, and none leaves the files of its team', now('t.new').depends_on.join() !== now('p3').depends_on.join() && !(now('t.new').depends_on.includes('p3') && now('p3').depends_on.includes('t.new')) && !now('p3').depends_on.includes('p3') && !now('p3').writes.includes('/elsewhere') && !Object.entries(inside.beside).some(([l, o]) => /^solver:p3:/.test(l) && o.some(m => /^solver:t\.new:/.test(m))), JSON.stringify([now('t.new').depends_on, now('p3').depends_on, now('p3').writes]))
    check('look: what a part inside a team owed goes to the part that replaced it, also in the final list of items', inside.res.plan.successItems[0].owner === 't.new', JSON.stringify(inside.res.plan.successItems)) }

  // ── plans made on the way: what a lead's plan may rest on ──
  { const plan = planOf([unit('one', { team: true, difficulty: 'moderate', expected_parts: 2 }), unit('two', { team: true, difficulty: 'moderate', expected_parts: 2, depends_on: ['one'] }), unit('three', { team: true, difficulty: 'moderate', expected_parts: 2 })])
    const lead = (id, needs, more = {}) => planOf([unit('k1', { depends_on: needs }), unit('k2')], more)
    const x = await go(plan, [[/^lead:one/, () => lead('one', [], { shared_data: [{ id: 'prices', what: 'the prices', used_by: ['k1'], source_hint: 'h' }] })], [/^lead:two/, () => lead('two', ['one.k2'])], [/^lead:three/, () => lead('three', ['one.k1'])]])
    check('lead: a part may rest on a part of a team its own team waits for', x.res.plan.scopes.find(s => s.id === 'two.k1').depends_on.join() === 'one.k2' && /- one\.k2 \[verified\]/.test(x.prompts['solver:two.k1:r1']), JSON.stringify(x.res.plan.scopes.find(s => s.id === 'two.k1')))
    check('lead: a need on a unit nobody waits for is dropped with a note, never waited for', x.res.plan.scopes.find(s => s.id === 'three.k1').depends_on.length === 0 && said(x, /three\.k1 needs one\.k1.*starts without/), x.logs.filter(l => /three/.test(l)).join(' | ').slice(0, 400))
    check('lead: data fetched for a team is shown inside that team and nowhere else', x.calls.includes('fetch:one.prices') && /one\.prices/.test(x.prompts['solver:one.k2:r1']) && !/one\.prices/.test(x.prompts['solver:two.k1:r1'] + x.prompts['solver:three.k1:r1']), x.calls.filter(c => /fetch/.test(c)).join(' ')) }

  // ── who may see and reach whom ──
  { const x = await go(planOf([unit('one', { apart: ['two'], difficulty: 'moderate' }), unit('two', { difficulty: 'moderate' }), unit('api', { talks_to: [{ with: 'ui', why: 'the shape of a record' }] }), unit('ui')]))
    const one = x.prompts['solver:one:r1'], c1 = card(one)
    check('apart: units kept apart hear nothing of each other, in both directions', !/- two: two title/.test(one) && /Kept apart from you on purpose[^\n]*: two\./.test(one) && /Kept apart from you on purpose[^\n]*: one\./.test(x.prompts['solver:two:r1']) && !c1.reach.includes('two') && c1.closed.includes('/tmp/run/scopes/two/') && !x.prompts['debunk:one:1'].includes('■ two'))
    check('apart: a part with someone kept apart from it is told that the folder of notes holds theirs too', /open notes by the names above: the whole folder \(board\/\*\) holds theirs too/.test(one) && !/holds theirs too/.test(x.prompts['solver:api:r1']))
    check('lines: units that must agree on something at the same time have an open line, in both directions', /You share something with units that run at the same time: ui \(the shape of a record\)/.test(x.prompts['solver:api:r1']) && /same time: api /.test(x.prompts['solver:ui:r1']))
    check('cards: a checker may not open the maker\'s notes and changes nothing outside the run directory', card(x.prompts['critic:one:r1']).closed.includes('/tmp/run/scopes/one/round-??/worklog.md') && card(x.prompts['critic:one:r1']).writes.length === 0 && card(x.prompts['critic:one:r1']).kind === 'check' && c1.kind === 'make')
    const back = await go(planOf([unit('one', { difficulty: 'moderate' }), unit('two')]), [[/^critic:one:r1$/, () => open()], [/^debunk:one:1$/, () => ({ core_verdict: 'core_holds', core_argument: 'a', fixable_flaws: ['f'], material_flaws: ['f'], checks_run: [], confidence: 0.8 })]])
    const shutTo = l => ['round-01/critique.md', 'debunk/lens-1.md', 'referee/ruling.md'].filter(f => card(back.prompts[l]).closed.some(c => shuts(c, `/tmp/run/scopes/one/${f}`))).length, mind = l => /critique\.md[^\n]*are closed to you: what they found stands here/.test(back.prompts[l])
    check('cards: whoever corrects a result gets the findings, and the reports with the verdict are closed to them; the first maker has nothing of the kind', ['solver:one:r2', 'repair:one'].every(l => shutTo(l) === 3 && mind(l)) && shutTo('solver:one:r1') === 0 && !mind('solver:one:r1'), ['solver:one:r1', 'solver:one:r2', 'repair:one'].map(l => `${l} ${back.prompts[l] ? shutTo(l) : 'missing'}`).join(', '))
    const undone = await go(planOf([unit('one', { difficulty: 'moderate' }), unit('two')]), [[/^debunk:one:1$/, () => ({ core_verdict: 'core_holds', core_argument: 'a', fixable_flaws: ['loses rows', 'slow'], material_flaws: ['loses rows'], checks_run: [], confidence: 0.8 })], [/^repair:one$/, () => claim('half way', { status: 'progress' })]])
    check('repair: one that did not end mended nothing: the flaw it was for is named with the result', res1(undone, 'one').final === 'flawed' && res1(undone, 'one').caveats.includes('loses rows'), JSON.stringify(res1(undone, 'one').caveats))
    check('cards: whoever tests a result is told that only the findings go back', /given your objections word for word, but neither this critique nor your verdict/.test(back.prompts['critic:one:r1']) && /given the text of each material flaw and not your review/.test(back.prompts['debunk:one:1']))
    check('lines: whoever repairs a result may write where its maker could, and corrects the notes the repair makes wrong', card(back.prompts['repair:one']).reach.join() === card(back.prompts['solver:one:r1']).reach.join() && card(back.prompts['repair:one']).reach.includes('two') && /board\/to-\*--from-one--\*\.md\) says what the repair makes wrong, correct the note/.test(back.prompts['repair:one']), JSON.stringify(card(back.prompts['repair:one']).reach))
    check('cards: every agent of a run has one, and it says which run, which seat and which call', Object.entries(x.prompts).every(([l, p]) => card(p).seat === l && card(p).run === '/tmp/run' && /^[0-9a-f]{8}$/.test(card(p).call)))
    const deep = await go(planOf([unit('t', { team: true, difficulty: 'moderate' }), unit('s', { team: true, difficulty: 'moderate', parent: 't' }), unit('p', { parent: 's' }), unit('q', { parent: 's' }), unit('r', { parent: 't' })]), [], 'deep')
    const cp = card(deep.prompts['solver:p:r1'])
    check('lines: a part can write to the units beside it, to every team it is in and to the top, and to nobody else', cp.reach.join() === 'q,s,t,top' && /goes to the team above it: to-t--/.test(deep.prompts['solver:p:r1']), cp.reach.join())
    const two = await go(planOf([unit('n', { team: true, difficulty: 'moderate', talks_to: [{ with: 's', why: 'goods one of them booked for the other' }] }), unit('a', { parent: 'n' }), unit('b', { parent: 'n', apart: ['d'] }), unit('s', { team: true, difficulty: 'moderate' }), unit('c', { parent: 's' }), unit('d', { parent: 's' })]))
    const of = l => card(two.prompts[l]).reach, tells = (l, x) => new RegExp(`has a line to ${x} \\(goods one of them booked[^\\n]*to-${x}--from-`).test(two.prompts[l])
    check('lines: what a team may write to, its parts may too, in both directions; not a part that is kept apart from someone there', of('solver:a:r1').includes('s') && tells('solver:a:r1', 's') && of('critic:a:r1').includes('s') && of('solver:c:r1').includes('n') && tells('solver:c:r1', 'n') && !of('solver:b:r1').includes('s') && !tells('solver:b:r1', 's'), ['solver:a:r1', 'critic:a:r1', 'solver:c:r1', 'solver:b:r1'].map(l => `${l} ${of(l)}`).join(' | '))
    check('lines: a part looks for notes in its name, for answers to its own, and for what outsiders wrote to a team it is in', /list the files named to-p--\*\.md, the answers to your own requests \(reply--to-\*--from-p--\*\.md\) and what someone outside wrote to a team you are in \(to-s--\*\.md, to-t--\*\.md\)/.test(deep.prompts['solver:p:r1']) && cp.teams.join() === 's,t' && !c1.teams && !/wrote to a team you are in/.test(one), JSON.stringify(cp.teams))
    check('team: teams inside teams are joined from the inside out', before(deep, 'debunk:q:1', 'join:s:r1') && before(deep, 'debunk:s:1', 'join:t:r1') && before(deep, 'debunk:r:1', 'join:t:r1') && deep.res.org.tiers === 3, deep.calls.join(' ')) }

  // ── putting a plan in order ──
  { const fix = async (scopes, depth, more) => (await go(planOf(scopes, more), [], depth || 'standard', { planOnly: true })).res
    const of = (r, id) => r.plan.scopes.find(s => s.id === id)
    const a = await fix([unit('x', { parent: 'ghost' }), unit('x'), unit('loop1', { parent: 'loop2' }), unit('loop2', { parent: 'loop1' })])
    check('order: an unknown team, a repeated id and a circle of teams are put right', a.plan.scopes.map(s => s.id).join() === 'x,x-2,loop1,loop2' && !of(a, 'x').parent && a.plan.fixes.length >= 3 && a.plan.scopes.filter(s => s.parent).length <= 1, JSON.stringify(a.plan.fixes))
    const b = await fix([unit('t', { team: true }), unit('p', { parent: 't', depends_on: ['t'] }), unit('q', { parent: 't', writes: ['/repo/q'] })])
    check('order: a part cannot wait for its own team, and a team answers for the files of its parts', !of(b, 'p').depends_on.length && of(b, 't').writes.join() === '/repo/q' && of(b, 't').difficulty === 'moderate')
    const c = await fix([unit('t', { team: true }), unit('p', { parent: 't' }), unit('q', { parent: 't' }), unit('z', { depends_on: ['t'] })], 'quick')
    check('order: more tiers than the run has: the parts move up and one agent puts them together', c.plan.scopes.every(s => !s.parent) && of(c, 't').depends_on.join() === 'p,q' && !of(c, 't').team && c.org.teams === 0, JSON.stringify(c.plan.fixes))
    const d = await fix([unit('m', { seats: [{ who: 'w', approach: 'x' }] }), unit('e', { shape: 'estimate' }), unit('f', { shape: 'find', difficulty: 'hard', seats: ['1', '2', '3', '4', '5'].map(n => ({ who: n, approach: n })) })])
    check('order: seats only where several hands help, enough of them, and not more than add something', !of(d, 'm').seats.length && of(d, 'e').seats.length === 3 && of(d, 'f').seats.length === 3)
    const e = await fix([unit('a1', { apart: ['a2'], depends_on: ['a2'] }), unit('a2')])
    check('order: units cannot be kept apart when one needs the other', !(of(e, 'a1').apart || []).length && e.plan.fixes.some(f => /cannot be kept apart/.test(f)))
    const deep = await fix([unit('w', { team: true }), unit('w1', { parent: 'w', depends_on: ['v1'] }), unit('w2', { parent: 'w', apart: ['v'] }), unit('w3', { parent: 'w', apart: ['v'], depends_on: ['v1'] }), unit('v', { team: true }), unit('v1', { parent: 'v' }), unit('v2', { parent: 'v' })])
    check('order: a need on a part of the other unit counts too, and a sibling with such a need changes nothing', !(of(deep, 'w3').apart || []).length && (of(deep, 'w2').apart || []).join() === 'v')
    const nest = await go(planOf([unit('solo', { apart: ['in'], difficulty: 'moderate' }), unit('box', { team: true, difficulty: 'moderate' }), unit('in', { parent: 'box' }), unit('in2', { parent: 'box' })])), sc = card(nest.prompts['solver:solo:r1'])
    check('apart: a team that holds the other unit is closed as well, but not its other parts', sc.closed.includes('/tmp/run/scopes/in/') && sc.closed.includes('/tmp/run/scopes/box/') && !sc.closed.includes('/tmp/run/scopes/in2/') && !card(nest.prompts['solver:in:r1']).closed.includes('/tmp/run/scopes/box/'))
    const f = await fix([unit('t1', { team: true }), unit('p1', { parent: 't1', depends_on: ['p2'] }), unit('t2', { team: true, depends_on: ['t1'] }), unit('p2', { parent: 't2' })])
    check('order: two teams that would wait for each other are reported, not left to hang', f.plan.fixes.some(x => /p1 needs p2, but t2 already waits for t1/.test(x)) && !of(f, 't1').depends_on.length)
    const again = await go(b.plan, [], 'standard', { planOnly: true })
    check('order: a plan that is in order is not changed again', JSON.stringify(again.res.plan.scopes) === JSON.stringify(b.plan.scopes) && !again.res.plan.fixes.length, JSON.stringify(again.res.plan.fixes))
    const l = await fix([unit('t', { team: true }), unit('p', { parent: 't' })])
    check('checks: a plan that is one team, a team of one part, and extra hands without a reason are reported', l.plan.lint.some(x => /the whole plan is one team/.test(x)) && l.plan.lint.some(x => /team t has one part/.test(x)) && l.plan.lint.some(x => /no reason given for the extra hands on t/.test(x)), JSON.stringify(l.plan.lint))
    const w = await go(planOf([unit('t', { team: true, writes: ['/repo/t'], why: 'too_big' }), unit('u')]), [[/^lead:t$/, () => planOf([unit('in', { writes: ['/repo/t/x'] }), unit('out', { writes: ['/repo/elsewhere', '/repo/t/y'] })])]])
    check('order: the parts a lead plans stay inside the files its team registered', w.res.plan.scopes.find(s => s.id === 't.out').writes.join() === '/repo/t/y' && said(w, /registered paths its team did not/)) }

  // ── the planner of an organisation, and its critic ──
  { const x = await run(engine, 'exhaustive', 'standard', { orgGuide: '/skill/references/organisation.md', allowance: 'about 60% of this week is free and the user wants it used where it helps' })
    check('planner: it designs an organisation from the task, not a company, and says what each unit must know', /15\. The organisation\./.test(x.prompts.planner) && /Do not copy a company/.test(x.prompts.planner) && /\/skill\/references\/organisation\.md/.test(x.prompts.planner) && /You do not solve the task, and you will not judge the result/.test(x.prompts.planner))
    check('planner: a choice several units share is made in the plan, and its critic looks for one left open', /A choice that several units share and anyone could make \(names, a layout, units, a format\) is made in the plan and written out in the statement of each/.test(x.prompts.planner) && /or a choice they share left open/.test(x.prompts['plan-critic:v1']))
    check('planner: it is told how much of the week the user wants used', /about 60% of this week is free/.test(x.prompts.planner))
    check('plan critic: every extra hand must earn its place, and every transfer must be listed', /what would one maker with one checker lose\? If you cannot name it, the extra hands go/.test(x.prompts['plan-critic:v1']) && /is every such transfer listed in depends_on, also across teams/.test(x.prompts['plan-critic:v1']))
    const q = await run(engine, 'exhaustive', 'quick')
    check('planner: a quick run is told that it has one tier', /This run has one tier/.test(q.prompts.planner)) }

  // ── finished work of an earlier launch is not done again ──
  { const plan = planOf([unit('core', { team: true, difficulty: 'moderate', why: 'too_big' }), unit('a', { parent: 'core' }), unit('b', { parent: 'core', depends_on: ['a'] }), unit('solo', { difficulty: 'moderate' }), unit('uses-a', { depends_on: ['a'] })])
    const first = await go(plan)
    const files = { '/tmp/run/replay-1.js': first.results }, replay = ['/tmp/run/replay-1.js']
    const same = await go(plan, [], 'standard', { files, replay })
    check('replay: the same launch again starts no agent and gives the same result', same.calls.length === 0 && same.res.budget.replayed === first.calls.length && same.res.budget.live === 0 && JSON.stringify(same.res.results.map(r => [r.id, r.final, r.claim])) === JSON.stringify(first.res.results.map(r => [r.id, r.final, r.claim])), same.calls.join(' '))
    const slow = await go(plan, [], 'standard', { files, replay, delay: l => (/solo/.test(l) ? 5 : 0) })
    check('replay: it does not depend on the order in which parts finish', slow.calls.length === 0)
    const cut = Object.fromEntries(Object.entries(first.results).filter(([k]) => !/^(join|critic|debunk):core|^synthesizer|^completeness|^answer-check|:uses-a:/.test(k)))
    const rest = await go(plan, [], 'standard', { files: { '/tmp/run/replay-1.js': cut }, replay })
    check('replay: a run that stopped half-way goes on with what is missing and nothing else', rest.calls[0] === 'join:core:r1' && rest.calls.every(c => /^(join|critic|debunk):core|^synthesizer|^completeness|^answer-check|:uses-a:/.test(c)) && rest.res.results.every(r => r.final === 'verified'), rest.calls.join(' '))
    check('replay: what is finished costs nothing, and the expected cost is that of the rest', rest.res.meter.expected < first.res.meter.expected / 1.5 && rest.res.budget.estimate < first.res.budget.estimate, JSON.stringify([rest.res.meter, first.res.meter, rest.res.budget.estimate, first.res.budget.estimate]))
    const changed = clone(plan); changed.scopes[1].statement = 'another reading'
    const redo = await go(changed, [], 'standard', { files, replay })
    check('replay: a part whose input changed runs again, and only what rests on it', redo.calls.includes('solver:a:r1') && !redo.calls.some(c => /:solo:/.test(c)), redo.calls.join(' '))
    // the ceiling is about the agents a launch starts: a stored answer that nobody asks for any more must not raise it (until
    // 24 Dec 2026 a continued run could start as many agents beyond the ceiling shown as had finished before)
    const stale = Object.fromEntries(Object.entries(first.results).map(([k, v]) => [k.slice(0, k.lastIndexOf('|')) + '|00000000', v])), old = { files: { '/tmp/run/replay-1.js': stale }, replay }
    const anew = await go(plan, [], 'standard', old)
    check('replay: a run that is launched again has the ceiling of the first launch, whatever still fits', [same, rest, anew].every(x => x.res.budget.ceiling === first.res.budget.ceiling && !x.res.budget.wrapped) && anew.res.budget.live === first.calls.length, JSON.stringify([first, same, rest, anew].map(x => x.res.budget)))
    const left = planOf([unit('late1', { difficulty: 'moderate' }), unit('late2', { difficulty: 'moderate' })], { established: [{ id: 'solo', title: 'solo', claim: 'c', claim_path: '/x', status: 'verified' }] })
    const price = async x => (await go(left, [], 'standard', { planOnly: true, ...x })).res.cost
    const [bare, with1] = [await price({}), await price(old)]
    check('replay: a continuation costs what its own plan costs, with or without the finished agents of the session before', JSON.stringify([bare.estimate, bare.ceiling]) === JSON.stringify([with1.estimate, with1.ceiling]), JSON.stringify([bare, with1]))
    const never = [[/^critic2?:/, (p, l) => open(+(l.split(':r')[1] || 9))]], most = async x => (await go(planOf(['1', '2', '3', '4', '5', '6'].map(n => unit('n' + n, { difficulty: 'hard' }))), never, 'standard', x)).res.budget
    const [cold, warm] = [await most({ maxPct: 3 }), await most({ maxPct: 3, ...old })]
    check('replay: a typed share holds in a later launch too', cold.wrapped && warm.wrapped && warm.live === cold.live && (await most({ maxAgents: 14, ...old })).live <= 16, JSON.stringify([cold, warm]))
    const broken = await go(plan, [], 'standard', { files: {}, replay })
    check('replay: a file that cannot be read is said and costs only the reuse', said(broken, /could not be read/) && broken.res.results.every(r => r.final === 'verified'))
    const file = await run(engine, 'org', 'standard', { noReflect: true, planData: '/tmp/run/plan.js', files: { '/tmp/run/plan.js': plan }, answers: fine })
    check('plan file: an approved plan is read from its file, however large', file.calls[0] !== 'planner' && file.res.results.length === 5)
    let threw = ''; try { await run(engine, 'org', 'standard', { planData: '/tmp/run/none.js', answers: fine }) } catch (e) { threw = e.message }
    check('plan file: one that cannot be read stops the launch instead of planning anew', /could not be read.*nothing was started/.test(threw), threw) }

  // ── the budget: a share of the week, measured while the run goes on ──
  { const plan = planOf(['1', '2', '3', '4', '5', '6', '7', '8'].map(n => unit('w' + n)))
    const p0 = await go(plan, [], 'standard', { planOnly: true })
    check('budget: the plan is priced in agents and in percent of a week', p0.res.cost.estimate.weeklyPct > 0 && p0.res.cost.ceiling.weeklyPct > p0.res.cost.estimate.weeklyPct && p0.res.cost.ceiling.agents > p0.res.cost.estimate.agents)
    const half = await go(plan, [], 'standard', { planOnly: true, calib: { factor: 0.5 } })
    check('budget: what the surface and the date change goes into the percentage, not into the number of agents', half.res.cost.estimate.agents === p0.res.cost.estimate.agents && Math.abs(half.res.cost.estimate.weeklyPct - p0.res.cost.estimate.weeklyPct / 2) <= 0.1, JSON.stringify([half.res.cost.estimate, p0.res.cost.estimate]))
    const pct = await go(plan, [], 'standard', { planOnly: true, maxPct: 3 })
    check('budget: a ceiling given as a share of the week is kept as that share', pct.res.cost.ceiling.weeklyPct === 3 && pct.res.cost.ceiling.agents < p0.res.cost.ceiling.agents, JSON.stringify(pct.res.cost.ceiling))
    // agents turn out twice as dear as expected: the ceiling in agents comes down, so that the share holds
    const dear = await go(plan, [], 'standard', { maxPct: 4, office: (l, n) => (n >= 8 ? { spent: n * 0.35, n, week: 40 } : null) })
    check('budget: when agents are dearer than expected the number of agents comes down and the share of the week holds', said(dear, /times the share of the week that was expected/) && dear.res.budget.agents < pct.res.cost.ceiling.agents && dear.res.meter.measured !== null && dear.res.meter.weekUsed === 40, JSON.stringify([dear.res.budget, dear.res.meter]))
    const cheap = await go(plan, [], 'standard', { maxPct: 3, office: (l, n) => ({ spent: n * 0.03, n, week: 40 }) })
    check('budget: when they are cheaper it goes up, within the same share', cheap.res.budget.agents > dear.res.budget.agents && cheap.res.results.every(r => r.final === 'verified'), JSON.stringify([cheap.res.budget, cheap.res.meter]))
    const typed = await go(plan, [], 'standard', { maxAgents: 12, office: (l, n) => ({ spent: n * 0.03, n, week: 40 }) })
    check('budget: a ceiling typed as a number of agents stays that number', typed.res.budget.ceiling === 12 && typed.res.budget.agents <= 14)
    const full = await go(plan, [], 'standard', { office: (l, n) => ({ spent: n * 0.1, n, week: n > 6 ? 97 : 60 }) })
    check('budget: at 97% of the week the run wraps up with what it has', full.res.stoppedForBudget === true && /97% of the weekly allowance/.test(full.res.budget.why) && full.calls.includes('synthesizer') && full.calls.length < 20, full.calls.join(' '))
    check('budget: what the office adds to a hand-in does not reach other agents', !Object.values(cheap.prompts).some(p => /_office/.test(p))) }
  // ── trial sessions: what a part starts itself to try out what it makes (v6.3) ──
  { const pool = { trials: { bin: '/tmp/run/bin', places: 8, before: 0 } }, asks = more => planOf([unit('a'), unit('t', { trials: { sessions: 40, minutes: 30, in_a_row: 2, ...more } }), ...['b', 'c', 'd'].map(n => unit(n, { depends_on: ['t'] }))], { success_items: [{ id: 'S1', item: 'i', owner: 'a' }] })
    const price = async (plan, extra = pool) => (await go(plan, [], 'standard', { planOnly: true, ...extra })).res, plain = asks(), near = (x, y, by = 0.11) => Math.abs(x - y) <= by
    plain.scopes.forEach(x => { delete x.trials })
    const [some, none, heavy, row, bare, typed] = [await price(asks()), await price(plain), await price(asks({ heavy: true })), await price(asks({ in_a_row: 20 })), await price(asks(), {}), await price(asks(), { ...pool, maxPct: 20 })]
    const brief = await price(asks({ sessions: 100, minutes: 0.2 }))      // sessions of a few seconds: their start is most of what they cost
    check('trials: they are priced by the start and the minute, shown apart, and have room of their own in the ceiling', JSON.stringify(some.cost.trials) === JSON.stringify({ sessions: 40, hours: 20, weeklyPct: 8.5, places: 8 }) && near(brief.cost.trials.weeklyPct, 0.44, 0.06) && near(some.cost.estimate.weeklyPct - none.cost.estimate.weeklyPct, 8.5) && near(some.cost.ceiling.weeklyPct - none.cost.ceiling.weeklyPct, 12.8) && some.cost.ceiling.agents === none.cost.ceiling.agents && none.cost.trials === undefined, JSON.stringify([some.cost, none.cost, brief.cost.trials]))
    const longer = x => x.cost.minutes[0] - none.cost.minutes[0]
    check('trials: the time counts how many work side by side and how many wait for each other', near(longer(some), 150, 2) && near(longer(heavy), 600, 2) && near(longer(row), 600, 2) && near(longer(bare), 210, 2), JSON.stringify([some, heavy, row, bare].map(longer)))
    check('trials: a ceiling the user set holds for agents and trials together', typed.cost.ceiling.weeklyPct === 20 && typed.cost.ceiling.agents < (await price(plain, { ...pool, maxPct: 20 })).cost.ceiling.agents)
    check('trials: code says when parts wait behind hours of them', some.plan.lint.some(x => /^3 parts wait while t runs about 4 hour\(s\) of trials/.test(x)) && !none.plan.lint.some(x => /of trials/.test(x)), some.plan.lint.join(' | '))
    const x = await go(asks(), [], 'standard', pool), h = await go(asks({ heavy: true }), [], 'standard', pool), old = await go(asks())
    check('trials: the maker of such a part is told of the pool, how many it was planned with, and to set no limit of its own', /PATH="\/tmp\/run\/bin:\$PATH"[^\n]*set no limit of your own[^\n]*about 40 here, of about 30 minutes each/.test(x.prompts['solver:t:r1']) && !/run's pool/.test(x.prompts['solver:a:r1']))
    check('trials: its checkers use the same pool', /run's pool/.test(x.prompts['critic:t:r1']) && !/The plan expects about/.test(x.prompts['critic:t:r1']) && !/run's pool/.test(x.prompts['critic:a:r1']))
    check('trials: sessions that build or run tests get the room of four', /PATH="\/tmp\/run\/bin\/heavy:\$PATH"/.test(h.prompts['solver:t:r1']))
    check('trials: without the launcher nobody is told of a pool', !Object.values(old.prompts).some(p => /run's pool/.test(p)))
    const other = await go(asks(), [], 'standard', { trials: { bin: '/tmp/run/bin', places: 3, before: 5 } })
    check('trials: a machine with another number of places changes no prompt, so no finished agent runs again', Object.keys(x.prompts).every(l => x.prompts[l] === other.prompts[l]), Object.keys(x.prompts).filter(l => x.prompts[l] !== other.prompts[l]).join(' '))
    const line = async places => (await price(asks({ sessions: 30, minutes: 30 }), { trials: { ...pool.trials, places } })).plan.lint.filter(l => /of trials/.test(l)).join('|')
    check('trials: what the checker of a plan reads about them is the same on every machine', !!(await line(2)) && await line(2) === await line(12), await line(2))
    const used = (eq, more = {}) => go(asks(), [], 'standard', { ...pool, ...more, office: (l, n) => ({ spent: n * 0.1, n, week: 10, trials: eq }) })
    const within = await used(60), beyond = await used(200), before = await used(110, { maxPct: 20, trials: { ...pool.trials, before: 100 } })
    check('trials: what they use within their room costs no agent; what goes beyond it comes out of the agents\' part, and the run wraps up in time', !within.res.budget.wrapped && within.res.meter.trials === 12 && within.res.meter.trialsExpected === 8.52 && within.res.meter.trialAgents === 42.6 && beyond.res.budget.wrapped && said(beyond, /trial sessions 27\.2% more than there was room for/) && beyond.calls.includes('synthesizer'), JSON.stringify([within.res.meter, within.res.budget, beyond.res.meter, beyond.res.budget]))
    check('trials: a ceiling set for what is left counts from there', !before.res.budget.wrapped && before.res.meter.trials === 2, JSON.stringify([before.res.meter, before.res.budget]))
    const late = await go(asks(), [], 'standard', { ...pool, office: (l, n) => ({ spent: 0.001, n, week: 10, trials: n > 7 ? 2000 : 0 }) })      // the agents' own rate stands at its lowest from the first reading on
    check('trials: they move the ceiling also when the agents cost what they did before', late.res.budget.wrapped && late.logs.filter(l => /times the share of the week/.test(l)).length === 2, JSON.stringify([late.res.meter, late.res.budget, late.logs.filter(l => /times the share/.test(l))]))
    const forty = eq => go(asks(), [], 'standard', { ...pool, maxAgents: 40, office: (l, n) => ({ spent: n * 0.1, n, week: 10, trials: eq }) }), [calm, wild] = [await forty(50), await forty(5000)]
    check('trials: with a ceiling typed as a number of agents, what they take beyond their room counts as so many agents, and it is said', calm.res.budget.ceiling === 40 && !calm.res.budget.wrapped && wild.res.budget.wrapped && wild.calls.includes('synthesizer') && said(wild, /trial sessions took [\d.]+% of a week more than there was room for, as much as \d+ agents of this run; its ceiling of 40 agents is now \d+/), JSON.stringify([calm.res.budget, wild.res.budget]))
    const broad = more => planOf(['1', '2', '3', '4'].map(n => unit('t' + n, { trials: { sessions: 40, minutes: 30, in_a_row: 1, ...more } }))), [wide, stout] = [await price(broad()), await price(broad({ heavy: true }))]
    check('trials: parts side by side share the places: the time is that of all their sessions together', wide.cost.minutes[0] >= 600 && stout.cost.minutes[0] >= 2400 && wide.cost.minutes[0] < 700 && stout.cost.minutes[0] < 2600, JSON.stringify([wide.cost.minutes, stout.cost.minutes]))
    const flawed = [[/^debunk:t:1/, () => ({ core_verdict: 'core_holds', core_argument: 'a', material_flaws: ['too short'], fixable_flaws: ['too short'], checks_run: [], confidence: 0.8 })]], mended = await go(asks(), flawed, 'standard', pool)
    check('trials: the reviewer and whoever repairs the part use the pool too', ['debunk:t:1', 'repair:t'].every(l => /run's pool/.test(mended.prompts[l] || '')) && !/run's pool/.test(mended.prompts['debunk:a:1']), mended.calls.join(' '))
    const est = await go(planOf([unit('a'), unit('e', { shape: 'estimate', difficulty: 'moderate', why: 'w', trials: { sessions: 30, minutes: 5, in_a_row: 1 } })]), [], 'standard', pool)
    check('trials: so do seats, who are told the figure is for all of them, and the joiner', /about 30 from all of you together/.test(est.prompts['seat:e:r1:1']) && /run's pool/.test(est.prompts['join:e:r1']) && !/The plan expects about/.test(est.prompts['join:e:r1']), est.calls.join(' '))
    // a team whose parts are planned later has the figure for all of them; when a part has one of its own, that one counts
    const crew = (more, parts = []) => planOf([unit('a'), unit('t', { team: true, difficulty: 'moderate', why: 'too_big', expected_parts: 3, trials: { sessions: 60, minutes: 20, in_a_row: 2 }, ...more }), ...parts, unit('z', { depends_on: ['t'] })])
    const lead = [[/^lead:t$/, () => planOf([unit('p1', { trials: { sessions: 60, minutes: 20, in_a_row: 2 } }), unit('p2')])]], eats = { office: (l, n) => ({ spent: n * 0.1, n, week: 10, trials: n > 6 ? 42 : 0 }) }
    const known = await go(crew(), lead, 'standard', { ...pool, ...eats }), both = await price(crew({}, [unit('p1', { parent: 't', trials: { sessions: 10, minutes: 6, in_a_row: 1 } }), unit('p2', { parent: 't' })]))
    check('trials: a team its lead plans later can carry the figure for its parts; it is in the price, the lead is told, and the run is not cut short by them', (await price(crew())).cost.trials.sessions === 60 && /room for about 60 trial sessions of about 20 minutes/.test(known.prompts['lead:t']) && !known.res.budget.wrapped && known.res.skipped.length === 0 && known.res.meter.trialsExpected === 8.58, JSON.stringify([known.res.meter, known.res.budget, known.res.skipped]))
    check('trials: the figure of a team does not count beside those of its parts', both.cost.trials.sessions === 10, JSON.stringify(both.cost.trials))
    let stage = 0
    const stages = await go(planOf([unit('a'), unit('t', { trials: { sessions: 60, minutes: 20, in_a_row: 2 } })], { horizon: 'multi_layer' }), [[/^strategist/, () => (stage++ ? { decision: 'stop', reasoning: 'r' } : { decision: 'next_layer', reasoning: 'r', next_goal: 'g', carry_forward: 'c' })], [/planner/, () => planOf([unit('q'), unit('w')])]], 'deep', { ...pool, ...eats })
    check('trials: what was expected is what the user was shown, also when the last plan of the run is another one', stages.calls.some(c => /^L2:/.test(c)) && stages.res.meter.trialsExpected === 8.58 && stages.res.meter.trialAgents === 42.9, JSON.stringify(stages.res.meter))
    // on a continued run only what is left of them is still to be paid for
    const half = await go(asks(), [], 'standard', pool), rest = more => price(asks(), { ...pool, ...more }), all = (await rest({ maxPct: 20 })).cost.trials.weeklyPct
    const left = (await rest({ maxPct: 20, files: { r: Object.fromEntries(Object.entries(half.results).filter(([k]) => /:t:|:a:/.test(k))) }, replay: ['r'] })).cost
    check('trials: on a continued run those of finished parts are no longer in the price', all === 8.5 && left.trials === undefined, JSON.stringify(left))
    // a measurement that registers no files and waits for nothing is exploration to code: whoever plans it is told what that does
    const w = (id, needs) => unit(id, { writes: ['/repo/' + id], depends_on: needs }), beside = needs => planOf([w('core', []), unit('measure', { depends_on: needs, trials: { sessions: 60, minutes: 20, in_a_row: 2 } }), ...['1', '2', '3'].map(n => w('c' + n, ['core']))], { success_items: [{ id: 'S1', item: 'i', owner: 'core' }] })
    const [first, second] = [(await price(beside([]))).plan.lint, (await price(beside(['core']))).plan.lint].map(xs => xs.filter(l => /of trials/.test(l)).join('|'))
    check('trials: a long measurement that every change of files would wait for is named, with the way out; one that waits for the skeleton is fine', /^4 parts wait while measure runs[^|]*it counts as exploration and every part that changes files waits for it\. Unless its result decides what they change, let it depend on the first part/.test(first) && second === '', first + ' || ' + second)
    const idle = await price(planOf([unit('a'), unit('b'), unit('c', { depends_on: ['a'] })], { rethink_after: ['a', 'b'] }))
    check('look: code names a change point that nobody waits for', idle.plan.lint.some(l => /^b stand\(s\) in rethink_after and no part waits for it/.test(l)) && !idle.plan.lint.some(l => /^a[, ]/.test(l)), idle.plan.lint.join(' | ')) }

  // ── what the plan settled for all parts reaches the parts that are added later (v6.3) ──
  { const x = await go(planOf([unit('a'), unit('b', { depends_on: ['a'] })], { rethink_after: ['a'], integration_notes: 'every part hands in a page called NOTES' }))
    check('added parts: whoever adds one knows how the whole was meant to fit together', ['rethink:top', 'completeness:1'].every(l => /HOW THE PLAN MEANT THE WHOLE TO FIT TOGETHER: every part hands in a page called NOTES\nWhat of this concerns a part you add or change goes into its statement/.test(x.prompts[l])), x.calls.join(' '))
    check('requests: one that shows a finished result to be wrong becomes work for a part', /requests to a finished part that have no reply/.test(x.prompts['rethink:top']) && /add a part that puts it right and registers the files concerned/.test(x.prompts['rethink:top']) && /one new scope that registers the files concerned settles all such requests/.test(x.prompts['completeness:1']) && /whoever looks at the plan next has a part put it right/.test(x.prompts['solver:a:r1'])) }
  // the budget ends inside a team: the parts are kept, not joined, and named as open
  { const plan = planOf([unit('t', { team: true, difficulty: 'moderate', why: 'too_big', critical: true }), ...['1', '2', '3', '4', '5'].map(n => unit('p' + n, { parent: 't' })), unit('u')])
    const x = await go(plan, [], 'standard', { maxAgents: 9 })
    check('budget: a team that could not finish is not joined; its finished parts are kept and shown, the rest is open', !x.calls.some(c => /^join:t/.test(c)) && res1(x, 't').final === 'not_started' && x.res.results.some(r => r.parent === 't' && ['verified', 'unreviewed'].includes(r.final)) && /HANDOFF/.test(x.prompts.synthesizer) && /part of t/.test(x.prompts.synthesizer), x.calls.join(' ') + ' ' + res1(x, 't').final)
    check('budget: what the parts of a critical team need is kept back from the moment the team starts, also before they are planned', !x.calls.includes('solver:u:r1') && x.res.skipped.includes('u'), x.calls.join(' '))
    const lead = await go(planOf([unit('t', { team: true, difficulty: 'moderate', why: 'too_big', critical: true, expected_parts: 5 }), unit('u')]), [], 'standard', { maxAgents: 14 })
    check('budget: the same for a team its lead has not planned yet', !lead.calls.includes('solver:u:r1') && lead.calls.includes('lead:t'), lead.calls.join(' ')) }

  // ── too many requests at the same moment is not a used-up allowance ──
  { const plan = planOf([unit('a'), unit('b')])
    const x = await go(plan, [], 'standard', { busy: { 'solver:a:r1': 2 } })
    check('busy: an agent refused because too many run at once waits and is started again', x.calls.filter(c => c === 'solver:a:r1').length === 3 && x.logs.filter(l => /^WAIT/.test(l)).join() === 'WAIT 60000,WAIT 120000' && res1(x, 'a').final === 'verified' && !x.res.paused)
    const y = await go(plan, [], 'standard', { busy: { 'solver:a:r1': 99 } })
    check('busy: when that does not help the run pauses, and can be resumed', y.calls.filter(c => c === 'solver:a:r1').length === 4 && !!y.res.paused) }

  // ── what an agent assumed because nobody could be asked ──
  { const x = await go(planOf([unit('a'), unit('b')]), [[/^solver:a:/, () => claim('a claim', { assumptions: ['the year is 2026'] })]])
    check('assumptions: they reach the checker, the synthesis and the record', /Taken for granted[^\n]*the year is 2026/.test(x.prompts['critic:a:r1']) && /taken for granted \(nobody could be asked\): the year is 2026/.test(x.prompts.synthesizer) && res1(x, 'a').assumptions.join() === 'the year is 2026') }

  // ── a schema larger than 4,096 characters without its descriptions is refused by the host in auto mode (from February 2027) ──
  { const seen = {}
    for (const s of ['exhaustive', 'race', 'multi', 'saturate']) Object.assign(seen, (await run(engine, s, 'deep', { answerIssues: [{ id: 'A1', kind: 'wrong', quote: 'q', record: 'r', correction: 'c' }] })).schemas)
    Object.assign(seen, (await go(planOf([unit('t', { team: true, difficulty: 'moderate' }), unit('f', { shape: 'find', difficulty: 'moderate' }), unit('u'), unit('v', { depends_on: ['u'] })], { rethink_after: ['u'] }))).schemas)
    const strip = v => (Array.isArray(v) ? v.map(strip) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).filter(([k, x]) => !(k === 'description' && typeof x === 'string')).map(([k, x]) => [k, strip(x)])) : v)
    const large = Object.entries(seen).map(([l, s]) => [l, JSON.stringify(strip(s)).length]).filter(([, n]) => n > 4096)
    check('schemas: none is larger than the host takes', Object.keys(seen).length > 25 && !large.length, large.join(' ')) }
}
