export const meta = { name: 'crucible-host-probe', description: 'No agents: does the host still treat a script the way crucible and its tests expect' }
// Start it with the Workflow tool, by scriptPath, after an update of Claude Code (references/upkeep.md). It starts no agent and
// costs nothing. tests/run.mjs runs the same file on the stand-in host of tests/mock.mjs: whatever holds on one must hold on the
// other, or the tests prove nothing about a real run. (On 2026-12-24 every search part failed on the host while all tests passed,
// because the stand-in handed back values that the host copies.)
const facts = []
const fact = (what, holds) => facts.push({ what, holds: holds === true })
const refused = f => { try { f(); return false } catch (e) { return true } }
const shared = { id: 1 }, map = new Map([['k', 1]])

const side = await parallel([async () => shared, async () => map, async () => ({ shared, f: () => 1, u: undefined, day: new Date(0) }), async () => { throw new Error('meant to fail') }])
fact('parallel() hands back copies', side[0] !== shared && side[0].id === 1)
fact('a Map comes back from parallel() as an empty object', typeof side[1].get === 'undefined' && Object.keys(side[1]).length === 0)
fact('a function does not come back from parallel(), and a Date is empty', !('f' in side[2]) && Object.keys(side[2].day).length === 0)
fact('a step of parallel() that throws comes back as null, and the others stay', side[3] === null && side.length === 4)
let between = null
const line = await pipeline([1], async () => map, async v => { between = v; return v })
fact('pipeline() passes values between its stages as they are', between === map)
fact('what pipeline() hands back at the end is a copy', line[0] !== map && typeof line[0].get === 'undefined')
const all = await Promise.all([async () => shared, async () => map].map(f => f()))
fact('Promise.all hands back the values themselves', all[0] === shared && all[1].get('k') === 1)

fact('the clock is closed: Date.now() throws', refused(() => Date.now()))
fact('the clock is closed: new Date() throws', refused(() => new Date()))
fact('a given moment can be read: new Date(0)', !refused(() => new Date(0)) && new Date(0).toISOString() === '1970-01-01T00:00:00.000Z')
fact('chance is closed: Math.random() throws', refused(() => Math.random()))
fact('no process, require, fetch or queueMicrotask', [typeof process, typeof require, typeof fetch, typeof queueMicrotask].every(t => t === 'undefined'))
let waited = false
await new Promise(ok => setTimeout(() => { waited = true; ok() }, 5))
fact('setTimeout waits', waited)
fact('budget tells total, spent() and remaining()', !!budget && 'total' in budget && typeof budget.spent === 'function' && typeof budget.remaining === 'function')
let missing = ''
try { await workflow({ scriptPath: '/nowhere/crucible-host-probe.js' }) } catch (e) { missing = String((e && e.message) || e) }
fact('workflow() on a file that is not there throws, and the script goes on', missing.length > 0)

return { broken: facts.filter(f => !f.holds).map(f => f.what), held: facts.filter(f => f.holds).length, of: facts.length }
