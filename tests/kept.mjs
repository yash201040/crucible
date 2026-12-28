// What one agent found or made reaches the next, whatever happens on the way: a finding in odd words, a dead agent, an
// attempt that was not kept, a part that was never started, a stage that never came. Called from run.mjs; no model is
// called. Every check here failed on the engine as it was before the review of 24 December 2026.
import fs from 'fs'
import { run } from './mock.mjs'
import { unit, planOf } from './organisation.mjs'

const clone = x => JSON.parse(JSON.stringify(x))
const claim = (text, more = {}) => ({ status: 'claim', claim: text, assertions: [`${text}: fact one`], provenance: 'computed', evidence: [{ kind: 'executed', detail: 'd', where: 'w' }], acceptance: [], objection_responses: [], avenues: [], boundary_issues: [], confidence: 0.8, ...more })
const holds = { verdict: 'unrefuted', attack_surfaces: ['A1'], objections: [], checks_run: [{ check: 'c', executed: true, independent_method: true, kind: 'ran', result: 'r' }], integrity_ok: true, integrity_violation: '', exhaustion: { accept: false, untried_avenues: [] } }
const obj = (id, more = {}) => ({ id, severity: 'major', blocks_acceptance: true, status: 'confirmed', where: 'w', class: 'behaviour', issue: `wrong ${id}`, evidence: 'e', failing_check: 'f', ...more })
const major = (...o) => ({ ...holds, verdict: 'major_issues', objections: o })
const fatal = (...o) => ({ ...holds, verdict: 'refuted', objections: o.map(x => ({ ...x, severity: 'fatal' })) })
const reviewed = { core_verdict: 'core_holds', core_argument: 'arg', fixable_flaws: [], material_flaws: [], checks_run: ['x'], confidence: 0.7 }
const refuted = text => [{ ...reviewed, core_verdict: 'core_refuted', core_argument: text }, { per_refutation: [{ n: 1, verdict: 'DISAGREE_CONCERN', basis: 'b' }], refutation_stands: false, reasoning: 'r' }]
const met = () => ({ task_satisfied: true, reasoning: '', new_scopes: [] })
const fine = [[/^(solver|repair):/, (p, l) => claim(`${l} claim`)], [/^critic2?:/, () => holds], [/^debunk:/, () => reviewed]]

export async function nothingLost(engine, check) {
  const go = (plan, answers = [], depth = 'standard', extra = {}) => run(engine, 'org', depth, { noReflect: true, ...(plan ? { plan: clone(plan) } : {}), answers: [...answers, ...fine], ...extra })
  const of = (x, id) => x.res.results.find(r => r.id === id) || {}
  const said = (x, re) => x.logs.some(l => re.test(l))
  const block = (x, id) => (x.prompts.synthesizer.match(new RegExp(`### ${id}:[\\s\\S]*?(?=\\n### |\\n\\n)`)) || [''])[0]

  // ── findings in words that look like "none" ──
  { const flaw = text => [/^debunk:a/, () => ({ ...reviewed, material_flaws: [text] })]
    const real = ['No rollback on failure', 'Nothing checks the signature', 'None of the tests cover the error path', 'No evidence was given for the central number', 'No issues with the parser, but the writer loses the last row']
    const none = ['none', 'N/A', 'No issues found.', 'No material or minor flaws', 'None: all twelve were checked', 'No integrity violations were found']
    const start = async t => (await go(planOf([unit('a'), unit('b')]), [flaw(t)])).calls.includes('repair:a')
    const a = await Promise.all(real.map(start)), b = await Promise.all(none.map(start))
    check('words: a flaw that starts with "No", "None" or "Nothing" is a flaw', a.every(Boolean), real.filter((_, i) => !a[i]).join(' | '))
    check('words: "none" in any of its forms is no flaw', !b.some(Boolean), none.filter((_, i) => b[i]).join(' | '))
    const rows = ['Null pointer in parse() on an empty header', 'No rate limit on /login', 'Nothing validates the redirect']
    const x = await go(planOf([unit('f', { shape: 'find', difficulty: 'moderate', why: 'w' }), unit('u')]), [[/^seat:f:r1:1/, () => ({ rows: rows.map(text => ({ text, where: 'x:1', evidence: 'e', kind: 'cited' })), summary: 's', not_covered: [] })]])
    check('words: items a finder reports in such words reach the joiner', rows.every(t => x.prompts['join:f:r1'].includes(t))) }

  // ── agents that die ──
  { const x = await go(planOf([unit('a', { difficulty: 'hard' }), unit('b', { depends_on: ['a'] })]), [[/^critic:a:r1/, () => null]])
    check('dead attacker: the work is kept as a best attempt nobody has checked, and its failure is on record', of(x, 'a').final === 'unconverged' && of(x, 'a').kept.round === 1 && /round-01/.test(of(x, 'a').claimPath) && x.res.failedAgents.some(f => f.label === 'critic:a:r1') && /AGENTS THAT FAILED[^\n]*critic:a:r1/.test(x.prompts.synthesizer))
    const y = await go(planOf([unit('q', { shape: 'settle', difficulty: 'moderate', why: 'w' }), unit('u')]), [
      [/^seat:q:r1:1/, () => ({ rows: [{ text: 'it works', where: 'p1', evidence: 'e', kind: 'cited', side: 'for', origin: 'Study A' }], summary: 's', not_covered: [] })], [/^seat:q:r1:2/, () => null]])
    check('dead collector: joiner and checker are told that one side was not covered', ['join:q:r1', 'critic:q:r1', 'debunk:q:1'].every(l => /came back with nothing: its way in was not covered/.test(y.prompts[l])))
    const lone = await go(planOf([unit('t', { team: true, difficulty: 'moderate', why: 'w' }), unit('a', { parent: 't' }), unit('b', { parent: 't' }), unit('d', { parent: 't' }), unit('u')]), [
      [/^solver:a:/, () => claim('a found the key number 42', { boundary_issues: [{ kind: 'coupled', blocks_correctness: true, other_scopes: ['b'], detail: 'shares state with b' }] })],
      [/^completeness:t$/, () => ({ task_satisfied: false, reasoning: 'they belong together', new_scopes: [unit('ab', { supersedes: ['a', 'b'] })] })], [/^solver:t\.ab/, () => null]])
    check('replacement that died: the finished parts it was to replace stand again and reach the joiner', !of(lone, 'a').supersededBy && lone.prompts['join:t:r1'].includes('key number 42') && said(lone, /did not come to a usable result: a stands as it was/)) }

  // ── who answers for an item of the success definition ──
  { const x = await go(planOf([unit('a'), unit('b'), unit('c')], { success_items: [{ id: 'S1', item: 'one works', owner: 'a', quote: '' }] }), [
      [/^completeness:/, (p, l, calls) => (calls.some(c => /:ab/.test(c)) ? met() : { task_satisfied: false, reasoning: 'r', new_scopes: [unit('ab', { supersedes: ['a', 'b'] })] })]])
    check('replacement: it is held to the items of the parts it replaces', /S1: one works/.test(x.prompts['solver:ab:r1']) && x.res.plan.successItems[0].owner === 'ab' && /- S1 \(owner: ab\)/.test(x.prompts.synthesizer)) }

  // ── the repair after the review ──
  { const x = await go(planOf([unit('a', { statement: 'THE STATEMENT: three formats', success_criterion: 'CRITERION: csv, json, xml', writes: ['/repo/src'] }), unit('b')]), [
      [/^solver:a:/, () => claim('ORIGINAL CLAIM: csv, json and xml', { files_changed: ['/repo/src/p.js'] })], [/^debunk:a/, () => ({ ...reviewed, fixable_flaws: ['a BOM is rejected'], material_flaws: ['a BOM is rejected'] })],
      [/^repair:a/, () => claim('NEW CLAIM: csv', { files_changed: ['/repo/src/p.js', '/repo/OTHER/c.js'], assumptions: ['xml is not needed'] })], [/^repair-check:a/, () => ({ repaired: true, core_still_holds: true, remaining_flaws: [], remaining_material: [], note: '' })]])
    const p = x.prompts['repair-check:a'], a = of(x, 'a')
    check('repair: its checker knows the statement, the criterion, the claim before and the files', ['THE STATEMENT', 'CRITERION', 'ORIGINAL CLAIM', '/repo/OTHER/c.js', 'contract.md'].every(t => p.includes(t)))
    check('repair: a change outside the registered paths is found by code and keeps the result from being verified', a.final === 'flawed' && a.writeBreaches.includes('/repo/OTHER/c.js') && a.filesChanged.length === 2 && a.assumptions.includes('xml is not needed') && a.caveats.some(c => /outside the paths/.test(c))) }

  // ── small points are mended by a repair that runs anyway, and none is lost ──
  { const point = (id, issue, more = {}) => obj(id, { severity: 'minor', blocks_acceptance: false, where: 'page.html:106', issue, failing_check: `grep ${id} page.html`, ...more })
    const plan = planOf([unit('a', { difficulty: 'moderate' }), unit('b')])
    const found = [[/^critic:a/, () => ({ ...holds, verdict: 'minor_issues', objections: [point('o1', 'the word only is wrong'), point('o2', 'an assumption is not named'), point('o3', 'a file of b is missing', { class: 'out_of_part', owner: 'b' })] })],
      [/^debunk:a:1/, () => ({ ...reviewed, fixable_flaws: ['the total is wrong', 'a date is missing', 'a unit is missing'], material_flaws: ['the total is wrong'] })],
      [/^debunk:a:2/, () => ({ ...reviewed, core_verdict: 'core_refuted', core_argument: 'arg', fixable_flaws: ['the heading should say 268'], material_flaws: ['268, not 21'] })],
      [/^appeal:a/, () => ({ per_refutation: [{ n: 1, verdict: 'DISAGREE_EVIDENCE', basis: 'b' }], refutation_stands: false, flaws_standing: [], reasoning: 'r' })]]
    const check1 = more => [/^repair-check:a/, () => ({ repaired: true, core_still_holds: true, remaining_flaws: [], remaining_material: [], note: '', ...more })]
    const x = await go(plan, [...found, check1({ points_left: [2, 4] })]), a = of(x, 'a'), told = x.prompts['repair:a'], asked = x.prompts['repair-check:a'], has = (y, t) => y.caveats.some(c => c.includes(t))
    const list = ['1. the word only is wrong (page.html:106) Check: grep o1 page.html', '2. an assumption is not named', '3. a date is missing', '4. a unit is missing']
    check('small points: a repair that runs anyway is given them, and its checker the same list', list.every(t => told.includes(t) && asked.includes(t)) && /points_left/.test(asked), (told.match(/Smaller points[\s\S]{0,900}/) || ['no list'])[0])
    check('small points: not what lies with another part, nor the reading of a reviewer whose refutation fell', !/a file of b is missing/.test(told.split('Smaller points')[1]) && !/268/.test(told))
    check('small points: what the check finds mended is gone, the rest stays with the result', a.final === 'contested' && a.open.map(o => o.id).join() === 'o2,o3' && !has(a, 'a date is missing') && has(a, 'a unit is missing') && has(a, 'the heading should say 268') && has(a, 'did not confirm it: 268, not 21') && a.repairLeft.points.join() === '4,2', JSON.stringify([a.final, a.open.map(o => o.id), a.caveats, a.repairLeft]))
    const kept = async more => of(await go(plan, [...found, check1(more)]), 'a'), all = y => y.open.length === 3 && has(y, 'a date is missing') && has(y, 'a unit is missing')
    check('small points: all of them stand when the check says nothing of them, or the repair is not kept', all(await kept({})) && all(await kept({ repaired: false, points_left: [] })) && all(await kept({ core_still_holds: false, points_left: [] })))
    const none = await go(plan, [found[0], [/^debunk:a/, () => ({ ...reviewed, fixable_flaws: ['a date is missing'] })]])
    check('small points: they start no repair by themselves', !none.calls.some(c => /^repair/.test(c)) && of(none, 'a').final === 'verified' && of(none, 'a').open.length === 3 && has(of(none, 'a'), 'a date is missing')) }

  // ── the files hold a version that is not the one kept ──
  { const rounds = [/^solver:w:r(\d+)/, (p, l) => claim(`version of round ${l.split(':r')[1]}`, { files_changed: ['/repo/src/a.js'] })]
    const plan = planOf([unit('w', { writes: ['/repo/src'], difficulty: 'moderate' }), unit('after', { depends_on: ['w'] })])
    const cannot = [/^put-back:/, () => ({ restored: false, how: 'its patch does not apply' })], worse = [/^critic:w:/, (p, l) => { const r = +l.split(':r')[1]; return r <= 2 ? major(obj('o' + r)) : fatal(obj('z' + r)) }]
    const x = await go(plan, [rounds, worse, cannot])
    const last = x.calls.filter(c => /^solver:w/.test(c)).pop().split(':r')[1].padStart(2, '0'), kept = String(of(x, 'w').kept.round).padStart(2, '0')
    const told = t => new RegExp(`hold the work of \\S*round-${last}, which is not the version that is kept: that one is in \\S*round-${kept}`).test(t)
    check('files: after attempts that were not kept, the next part and the synthesizer are told whose work the files hold', last !== kept && told(x.prompts['solver:after:r1']) && told(block(x, 'w')), `${last} ${kept}`)
    check('files: every version of a part that changes files is saved as a patch', /files\.patch/.test(x.prompts['solver:w:r1']) && !/files\.patch/.test(x.prompts['solver:after:r1'].split('Results of prerequisite scopes')[0]))
    const flawed = [/^debunk:w/, () => ({ ...reviewed, material_flaws: ['f'], fixable_flaws: ['f'] })], worseRepair = [[/^repair:w/, () => claim('REPAIRED', { files_changed: ['/repo/src/b.js'] })], [/^repair-check:w/, () => ({ repaired: false, core_still_holds: false, remaining_flaws: [], remaining_material: [], note: 'broken' })]]
    const y = await go(plan, [rounds, flawed, ...worseRepair, cannot])
    check('files: the same after a repair that was not kept', /hold the work of \S*debunk\/repair, which is not the version/.test(y.prompts['solver:after:r1']) && of(y, 'w').filesChanged.includes('/repo/src/b.js'))
    const z = await go(plan, [rounds])
    check('files: nothing is said when they hold the kept version', !/hold the work of/.test(z.prompts['solver:after:r1'] + z.prompts.synthesizer))
    // ... and a small agent puts the kept version back (found by a run's own review on 2026-12-24: the page of a rejected repair stayed)
    const quiet = v => !/hold the work of/.test(v.prompts['solver:after:r1'] + v.prompts.synthesizer), before = (v, a, b) => v.calls.indexOf(a) >= 0 && v.calls.indexOf(a) < v.calls.indexOf(b)
    const u = await go(plan, [rounds, flawed, ...worseRepair]), up = u.prompts['put-back:w:repair'] || '', v = await go(plan, [rounds, worse]), vp = v.prompts['put-back:w'] || ''
    check('files: a repair that was not kept is taken out of the files again, before anyone builds on them', quiet(u) && before(u, 'put-back:w:repair', 'solver:after:r1') && /In them now: the work of \S*debunk\/repair\n/.test(up) && /To be put back: the work of \S*round-01\n/.test(up) && /\/repo\/src\/b\.js/.test(up) && of(u, 'w').final === 'contested', up.slice(0, 900))
    check('files: the same after attempts that were not kept', quiet(v) && before(v, 'put-back:w', 'solver:after:r1') && new RegExp(`To be put back: the work of \\S*round-${kept}\n`).test(vp), vp.slice(0, 900))
    const seat = JSON.parse(/\nCRUCIBLE-SEAT (\{.*\})$/.exec(up)[1])
    check('files: whoever puts them back may write where that part may, and is a small agent', seat.kind === 'make' && seat.unit === 'w' && seat.writes.join() === '/repo/src' && (await go(plan, [rounds, flawed, ...worseRepair], 'standard', { routing: JSON.parse(fs.readFileSync(new URL('../routing.json', import.meta.url), 'utf8')).profiles.thorough })).models['put-back:w:repair'] !== 'opus', JSON.stringify(seat))
    // the winner of several attempts is what the reviewers find in the files
    const early = await go(planOf([unit('w', { writes: ['/repo/src'], difficulty: 'hard' }), unit('after', { depends_on: ['w'] })]), [rounds, [/^critic:w:r1$/, () => major(obj('o1'))], [/^critic:w:r2$/, () => major(obj('o1'), obj('o2'))], [/^referee:w/, () => ({ rulings: [{ id: 'o1', ruling: 'caveat', check_executed: true, basis: 'b' }, { id: 'o2', ruling: 'caveat', check_executed: true, basis: 'b' }], repairable: true, notes: '' })]])
    check('files: the reviewers find the version they review', !early.calls.includes('debunk:w:1') || String(of(early, 'w').kept.round) === '2' || before(early, 'put-back:w', 'debunk:w:1'), early.calls.join(' '))
    const good = await go(plan, [rounds, flawed, [/^repair:w/, () => claim('REPAIRED: the wording only')], [/^repair-check:w/, () => ({ repaired: true, core_still_holds: true, remaining_flaws: [], remaining_material: [], note: '' })]])
    check('files: nothing is put back after a repair that was kept, also when it changed no further file', !good.calls.some(c => /^put-back/.test(c)) && quiet(good), good.calls.join(' '))
    // one file, however it is written: from the project, from the home folder, or as a Mac spells its temporary folder
    const here = { home: '/home/u', cwd: '/repo' }
    const s = await go(planOf([unit('w', { writes: ['~/site', '/tmp/shared/', '/repo/src'] }), unit('v', { writes: ['/home/u/site/a.html'] })]), [[/^solver:w/, () => claim('done', { files_changed: ['src/p.js', './src/../src/q.js', '/home/u/site/b.html', '/private/tmp/shared/x', 'other/r.js'] })]], 'standard', here)
    check('files: one path is one path, however an agent spells it', of(s, 'w').writeBreaches.join() === '/repo/other/r.js' && of(s, 'w').filesChanged.includes('/repo/src/p.js'), of(s, 'w').writeBreaches.join(' '))
    check('files: two spellings of one path are seen as an overlap', s.res.plan.scopes.some(x => x.after.length), JSON.stringify(s.res.plan.writeOrder))
    // Seen on 28 December 2026: a maker said honestly that it had deleted /tmp/x_*.py, which nobody can undo. Its checker was
    // content, code blocked it round after round, and a whole further attempt was made. Such a folder is nobody's part.
    const left = async (files, writes = [], cwd = '/repo') => { const x = await go(planOf([unit('w', { writes: ['/repo/src'] }), unit('v', { writes })]), [[/^solver:w/, () => claim('done', { files_changed: ['/repo/src/a.js', ...files] })]], 'standard', { home: '/home/u', cwd }); return { x, w: of(x, 'w') } }
    const own = await left(['/private/tmp/x_*.py', '/var/folders/4z/k/T/run.log'])
    check('files: what a part left or deleted in a folder for temporary files does not block it, and its checker is told', own.w.writeBreaches.length === 0 && own.w.rounds === 1 && own.w.final === 'verified' && /changed outside the run directory: \/repo\/src\/a\.js; \/tmp; \/var\/folders\/4z\/k\/T\/run\.log\./.test(own.x.prompts['critic:w:r1']), JSON.stringify([own.w.writeBreaches, own.w.rounds, own.w.final]))
    const others = await left(['/tmp/shared/x'], ['/tmp/shared/']), project = await left(['/private/tmp/proj/b.js'], [], '/tmp/proj'), plain = await left(['/repo/other.js'])
    check('files: a path there that another part registered, or in a project that lies there, still blocks', others.w.writeBreaches.join() === '/tmp/shared/x' && project.w.writeBreaches.join() === '/tmp/proj/b.js' && plain.w.writeBreaches.join() === '/repo/other.js' && [others, project, plain].every(q => q.w.roundLog[0].blocking === 1), JSON.stringify([others, project, plain].map(q => [q.w.writeBreaches, q.w.roundLog[0]]))) }

  // ── what is open goes with the version that is kept ──
  { const x = await go(planOf([unit('a'), unit('b')]), [
      [/^solver:a:r/, (p, l) => claim('VERSION ' + l.slice(-1), { assumptions: [`ASSUMED-${l.slice(-1)}`], ...(l.endsWith('r2') ? { objection_responses: [{ id: 'KEPT-1', verdict: 'confirmed_fixed', evidence: 'e' }] } : {}) })],
      [/^critic:a:/, (p, l) => (l.endsWith('r1') ? major(obj('KEPT-1', { issue: 'version 1 loses the last row' })) : fatal(obj('OTHER-' + l.slice(-1), { issue: `version ${l.slice(-1)} crashes` })))],
      [/^referee/, () => ({ rulings: [{ id: 'KEPT-1', ruling: 'upheld', check_executed: true, basis: 'b' }], notes: '', repairable: true })]])
    check('open findings: they are those of the version that is kept', of(x, 'a').kept.round === 1 && of(x, 'a').open.map(o => o.id).join() === 'KEPT-1' && /loses the last row/.test(block(x, 'a')) && !/crashes/.test(block(x, 'a')))
    const won = await go(planOf([unit('a'), unit('b')]), [[/^solver:a:r/, (p, l) => claim('v', { assumptions: [`ASSUMED-${l.slice(-1)}`] })], [/^critic:a:r[12]$/, (p, l) => major(obj('o' + l.slice(-1)))]])
    check('assumptions: they are those of the version that is kept', of(won, 'a').kept.round === 3 && of(won, 'a').assumptions.join() === 'ASSUMED-3')
    const again = await go(planOf([unit('a'), unit('b')]), [
      [/^solver:a:r/, (p, l) => claim('v' + l.slice(-1), l.endsWith('r2') ? { objection_responses: [{ id: 'B1', verdict: 'confirmed_fixed', evidence: 'fixed it' }] } : {})],
      [/^critic:a:/, (p, l) => (l.endsWith('r1') ? major(obj('B1')) : l.endsWith('r2') ? major(obj('B1', { evidence: 'still 41 instead of 42', failing_check: '' })) : holds)]])
    check('a finding raised again by its id keeps the check it had', of(again, 'a').verdicts[1] === 'major_issues' && again.calls.includes('solver:a:r3')) }

  // ── integrity, dead ends, small remarks ──
  { const bad = { ...holds, integrity_ok: false, integrity_violation: 'EXPECTED VALUES WERE EDITED' }
    const x = await go(planOf([unit('a'), unit('b')]), [[/^critic:a:r[1-9]/, () => bad]])
    check('integrity: a violation is an open finding for every later attempt, its checker and the synthesizer', ['solver:a:r2', 'solver:a:r3', 'critic:a:r3', 'synthesizer'].every(l => x.prompts[l].includes('EXPECTED VALUES')) && of(x, 'a').open.some(o => o.class === 'integrity' && o.blocking))
    const dead = await go(planOf([unit('a', { difficulty: 'moderate' }), unit('b')]), [[/^solver:a:/, () => claim('no method can do it', { status: 'exhausted' })],
      [/^critic:a:/, () => ({ ...fatal(obj('f1', { issue: 'method X works' })), checks_run: [{ check: 'read it', executed: false, independent_method: false, kind: 'inspected', result: '' }], exhaustion: { accept: true, untried_avenues: [] } })]])
    check('dead end: it is not accepted by a check that ran nothing and has a finding open', of(dead, 'a').final !== 'exhausted')
    const trivial = more => go(planOf([unit('a', { difficulty: 'trivial' })], { complexity_tier: 'S' }), [[/^critic:a/, () => ({ ...holds, verdict: 'minor_issues', objections: [obj('m', { blocks_acceptance: false, issue: 'a space is missing', ...more })] })]])
    check('trivial part: a cosmetic remark is a caveat, a real one still marks it', of(await trivial({ severity: 'minor' }), 'a').final === 'verified' && of(await trivial({ class: 'test_strength' }), 'a').final === 'flawed') }

  // ── a part whose request can be read two ways ──
  { const stop = [/^solver:a:/, () => claim('', { status: 'blocked', assertions: [], boundary_issues: [{ kind: 'goal_unclear', blocks_correctness: true, detail: 'READING 1: per user; READING 2: per team' }] })]
    const accept = [/^critic:a/, () => ({ ...holds, exhaustion: { accept: true, untried_avenues: [] } })]
    const x = await go(planOf([unit('a')], { complexity_tier: 'S' }), [stop, accept])
    check('unclear goal: its checker is told that stopping early can be right', /goal_unclear\): accept when/.test(x.prompts['critic:a:r1']))
    check('unclear goal: the readings reach the user, and nobody plans around them', x.res.askUser.length === 1 && /READING 2: per team/.test(x.res.askUser[0]) && x.res.synthesis.human_review_items.some(t => /READING 1/.test(t)) && !x.calls.some(c => /^completeness/.test(c)), x.calls.join(' '))
    const two = await go(planOf([unit('a'), unit('b')]), [stop, accept])
    check('unclear goal: also when there are other parts', /FOR THE USER TO DECIDE[^\n]*READING 1/.test(two.prompts.synthesizer) && /user's to decide: do not plan around it/.test(two.prompts['completeness:1'])) }

  // ── what a joiner and those who check its result are told ──
  { const [no, stands] = refuted('REFUTATION: fails for negative amounts')
    const x = await go(planOf([unit('t', { team: true, difficulty: 'moderate', why: 'w' }), unit('u')]), [
      [/^lead:t/, () => planOf([unit('p1'), unit('p2')], { integration_notes: 'p1 counts in cents, p2 in euros' })],
      [/^solver:t.p1:/, () => claim('p1 result', { assertions: Array.from({ length: 15 }, (_, i) => `ASSERTION-${i + 1} holds`) })],
      [/^critic:t.p1:/, () => major(obj('X1', { severity: 'fatal', class: 'out_of_part', owner: 't.p2', issue: 'P2 WRITES THE DATE WRONG' }))],
      [/^debunk:t.p2/, () => no], [/^appeal:t.p2/, () => stands], [/^debunk:t.p1/, () => ({ ...reviewed, fixable_flaws: ['LIMIT: only tested on macOS'] })]])
    const all = ['P2 WRITES THE DATE WRONG', 'fails for negative amounts', 'only tested on macOS'], j = x.prompts['join:t:r1']
    check('joiner: every assertion of a part, the lead\'s notes, refutations, findings about other parts and limits', ['ASSERTION-15 holds', 'p1 counts in cents', ...all].every(t => j.includes(t)), ['ASSERTION-15 holds', 'p1 counts in cents', ...all].filter(t => !j.includes(t)).join(' | '))
    check('joined result: its checker and its reviewers see what was open on the parts', ['critic:t:r1', 'debunk:t:1'].every(l => all.every(t => x.prompts[l].includes(t)))) }

  // ── work that was never done ──
  { const big = planOf([unit('t', { team: true, difficulty: 'moderate', why: 'w', critical: true }), unit('p1', { parent: 't', critical: true }), unit('p2', { parent: 't', title: 'THE EXPORT' }), ...[1, 2, 3, 4, 5, 6].map(n => unit('v' + n, { critical: true, depends_on: ['t'] }))])
    let hit = null
    for (let maxAgents = 20; maxAgents <= 40 && !hit; maxAgents++) { const x = await go(big, [[/^completeness/, met]], 'standard', { maxAgents }), t = of(x, 't'); if (t.final === 'verified' && t.made.never.length && !x.res.stoppedForBudget) hit = x }
    check('never started: a part missing from a team whose joined result held up is still named as open work', !!hit && /HANDOFF \([\s\S]*p2: THE EXPORT/.test(hit.prompts.synthesizer) && hit.res.skipped.includes('p2'))
    const race = await go(planOf(['a', 'b', 'c', 'd'].map((n, i) => unit(n, { priority: i + 1 })), { strategy: 'race' }), [[/race-check/, met]])
    check('race: alternatives nobody needed are not open work', !/HANDOFF \(/.test(race.prompts.synthesizer) && race.res.spare.join() === 'c,d')
    const one = await go(planOf([unit('main', { critical: true, difficulty: 'trivial' }), unit('second', { title: 'the second question' })]), [], 'quick', { maxAgents: 3 })
    check('one result left of two: the answer is written by someone who is told what is missing', one.calls.includes('synthesizer') && /second: the second question/.test(one.prompts.synthesizer) && !one.res.synthesis.inline)
    const tight = await go(planOf([unit('a'), unit('b')]), [], 'standard', { maxAgents: 8 })
    check('the check for missing work does not end a run whose parts are all done', !tight.res.stoppedForBudget && !/wrapped up early/.test(tight.prompts.synthesizer), tight.logs.filter(l => /wrapping|skipping/.test(l)).join(' | '))
    const back = await go(planOf([unit('n1'), unit('n2')], { established: [{ id: 'old', title: 'old one', status: 'flawed', claim: 'the export works', claim_path: '/tmp/run/scopes/old/round-02/claim.md', open: [obj('E1', { issue: 'THE EXPORT DROPS EMPTY ROWS' })], caveats: ['ONLY FOR UTF-8'] }] }), [[/^completeness/, met]], 'standard', { continueFrom: '/tmp/run/checkpoint.json' })
    check('continued: what an earlier session left open on a kept result reaches the answer and the handoff', /DROPS EMPTY ROWS/.test(block(back, 'old')) && /ONLY FOR UTF-8/.test(block(back, 'old')) && /HANDOFF \(/.test(back.prompts.synthesizer)) }

  // ── a continued part that turns out to be a team's work ──
  { const x = await go(planOf([unit('g', { difficulty: 'moderate', resume_from_round: 2, contract_path: '/tmp/run/scopes/g/contract.md', prior_state: 'p' }), unit('u')]), [
      [/^solver:g:r3$/, () => claim('', { status: 'blocked', assertions: [], evidence: [], boundary_issues: [{ kind: 'too_big', blocks_correctness: true, other_scopes: [], detail: 'four parsers and a store' }] })]])
    check('grow: also a part that continues earlier work', x.calls.includes('lead:g') && x.calls.includes('join:g:r4') && of(x, 'g').made.by === 'team', x.calls.join(' ')) }

  // ── the look at the plan ──
  { const plan = planOf([unit('scan', { difficulty: 'trivial' }), unit('t', { team: true, difficulty: 'moderate', why: 'w', depends_on: ['scan'], statement: 'build it on engine OLD' }), unit('k1', { parent: 't', statement: 'write the OLD adapter' }), unit('k2', { parent: 't' }), unit('m', { depends_on: ['scan'] })], { rethink_after: ['scan'], success_items: [{ id: 'S1', item: 'the import works', owner: 'm' }, { id: 'S2', item: 'the adapter works', owner: 'k1' }] })
    const look = parts => [/^rethink/, () => ({ plan_stands: false, reading: 'OLD does not exist any more', drop: [{ id: 'm', why: 'the scan shows the source is gone' }], parts })]
    const x = await go(plan, [look([unit('t', { team: true, difficulty: 'moderate', why: 'w', depends_on: ['scan'], statement: 'build it on engine NEW' })])])
    check('look: it sees the parts planned inside a waiting team', /parts_planned/.test(x.prompts['rethink:top']) && /write the OLD adapter/.test(x.prompts['rethink:top']))
    check('look: a team whose task changed is planned again by its lead, and answers for the items of the parts it lost', !x.calls.includes('solver:k1:r1') && x.calls.includes('lead:t') && x.res.plan.successItems.find(i => i.id === 'S2').owner === 't', x.calls.join(' '))
    const y = await go(plan, [look([unit('t', { team: true, difficulty: 'moderate', why: 'w', depends_on: ['scan', 'm'], statement: 'build it on engine OLD' })])])
    check('look: a team whose task did not change keeps its parts', y.calls.includes('solver:k1:r1') && !y.calls.includes('lead:t'))
    check('look: whoever writes the answer is told what was dropped, and why', /dropped after the first results[^\n]*m: the scan shows the source is gone/.test(x.prompts.synthesizer))
    const merge = await go(planOf([unit('scan', { difficulty: 'trivial' }), unit('data', { difficulty: 'trivial' }), unit('p', { depends_on: ['scan', 'data'] }), unit('q', { depends_on: ['scan'] })], { rethink_after: ['scan'] }), [[/^rethink/, () => ({ plan_stands: false, reading: 'one piece', drop: [], parts: [unit('pq', { supersedes: ['p', 'q'], depends_on: ['scan'] })] })]])
    check('look: a merged part keeps the needs of the parts it replaces', /- data \[/.test(merge.prompts['solver:pq:r1'].split('Results of prerequisite scopes')[1] || '')) }

  // ── runs in stages ──
  { const explore = planOf([unit('scan1'), unit('scan2')], { horizon: 'multi_layer' }), promise = /plan the exploration alone with horizon multi_layer/
    const quick = await go(null, [[/^planner/, () => explore]], 'quick'), std = await go(null, [[/^planner/, () => explore]])
    check('stages: only a planner whose plan can be followed by another is promised one', !promise.test(quick.prompts.planner) && promise.test(std.prompts.planner) && !/multi_layer only when/.test(quick.prompts.planner))
    check('stages: whoever writes the answer is told of a stage that never came', /A STAGE OF WORK THAT WAS NOT DONE/.test(quick.prompts.synthesizer))
    const lead = await go(planOf([unit('t', { team: true, difficulty: 'moderate', why: 'w', writes: ['/repo/x'] }), unit('u', { writes: ['/repo/u'] })]))
    check('stages: a team\'s lead is not promised a second plan', !promise.test(lead.prompts['lead:t']) && /this unit is planned once/.test(lead.prompts['lead:t']))
    const long = `REPORT\n| a | b |\n${'x '.repeat(3200)}LIMIT AT THE END`, stop = [/^strategist/, () => ({ decision: 'stop', reasoning: 'r', next_goal: '', carry_forward: '' })]
    const synth = [/^synthesizer/, () => ({ solved: 'partly', user_answer: 'LAYER ANSWER', headline: 'h', answer: 'a', contradictions: [], confidence: 'medium', human_review_items: [], report_path: 'r', report: long, handoff: '' })], [no, stands] = refuted('THE REFUTATION')
    const x = await go(planOf([unit('a'), unit('b')], { horizon: 'multi_layer' }), [stop, synth, [/^completeness:1/, () => ({ task_satisfied: false, reasoning: 'r', new_scopes: [unit('a2', { supersedes: ['a'] })] })], [/^debunk:b/, () => no], [/^appeal/, () => stands],
      [/^critic:b/, () => ({ ...holds, verdict: 'minor_issues', objections: [obj('m1', { blocks_acceptance: false, issue: 'fails on Sundays' })] })]]), f = x.prompts['final-synthesizer']
    check('stages: the last synthesizer gets the whole report with its line breaks, the open points and what was superseded', /LIMIT AT THE END/.test(f) && f.includes('REPORT\n| a | b |') && /fails on Sundays/.test(f) && /THE REFUTATION/.test(f) && /a \[verified, superseded by a2/.test(f))
    const single = await go(planOf([unit('a'), unit('b')], { horizon: 'multi_layer' }), [stop, synth, [/^completeness/, met]])
    check('stages: a run that ended well after one stage is not synthesised twice', !single.calls.includes('final-synthesizer') && single.res.synthesis.user_answer.startsWith('LAYER ANSWER'), single.calls.slice(-4).join(' ')) }

  // ── what the user reads of a run with one part (failed on the engine as it was on 24 December) ──
  { const S = { complexity_tier: 'S' }, at = (x, l, d) => (x.prompts[l] || '').includes(`/tmp/run/scopes/${d}/artifacts/answer.md`)
    const flaw = [/^debunk:a:1/, () => ({ ...reviewed, material_flaws: ['THE PRICE IS OLD'] })], mended = [/^repair-check:/, () => ({ repaired: true, core_still_holds: true, remaining_flaws: [], remaining_material: [], note: '' })]
    const one = await go(planOf([unit('a', { difficulty: 'moderate' })], S), [flaw, mended])
    check('one part: whoever makes it or mends it writes the reply to the user', at(one, 'solver:a:r1', 'a/round-01') && at(one, 'repair:a', 'a/debunk/repair') && ['solver:a:r1', 'repair:a'].every(l => /write as one expert answering them directly/.test(one.prompts[l])))
    check('one part: everyone who checks it reads that reply, in the version they check', at(one, 'critic:a:r1', 'a/round-01') && at(one, 'debunk:a:1', 'a/round-01') && at(one, 'debunk:a:2', 'a/round-01') && at(one, 'repair-check:a', 'a/debunk/repair') && ['critic:a:r1', 'debunk:a:2', 'repair-check:a'].every(l => /THE REPLY TO THE USER is part of the submission/.test(one.prompts[l])))
    check('one part: its contract rests on nothing that is closed to whoever checks', /no test may rest on them/.test(one.prompts['contract:a']) && /The reply to the user will be artifacts\/answer\.md/.test(one.prompts['contract:a']))
    check('one part: the reply is short enough to be handed over as it stands, and what it leaves to a document beside it is checked with it', ['solver:a:r1', 'repair:a'].every(l => /about 500 words/.test(one.prompts[l]) && /a document beside it, which the reply names by its path/.test(one.prompts[l])) && ['critic:a:r1', 'debunk:a:1', 'debunk:a:2', 'repair-check:a'].every(l => /handed over as it stands, with any document it names/.test(one.prompts[l])))
    const two = await go(planOf([unit('a', { difficulty: 'moderate' }), unit('b')]), [flaw, mended, [/^completeness/, met]])
    check('several parts: none of them writes to the user', !Object.values(two.prompts).some(p => /artifacts\/answer\.md/.test(p)))
    check('several parts: an agent before whose brief the host puts the whole request keeps to its share', ['solver:a:r1', 'critic:b:r1', 'synthesizer'].every(l => /it is the task of all of you together; your share of it is what this brief says/.test(two.prompts[l])))
    check('several parts: what others need is no mere passage in a record nobody checks, and whoever writes the answer or checks it knows that record for what it is', ['solver:a:r1', 'solver:b:r1'].every(l => /never only a passage in claim\.md/.test(two.prompts[l])) && ['synthesizer', 'answer-check'].every(l => /maker's own record, closed to everyone who checked/.test(two.prompts[l])))
    const kept = await go(planOf([unit('a', { difficulty: 'moderate', withhold: 'THEIR GUESS' })], S), [flaw, mended]), mine = ['solver:a:r1', 'critic:a:r1', 'debunk:a:1', 'repair:a', 'repair-check:a']
    check('one part that is kept from the words of the user: it writes the reply for its statement, that reply is checked, and the front desk learns what was kept back', at(kept, 'solver:a:r1', 'a/round-01') && at(kept, 'repair:a', 'a/debunk/repair') && ['critic:a:r1', 'debunk:a:1'].every(l => at(kept, l, 'a/round-01') && /here that is the statement above/.test(kept.prompts[l])) && mine.every(l => !/THEIR GUESS|in their words:/.test(kept.prompts[l])) && of(kept, 'a').withheld === 'THEIR GUESS' && of(one, 'a').withheld === null)
    const parts = [unit('t', { team: true, difficulty: 'moderate', why: 'w' }), unit('p1', { parent: 't' }), unit('p2', { parent: 't' })]
    const team = await go(planOf(parts, S))
    check('one team: its joiner writes the reply, not its parts', at(team, 'join:t:r1', 't/round-01') && at(team, 'critic:t:r1', 't/round-01') && !/answer\.md/.test(team.prompts['solver:p1:r1'] + team.prompts['critic:p1:r1']) && /maker's own record/.test(team.prompts['join:t:r1']))
    const lost = await go(planOf(parts, S), [[/^critic:t:/, () => fatal(obj('F1'))], [/^solver:p1:/, () => claim('P1 FOUND THE LEAK')]])
    check('one team whose joined result came to nothing: its finished parts still reach an answer', of(lost, 't').final === 'failed' && !lost.res.synthesis.inline && /### p1: [^\n]*\[verified\][^\n]*\nclaim: P1 FOUND THE LEAK/.test(lost.prompts.synthesizer || ''), `${of(lost, 't').final} ${lost.calls.slice(-3)}`)
    const [no, stands] = refuted('IT FAILS FOR TWO NUMBERS'), hard = planOf([unit('a', { difficulty: 'hard' })], S), yes = { per_refutation: [{ n: 1, verdict: 'AGREE', basis: 'b' }], refutation_stands: true, reasoning: 'r' }
    const split = of(await go(hard, [[/^debunk:a:2/, () => no]]), 'a'), gone = await go(hard, [[/^debunk:a/, () => no], [/^appeal/, () => yes]]), g = of(gone, 'a')
    check('one part: why a reviewer holds that it is wrong is in the result, whichever way it ended', split.final === 'contested' && (split.against || []).join() === 'IT FAILS FOR TWO NUMBERS' && g.final === 'debunked' && (g.against || []).length === 3, `${split.final} ${split.against} ${g.final} ${g.against}`)
    check('one part: a claim that was refuted is not the headline', /^not solved\b/.test(gone.res.synthesis.headline))
    const long = `${'a long point '.repeat(120)}AND ITS END`, cutOff = async plan => of(await go(plan, [[/^debunk:a:1/, () => ({ ...reviewed, fixable_flaws: [long] })], [/^completeness/, met]]), 'a').caveats[0]
    check('one part: the front desk, which has no synthesizer before it, gets every open point whole', (await cutOff(planOf([unit('a')], S))).endsWith('AND ITS END') && (await cutOff(planOf([unit('a', { team: true, difficulty: 'moderate', why: 'w' }), unit('p1', { parent: 'a' }), unit('p2', { parent: 'a' })], S))).endsWith('AND ITS END') && (await cutOff(planOf([unit('a'), unit('b')]))).length < 450) }
}
