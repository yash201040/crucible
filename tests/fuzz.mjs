// Random organisations against rules that must always hold (v6). Seeded, so a failure can be run again:
//   node tests/fuzz.mjs [enginePath] [runs] [first seed]
// Each run draws a plan (teams, needs across teams, files, blind seats, units kept apart) and agents that fail, hand work
// back, find faults, change the plan and report things that make no sense. No model is called.
import { run } from './mock.mjs'
import path from 'path'
import { readFileSync } from 'fs'
import { fileURLToPath } from 'url'
// the walls the office mod holds a seat to: no prompt may tell a seat to do what they refuse
const { cardOf, shuts, refusal } = await import('data:text/javascript,' + encodeURIComponent(readFileSync(new URL('../hooks/register.js', import.meta.url), 'utf8')))

const rng = seed => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 } }
const hash = s => { let h = 2166136261; for (const c of s) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0 } return h }
const DIFF = ['trivial', 'easy', 'easy', 'moderate', 'moderate', 'hard', 'frontier']
const PATHS = ['/repo/a', '/repo/a/x.js', '/repo/b', '/repo/c/', '/repo/c/d/**', '/repo/e.md']

function drawUnit(r, id, ids, more = {}) {
  const pick = xs => xs[Math.floor(r() * xs.length)], some = (xs, p) => xs.filter(() => r() < p)
  return { id, title: `${id} title`, statement: `${id} statement`, in_scope: 'i', out_of_scope: 'o', success_criterion: 'c', verification_oracles: ['t'], domain_checks: ['d'], debunk_lenses: ['L1'], starting_angle: 'a',
    depends_on: some(ids, 0.18), priority: 1 + Math.floor(r() * 5), difficulty: pick(DIFF), writes: r() < 0.4 ? some(PATHS, 0.3) : [], owns: [`${id} surface`],
    ...(r() < 0.3 ? { critical: true } : {}), ...(r() < 0.25 ? { shape: pick(['make', 'find', 'settle', 'estimate', 'trace', 'nonsense']) } : {}), ...(r() < 0.12 ? { apart: some(ids, 0.2) } : {}),
    ...(r() < 0.15 ? { trials: { sessions: Math.floor(r() * 60) - 2, minutes: Math.floor(r() * 30), ...(r() < 0.5 ? { in_a_row: Math.floor(r() * 80) } : {}), ...(r() < 0.3 ? { heavy: true } : {}) } } : {}),
    ...(r() < 0.12 ? { talks_to: some(ids, 0.2).map(w => ({ with: w, why: 'y' })) } : {}), ...(r() < 0.2 ? { team: true, expected_parts: Math.floor(r() * 6) } : {}), ...more }
}
export function drawPlan(r, prefix = 'u', most = 9, tree = true) {
  const n = 1 + Math.floor(r() * most), ids = Array.from({ length: n }, (_, i) => `${prefix}${i}`), all = ids.concat('ghost')
  const scopes = ids.map(id => drawUnit(r, id, all, tree && r() < 0.35 ? { parent: all[Math.floor(r() * all.length)] } : {}))
  return { problem_restatement: 'p', deliverable: 'd', complexity_tier: ['S', 'M', 'L'][Math.floor(r() * 3)], strategy: r() < 0.12 ? 'race' : 'exhaustive', strategy_rationale: 'r', horizon: r() < 0.1 ? 'multi_layer' : 'single_pass', success_definition: 's', why_split: 'w',
    success_items: ids.map((id, i) => ({ id: `S${i}`, item: `item ${i}`, owner: id })), rethink_after: ids.filter(() => r() < (n % 2 ? 0.1 : 0.35)), scopes, integration_notes: 'n', shared_data: r() < 0.2 ? [{ id: 'data', what: 'w', used_by: [ids[0]], source_hint: '' }] : [], assumptions: [], risks: [] }
}
// answers depend on the label and the seed only, so that a second launch gets the same ones
function drawAnswers(seed, evil) {
  const at = l => rng(hash(l) ^ seed)
  const sub = (l, status, more = {}) => ({ status, claim: `${l} claim`, assertions: [`${l} fact`], provenance: 'x', evidence: [{ kind: 'executed', detail: 'd', where: 'w' }], acceptance: [], objection_responses: [], avenues: [{ avenue: `way ${l}`, outcome: 'worked', why: 'w' }], confidence: 0.5, ...more })
  return [[/./, (p, l) => {
    const r = at(l), k = l.replace(/^L\d+:/, '').split(':')[0]
    if (r() < 0.04 * evil) return null
    if (r() < 0.02 * evil) throw new Error('StructuredOutput failed 5 times')
    if (k === 'planner') return drawPlan(r, 'n', 5)
    if (k === 'lead') return r() < 0.15 ? drawPlan(r, 'one', 1, false) : drawPlan(r, 'k', 5)
    if (k === 'solver' || k === 'join' || k === 'repair') {
      const x = r()
      if (x < 0.06) return sub(l, 'blocked', { boundary_issues: [{ kind: 'too_big', blocks_correctness: true, detail: 'too much' }] })
      if (x < 0.1) return sub(l, 'blocked', { boundary_issues: [{ kind: 'goal_unclear', blocks_correctness: true, detail: 'two readings' }] })
      if (x < 0.14) return sub(l, 'exhausted')
      if (x < 0.17) return { status: 'progress', claim: '', assertions: [], evidence: [] }
      if (x < 0.24) return sub(l, 'progress', { boundary_issues: [{ kind: 'mis_scoped', blocks_correctness: true, other_scopes: ['u0'], detail: `${l} waits for a file of u0` }] })
      return sub(l, 'claim', { assumptions: r() < 0.2 ? ['an assumption'] : [], files_changed: r() < 0.1 ? ['/repo/zzz'] : r() < 0.5 ? ['/repo/a/x.js', '/repo/b', '/repo/e.md'].filter(() => r() < 0.5) : [], ...(k === 'join' ? { item_fates: [...p.matchAll(/^\s*(\S+#\d+|F\d+) /gm)].filter(() => r() < 0.8).map(m => ({ item: m[1], fate: r() < 0.8 ? 'used' : 'dropped', why: 'x' })) } : {}) })
    }
    if (k === 'critic' || k === 'critic2') { const bad = r() < 0.35, out = !bad && r() < 0.3
      return { verdict: bad ? 'major_issues' : 'unrefuted', attack_surfaces: [], objections: bad ? [{ id: `o${Math.floor(r() * 4)}`, severity: 'major', blocks_acceptance: r() < 0.8, class: 'behaviour', where: 'w', issue: 'i', evidence: 'e', failing_check: 'f' }] : out ? [{ id: 'p1', severity: 'minor', blocks_acceptance: false, class: 'out_of_part', owner: 'u0', where: 'w', issue: `${l} found that a file of u0 is missing`, evidence: 'e', failing_check: 'f' }] : [], checks_run: [{ check: 'c', executed: true, kind: 'ran', result: 'r' }], integrity_ok: true, integrity_violation: '', exhaustion: { accept: r() < 0.7, untried_avenues: [] } } }
    if (k === 'debunk') return { core_verdict: r() < 0.12 ? 'core_refuted' : 'core_holds', core_argument: 'a', material_flaws: r() < 0.3 ? [`a flaw seen by ${l}`] : [], fixable_flaws: r() < 0.4 ? [`a small point seen by ${l}`] : [], checks_run: [], confidence: 0.5 }
    if (k === 'appeal') return { per_refutation: [{ n: 1, verdict: r() < 0.5 ? 'AGREE' : 'DISAGREE_EVIDENCE', basis: 'b' }], refutation_stands: false, reasoning: 'r', ...(r() < 0.7 ? { flaws_standing: [1, 2, 9].filter(() => r() < 0.4) } : {}) }
    if (k === 'repair-check') { const kept = r() < 0.6; return { repaired: kept, core_still_holds: kept || r() < 0.5, remaining_flaws: kept ? [] : ['still wrong'], remaining_material: kept ? [] : ['still wrong'], note: 'n', ...(r() < 0.6 ? { points_left: [1, 2, 3, 4].filter(() => r() < 0.4) } : {}) } }
    if (k === 'put-back') return { restored: r() < 0.6, how: 'compared' }
    if (k === 'seat') return { rows: Array.from({ length: Math.floor(r() * 9) }, (_, i) => ({ text: `${l} item ${i}`, where: 'w', evidence: 'e', kind: 'cited', side: ['for', 'against', 'neither'][i % 3], origin: `o${i % 2}`, ...(r() < 0.6 ? { value: Math.floor(r() * 50), low: 0, high: 50 } : {}) })), summary: 's', not_covered: r() < 0.5 ? ['x'] : [] }
    if (k === 'sort') { const ids = [...p.matchAll(/^(F\d+): /gm)].map(m => m[1]); return { same: r() < 0.6 && ids.length > 2 ? [{ keep: ids[0], drop: [ids[1], ids[0], 'F999'] }] : [], order: ids.filter(() => r() < 0.7).reverse() } }
    if (k === 'verify' || k === 'look') return { verdicts: [...p.matchAll(/^(F\d+): /gm)].filter(() => r() < 0.9).map(m => ({ id: m[1], verdict: ['confirmed_by_running', 'confirmed_by_reading', 'refuted_by_reading', 'refuted_by_running', 'unconfirmed', 'could_not_read'][Math.floor(r() * 6)], where: r() < 0.9 ? 'w' : '', basis: 'b', corrected: r() < 0.2 ? 'better words' : '' })) }
    if (k === 'rethink') { const ids = [...p.matchAll(/^ {2}"id": "([^"]+)"/gm)].map(m => m[1]), x = r()
      return x < 0.4 ? { plan_stands: true, reading: 'r', drop: [], parts: [] } : { plan_stands: false, reading: 'r', drop: ids.filter(() => r() < 0.2).map(id => ({ id, why: 'w' })), parts: [...(ids.length > 1 && r() < 0.5 ? [drawUnit(r, 'merged', ids, { supersedes: ids.slice(0, 2) })] : []), ...(ids.length && r() < 0.5 ? [drawUnit(r, ids[ids.length - 1], ids)] : []), ...(r() < 0.3 ? [drawUnit(r, 'added', ids)] : [])] } }
    if (/completeness|race-check/.test(k)) return r() < 0.5 ? { task_satisfied: true, reasoning: 'r', new_scopes: [] } : { task_satisfied: false, reasoning: 'r', new_scopes: [drawUnit(r, `gap${Math.floor(r() * 3)}`, [], { supersedes: r() < 0.5 ? ['u0'] : [], ...(r() < 0.2 ? { team: true } : {}) })] }
    return undefined
  }]]
}
// what must hold whatever the plan and whatever the agents did
export const fuzzOne = async (engine, seed) => (await seedRun(engine, seed)).bad
export async function seedRun(engine, seed) {
  const r = rng(seed), bad = [], depth = ['quick', 'standard', 'standard', 'deep', 'max'][Math.floor(r() * 5)], evil = r() < 0.3 ? 0 : r() < 0.7 ? 1 : 4
  const plan = drawPlan(r), tight = r() < 0.3 ? { maxAgents: 5 + Math.floor(r() * 40) } : r() < 0.2 ? { maxPct: 1 + r() * 8 } : {}
  const delays = rng(seed ^ 0x5bd1e995), slow = new Map()
  const pool = rng(seed ^ 0x2545f491), machine = () => (pool() < 0.7 ? { trials: { bin: '/tmp/run/bin', places: 1 + Math.floor(pool() * 12), before: Math.floor(pool() * 9) } } : null), first = machine()
  const extra = { plan, answers: drawAnswers(seed, evil), ...first, ...tight, ...(r() < 0.5 ? { noReflect: true } : {}), delay: l => { if (!slow.has(l)) slow.set(l, Math.floor(delays() * 4)); return slow.get(l) } }
  let x, again
  try { x = await run(engine, 'org', depth, JSON.parse(JSON.stringify({ ...extra, answers: undefined, delay: undefined })) && { ...extra, plan: JSON.parse(JSON.stringify(plan)) }) } catch (e) { return { bad: [`the engine threw: ${String(e.stack || e).slice(0, 400)}`] } }
  const { res, calls, prompts, logs, beside } = x
  const say = (ok, t) => { if (!ok) bad.push(t) }
  say(!logs.some(l => /ERR/.test(l)), `an error inside a stage: ${logs.filter(l => /ERR|failed \((?!StructuredOutput)/.test(l)).slice(0, 2).join(' | ').slice(0, 300)}`)
  say(!logs.some(l => /TypeError|ReferenceError|is not (a function|defined|iterable)|Cannot read/.test(l)), `a programming error was swallowed: ${logs.filter(l => /TypeError|ReferenceError|is not |Cannot read/.test(l))[0]}`)
  for (const [l, p] of Object.entries(prompts)) { const m = /\[object Object\]|\bundefined\b|\bNaN\b/.exec(p.replace(/"undefined"/g, '')); if (m) { bad.push(`${l}: the prompt holds "${m[0]}": …${p.slice(Math.max(0, m.index - 80), m.index + 40).replace(/\n/g, ' ')}…`); break } }
  // every path a prompt names is open to its seat, and what it is told to write it may write
  for (const [l, p] of Object.entries(prompts)) {
    const c = cardOf(p)
    if (!c) { bad.push(`${l}: no seat card`); continue }
    // what whoever wrote the acceptance checks came across is for the first check of a result, and for nobody else
    if (/SEEN BEFORE any result/.test(p) && !/^(L\d+:)?critic:/.test(l)) bad.push(`${l}: is told what the writer of the checks came across`)
    const done = new Set(), text = p.slice(0, p.lastIndexOf('\nCRUCIBLE-SEAT'))
    // whoever checks a finished result is told that its maker's records are closed, or tries them first and is refused
    if (/^(L\d+:)?(critic2?|debunk|referee|appeal|repair-check):/.test(l) && !/not read[^\n]{0,60}claim\.md|claim\.md[^\n]{0,160}closed to you/i.test(text)) bad.push(`${l}: is not told that claim.md is closed to it`)
    // whoever corrects a result is told the same of the reports on it; and what a part made is closed to nobody who works on that part
    if (/^(L\d+:)?(repair:|solver:.*:r([2-9]|\d\d)$)/.test(l) && !/critique\.md[^\n]{0,80}closed to you/.test(text)) bad.push(`${l}: is not told that the reports on its work are closed to it`)
    // no synthesizer follows: whoever makes the one part writes the reply to the user, and whoever checks it reads that reply
    if (!res.paused && res.synthesis.inline && c.unit === res.results.find(y => !y.parent).id && /^(solver|join|repair|critic2?|debunk|repair-check):/.test(l) && !/scopes\/[^/\s]+\/(round-\d\d|debunk\/repair)\/artifacts\/answer\.md/.test(text)) bad.push(`${l}: knows nothing of the reply to the user, which nobody else writes or checks`)
    for (const f of ['insurance-claim.md', 'claim.md', 'worklog.md', 'critique.md']) { const by = (c.closed || []).find(rule => shuts(rule, `/tmp/run/scopes/${c.unit}/round-01/artifacts/${f}`)); if (by) bad.push(`${l}: an artifact called ${f} of its own part is closed to it (${by})`) }
    for (const m of text.matchAll(/\/tmp\/run\/[^\s"'`),;\]]+/g)) {
      const at = m[0].replace(/[.:]+$/, ''), told = /\b(?:write|save|put|record|keep notes in)\b[^.]*$/i.test(text.slice(Math.max(0, m.index - 90), m.index))
      if (done.has(at + told)) continue
      done.add(at + told)
      const shut = (c.closed || []).find(rule => shuts(rule, at))
      if (shut) bad.push(`${l}: its prompt names ${at}, which its seat closes (${shut})`)
      const no = told && await refusal({ tool: 'Write', file_path: at.replace(/<[^>]*>?/g, 'x') }, c, '/repo', '/home/u', async () => false)
      if (no) bad.push(`${l}: its prompt says to write ${at}, and the office would refuse: ${no.slice(0, 120)}`)
    }
  }
  if (!res.paused) {
    const ids = res.results.map(y => y.id)
    say(new Set(ids).size === ids.length, `a unit has two results: ${ids.filter((y, i) => ids.indexOf(y) !== i)}`)
    const all = new Map(res.plan.scopes.map(s => [s.id, s]))
    for (const s of res.plan.scopes) say(!s.parent || all.has(s.parent), `${s.id} belongs to a team that does not exist: ${s.parent}`)
    // nothing waits for itself, whatever was changed on the way
    const comes = (a, b, seen = new Set()) => ((all.get(a) || {}).depends_on || []).filter(d => all.has(d) && all.get(d).parent === all.get(a).parent).some(d => d === b || (!seen.has(d) && (seen.add(d), comes(d, b, seen))))
    for (const s of res.plan.scopes) say(!comes(s.id, s.id), `${s.id} waits for itself: ${res.plan.scopes.map(y => `${y.id}<${y.depends_on}`).join(' ')}`)
    // what a part may change lies inside what its team registered
    for (const s of res.plan.scopes) { const t = all.get(s.parent); if (t) for (const w of s.writes || []) { const k = y => { const i = y.search(/[*?[{]/); return (i >= 0 ? y.slice(0, y.lastIndexOf('/', i) + 1) : y).replace(/\/+$/, '') }; say((t.writes || []).some(v => k(w) === k(v) || k(w).startsWith(k(v) + '/')), `${s.id} may change ${w}, which its team ${t.id} did not register`) } }
    // a unit starts only when what it needs on its level has ended; its team's contract comes first; the joiner comes last
    const firstOf = id => calls.findIndex(c => { const q = c.split(':'); return q[1] === id && ['contract', 'solver', 'seat', 'lead', 'join'].includes(q[0]) })
    const lastOf = id => calls.reduce((n, c, i) => (c.split(':')[1] === id ? i : n), -1)
    for (const s of res.plan.scopes) for (const d of s.depends_on || []) { const t = all.get(d); if (!t || t.parent !== s.parent || firstOf(s.id) < 0 || firstOf(d) < 0) continue
      const circle = (a, b, seen = new Set()) => a === b || (!seen.has(a) && (seen.add(a), ((all.get(a) || {}).depends_on || []).concat((all.get(a) || {}).after || []).some(y => all.has(y) && circle(y, b, seen))))
      if (!circle(d, s.id) && !(t.after || []).length) say(lastOf(d) < firstOf(s.id), `${s.id} started before ${d}, which it needs, had ended (${lastOf(d)} > ${firstOf(s.id)})`) }
    for (const s of res.plan.scopes.filter(y => y.team)) { const j = calls.findIndex(c => c.startsWith(`join:${s.id}:`)); if (j >= 0) for (const k of res.plan.scopes.filter(y => y.parent === s.id)) say(lastOf(k.id) < j, `team ${s.id} was joined before its part ${k.id} had ended`) }
    // two units that may change the same files never work at the same time
    const key = y => { const i = y.search(/[*?[{]/); return (i >= 0 ? y.slice(0, y.lastIndexOf('/', i) + 1) : y).replace(/\/+$/, '') }, hit = (a, b) => (a.writes || []).some(m => (b.writes || []).some(n => { const p = key(m), q = key(n); return p === q || p.startsWith(q + '/') || q.startsWith(p + '/') }))
    const line = s => { const o = []; for (let y = all.get(s.parent); y && !o.includes(y); y = all.get(y.parent)) o.push(y); return o }
    const maker = l => /^(solver|join|repair|put-back):/.test(l) && all.get(l.split(':')[1])
    for (const [l, others] of Object.entries(beside)) { const a = maker(l); if (!a) continue
      for (const m of others) { const b = maker(m); if (b && b !== a && !line(a).includes(b) && !line(b).includes(a) && hit(a, b)) { bad.push(`${l} and ${m} worked at the same time and both may change the same files`); break } } }
    // the files hold the version that is kept, or whoever reads of the part is told that they do not
    // (the last attempt to put them back decides; one whose agent died left no result)
    for (const s of res.plan.scopes) { const last = calls.filter(c => [`put-back:${s.id}`, `put-back:${s.id}:repair`].includes(c)).pop(), back = Object.keys(x.results).filter(k => last && k.startsWith(`${last}|`)), told = Object.entries(prompts).filter(([l, p]) => /^(L\d+:)?(synthesizer|join)/.test(l) && p.includes(`/scopes/${s.id}/`) && p.split('\n').some(t => /hold the work of/.test(t) && t.includes(`/scopes/${s.id}/`)))
      if (back.length && back.every(k => x.results[k].restored)) say(!told.length, `${s.id}: its files were put back, and ${told.map(([l]) => l)} is told otherwise`) }
    // a small point a reviewer saw stays with the result, unless the check of a repair that was kept says by its number that it is gone
    for (const [key, v] of Object.entries(x.results)) { const m = /^(?:L\d+:)?debunk:(.+):\d+\|/.exec(key), y = m && res.results.find(q => q.id === m[1]); if (!y || y.final === 'debunked' || v.core_verdict === 'core_refuted') continue
      const c = (Object.entries(x.results).find(([k]) => new RegExp(`^(?:L\\d+:)?repair-check:${m[1].replace(/\./g, '\\.')}\\|`).test(k)) || [])[1], given = Object.entries(prompts).find(([l]) => l.replace(/^L\d+:/, '') === `repair:${m[1]}`)
      for (const f of v.fixable_flaws || []) if (!(y.caveats || []).includes(f)) { const n = given && (new RegExp(`^(\\d+)\\. ${f.replace(/[.*+?^$()|[\]\\]/g, '\\$&')}$`, 'm').exec(given[1]) || [])[1]; say(c && c.repaired && Array.isArray(c.points_left) && n && !c.points_left.includes(+n), `${m[1]}: "${f}" got lost`) } }
    // units kept apart hear nothing of each other
    for (const s of res.plan.scopes) for (const o of s.apart || []) { const p = prompts[`solver:${s.id}:r1`]; if (p && all.has(o)) say(!new RegExp(`- ${o.replace(/\./g, '\\.')}( \\[|:)`).test(p), `${s.id} is kept apart from ${o} and is told about it`) }
    // the ceiling holds, but for the few agents that are always allowed (appeals, sorting, the end of the run)
    if (tight.maxAgents) say(res.budget.agents <= Math.max(tight.maxAgents, 0) + 12, `${res.budget.agents} agents with a ceiling of ${tight.maxAgents}`)
    say(!!res.synthesis, 'no synthesis')
    // the same launch again, with what the first one finished: no agent runs twice, whatever finishes first this time
    again = await run(engine, 'org', depth, { ...extra, ...(first ? { trials: { ...first.trials, places: 1 + Math.floor(pool() * 12), before: 20 } } : {}), plan: JSON.parse(JSON.stringify(plan)), delay: l => Math.floor(rng(hash(l) ^ 77)() * 3), files: { '/r.js': x.results }, replay: ['/r.js'] }).catch(e => ({ calls: [], threw: e }))
    say(!again.threw, `a second launch threw: ${again.threw}`)
    // (a first launch that left optional steps out for its budget is taken further by the second one, and what rests on them changes)
    const short = logs.some(l => /^skipping |not started: the budget|the budget left checks/.test(l))
    if (!again.threw && !short && !tight.maxAgents && !tight.maxPct && !res.stoppedForBudget && !again.res.stoppedForBudget) { // (a look at the plan that failed is not taken again once its parts have begun; the list of calls the reflector gets is then shorter by it)
      const noLook = calls.some(c => /^rethink:/.test(c) && !Object.keys(x.results).some(y => y.startsWith(`${c}|`)))
      const redo = again.calls.filter(c => !(noLook && c === 'reflector') && Object.keys(x.results).some(y => y.startsWith(`${c}|`))); say(!redo.length, `a second launch ran ${redo.length} finished agent(s) again: ${redo.slice(0, 4).join(' ')}`) }
  }
  return { bad, x, again, depth, tight }
}
export async function fuzz(engine, runs, first = 1) {
  const out = []
  for (let i = 0; i < runs; i += 40) { const seeds = Array.from({ length: Math.min(40, runs - i) }, (_, k) => first + i + k)
    for (const [s, b] of await Promise.all(seeds.map(async s => [s, await fuzzOne(engine, s)]))) if (b.length) out.push([s, b]) }
  return out
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const here = path.dirname(fileURLToPath(import.meta.url)), a = process.argv.slice(2)
  const engine = a.find(y => /\.js$/.test(y)) || path.join(here, '..', 'engine', 'crucible-engine.js'), [runs, first] = a.filter(y => /^\d+$/.test(y)).map(Number)
  const out = await fuzz(engine, runs || 200, first || 1)
  for (const [s, b] of out.slice(0, 40)) console.log(`seed ${s}: ${b.slice(0, 3).join('\n         ')}`)
  console.log(`${out.length} of ${runs || 200} random runs broke a rule`)
  process.exit(out.length ? 1 : 0)
}
