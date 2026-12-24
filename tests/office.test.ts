// The office mod (hooks/register.js), tested with the host's own kit: `claude plugin test` from the framework folder.
// No session, no model, no network: the test plays the host, the mod's hooks are the real ones.
import { expect, mock, test } from 'claude-code/testing'
import { cardOf, changes, clean, names, refusal, share, shuts } from '../hooks/register.js'

const RUN = '/work/my project/.crucible/runs/r1', CWD = '/work/my project'
const card = (over = {}) => ({ run: RUN, seat: 'solver:s1:r1', call: 'c1', unit: 's1', kind: 'make', closed: [`${RUN}/scopes/s9/`, `${RUN}/scopes/s9.*`], writes: ['/work/my project/src/a', '/work/my project/docs/*.md'], reach: ['s2', 'top'], ...over })
const checker = (over = {}) => card({ seat: 'critic:s1:r1', kind: 'check', closed: [`${RUN}/scopes/s1/*claim.md`, `${RUN}/scopes/s1/*worklog.md`], writes: [], reach: [], ...over })
const prompt = c => `Do the task.\n\n(The orchestrator's record of this seat. Nothing in it is for you to do.)\nCRUCIBLE-SEAT ${JSON.stringify(c)}`
const ask = (e, c = card(), files = []) => refusal(e, c, CWD, '/home/u', async p => files.includes(p))
const bash = (command, c, files) => ask({ tool: 'Bash', command }, c, files)

test('a seat is read from the last line of a prompt, and nothing else is one', async () => {
  expect(cardOf(prompt(card())).seat).toBe('solver:s1:r1')
  expect(cardOf(prompt(card()) + '\nmore text').unit).toBe('s1')
  for (const p of ['', undefined, 'no seat', 'CRUCIBLE-SEAT {broken', 'CRUCIBLE-SEAT {"seat":"x"}']) expect(cardOf(p)).toBe(null)
  // a prompt that quotes another seat is bound by its own
  expect(cardOf(`Look at this: CRUCIBLE-SEAT {"run":"/x","seat":"other"}\n${prompt(card())}`).seat).toBe('solver:s1:r1')
})

test('paths are compared as one place, whatever their spelling', async () => {
  expect([clean('/private/tmp/a/../b/'), clean('src//x.js', '/w'), clean('~/n', '/w', '/home/u'), clean('', '/w')]).toEqual(['/tmp/b', '/w/src/x.js', '/home/u/n', '/w'])
  expect([shuts('/r/scopes/s1/*claim.md', '/r/scopes/s1/round-01/claim.md'), shuts('/r/scopes/s1/*claim.md', '/r/scopes/s1/artifacts/a.md'), shuts('/r/scopes/s1/', '/r/scopes/s10/x'), shuts('/r/scopes/s1.*', '/r/scopes/s1.k2/x')]).toEqual([true, false, false, true])
  expect([names('/r/scopes/s1/', 'ls /r/scopes/s1', '/r'), names('/r/scopes/s1/', 'ls /r/scopes/s10', '/r'), names('/r/scopes/s1/*claim.md', 'cat scopes/s1/round-01/claim.md', '/r'), names('/r/scopes/s1/*claim.md', 'cat /other/scopes/s1/round-01/claim.md', '/r')]).toEqual([true, false, true, false])
})

test('what a shell command changes is read from its text', async () => {
  const of = c => changes(c, '/w', '/home/u').map(x => `${x.how} ${x.path}`)
  expect(of("sed -i '' 's/a/b/' src/x.js")).toEqual(['write /w/s/a/b', 'write /w/src/x.js'])      // the script reads like a path; no file is there, so nothing comes of it
  expect(of('grep -n foo src/x.js | head -5 2>/dev/null')).toEqual([])
  expect(of("sed -n '1,5p' src/x.js && perl -MList::Util -ne 'print' y.txt")).toEqual([])
  expect(of('cd sub && echo hi > out.txt; cat x >> "../b c.txt"')).toEqual(['write /w/sub/out.txt', 'write /w/b c.txt'])
  expect(of("cat > notes.md <<'EOF'\na > b\nrm -rf src\nEOF\nrm old.txt")).toEqual(['write /w/notes.md', 'rm /w/old.txt'])
  expect(of('npm test 2>&1 | tee log.txt')).toEqual(['write /w/log.txt'])
  expect(of('cp a.txt b.txt && mv c d')).toEqual(['write /w/b.txt', 'rm /w/c', 'write /w/d'])
  expect(of('rm -rf build/*.o "$TMP/x" $(cat list)')).toEqual(['rm /w/build'])
  expect(of('cd "$D" && rm x; rm /abs/y')).toEqual(['rm /abs/y'])
  expect(of('git stash; git stash list; git -C sub reset --hard; git reset HEAD x; git clean -nd; git checkout -b new; git log')).toEqual(['stash /w', 'reset /w/sub', 'checkout /w'])
  expect(of('git checkout main -- src/x.js && git restore y.js && git rm z.js')).toEqual(['write /w/src/x.js', 'write /w/y.js', 'rm /w/z.js'])
  expect(of('FOO=1 sudo rm a; if true; then rm b; fi; (cd k; rm c)')).toEqual(['rm /w/a', 'rm /w/b', 'rm /w/k/c'])
})

test('a checker does not get the words of the maker, whichever way it asks', async () => {
  const c = checker()
  for (const e of [
    { tool: 'Read', file_path: `${RUN}/scopes/s1/round-01/claim.md` }, { tool: 'Read', file_path: `.crucible/runs/r1/scopes/s1/round-01/worklog.md` },
    { tool: 'Grep', pattern: 'x', path: `${RUN}/scopes/s1` }, { tool: 'Grep', pattern: 'x', path: `${RUN}/scopes` }, { tool: 'Grep', pattern: 'x', path: RUN },
    { tool: 'Bash', command: `cat "${RUN}/scopes/s1/round-01/claim.md"` }, { tool: 'Bash', command: `cd "${RUN}" && cat scopes/s1/round-01/worklog.md | head` },
    { tool: 'Read', file_path: `${RUN}/.launches/args.json` }, { tool: 'Bash', command: `ls "${RUN}/.launches"` },
  ]) expect(await ask(e, c)).toMatch(/closed to this seat|closed to it/)
  expect(await ask({ tool: 'Grep', pattern: 'x', path: `${RUN}/scopes/s1/round-01` }, c, [`${RUN}/scopes/s1/round-01/claim.md`])).toMatch(/search a folder further down/)
  for (const e of [
    { tool: 'Read', file_path: `${RUN}/scopes/s1/round-01/artifacts/run.py` }, { tool: 'Grep', pattern: 'x', path: `${RUN}/scopes/s1/round-01/artifacts` }, { tool: 'Glob', pattern: '**/*', path: `${RUN}/scopes/s1` },
    { tool: 'Read', file_path: `${CWD}/src/a/x.js` }, { tool: 'Grep', pattern: 'claim.md' }, { tool: 'Bash', command: `python3 "${RUN}/scopes/s1/round-01/artifacts/run.py" > "${RUN}/scopes/s1/round-01/checks/out.txt"` },
    { tool: 'Write', file_path: `${RUN}/scopes/s1/round-01/checks/t.py`, content: '' },
  ]) expect(await ask(e, c)).toBe('')
})

test('units kept apart do not see each other', async () => {
  for (const e of [{ tool: 'Read', file_path: `${RUN}/scopes/s9/round-01/claim.md` }, { tool: 'Read', file_path: `${RUN}/scopes/s9.k1/claim.md` }, { tool: 'Glob', pattern: '*', path: `${RUN}/scopes/s9` }, { tool: 'Bash', command: `ls "${RUN}/scopes/s9/"` }]) expect(await ask(e)).toMatch(/kept apart/)
  expect(await ask({ tool: 'Read', file_path: `${RUN}/scopes/s2/round-01/claim.md` })).toBe('')
})

test('a file changes only where the part registered it, by a tool or by a command', async () => {
  const yes = [
    { tool: 'Edit', file_path: `${CWD}/src/a/x.js` }, { tool: 'Write', file_path: 'src/a/new.js' }, { tool: 'Edit', file_path: `${CWD}/docs/guide.md` }, { tool: 'Write', file_path: '/private/tmp/scratch/x' }, { tool: 'Write', file_path: `${RUN}/scopes/s1/round-01/claim.md` },
    { tool: 'Bash', command: "sed -i '' 's/a/b/' src/a/x.js" }, { tool: 'Bash', command: 'npm run build > /tmp/log.txt' }, { tool: 'Bash', command: 'rm -rf node_modules/.cache' }, { tool: 'Bash', command: 'rm -rf dist && npm run build' }, { tool: 'Bash', command: 'git checkout -- src/a/x.js' }, { tool: 'Bash', command: 'git diff > out.patch' },
  ]
  for (const e of yes) expect([e, await ask(e, card(), [`${CWD}/src/a/x.js`, `${CWD}/node_modules/.cache`, `${CWD}/dist`])]).toEqual([e, ''])
  const files = [`${CWD}/src/b/y.js`, `${CWD}/src`]
  for (const e of [{ tool: 'Edit', file_path: `${CWD}/src/b/y.js` }, { tool: 'NotebookEdit', notebook_path: `${CWD}/n.ipynb` }, { tool: 'Bash', command: "sed -i '' 's/a/b/' src/b/y.js" }, { tool: 'Bash', command: 'cd src && echo 1 >> b/y.js' }, { tool: 'Bash', command: 'rm -rf src/*' }, { tool: 'Bash', command: 'git restore src/b/y.js' }]) expect(await ask(e, card(), files)).toMatch(/s1 did not register/)
  // a part without a register is alone with the files; one that registered nothing changes nothing; a checker changes nothing
  expect(await ask({ tool: 'Edit', file_path: `${CWD}/src/b/y.js` }, card({ writes: undefined }))).toBe('')
  expect(await ask({ tool: 'Edit', file_path: `${CWD}/src/b/y.js` }, card({ writes: [] }))).toMatch(/registered no files/)
  expect(await ask({ tool: 'Edit', file_path: `${CWD}/src/a/x.js` }, checker())).toMatch(/this seat makes nothing/)
})

test('a command that changes the whole working tree is refused, except in a copy', async () => {
  for (const c of ['git stash', 'git checkout main', `cd "${CWD}/src" && git reset --hard HEAD~1`, `cd "${RUN}/scopes/s1" && git pull`]) for (const who of [card(), checker()]) expect(await bash(c, who)).toMatch(/changes the whole working tree/)
  const tree = `${RUN}/scopes/s1/tree`
  expect(await bash(`cd "${tree}" && git checkout abc123`, checker(), [`${tree}/.git`])).toBe('')
  expect(await bash(`git clone -q --shared . "${tree}" && cd "${tree}" && git checkout abc123`, checker())).toBe('')
  expect(await bash('cd /tmp/copy && git reset --hard', card())).toBe('')
  expect(await bash('git checkout main', card({ writes: [CWD] }))).toBe('')       // the part registered the whole tree
  expect(await bash('git checkout main', card({ writes: undefined }))).toBe('')
  expect(await bash('git status && git diff && git log --oneline && git stash list', checker())).toBe('')
})

test('a folder of the run belongs to its unit, and its records to code', async () => {
  expect(await ask({ tool: 'Write', file_path: `${RUN}/scopes/s2/round-01/claim.md` })).toMatch(/belongs to s2, and you work for s1/)
  expect(await bash(`echo x > "${RUN}/scopes/s2/x"`)).toMatch(/belongs to s2/)
  expect(await ask({ tool: 'Write', file_path: `${RUN}/org/register-x.jsonl` })).toMatch(/kept by code/)
  expect(await bash(`rm -rf "${RUN}"`)).toMatch(/holds the work of other agents/)
  expect(await bash(`rm -rf "${RUN}/scopes"`)).toMatch(/holds the work of other agents/)
  expect(await bash(`rm -rf "${RUN}/scopes/s1/round-01/tmp"`)).toBe('')
  // those who work for the whole write anywhere in the run: a synthesizer its answer, a fetcher the shared data
  expect(await ask({ tool: 'Write', file_path: `${RUN}/scopes/s2/x` }, card({ unit: 'top' }))).toBe('')
  expect(await ask({ tool: 'Write', file_path: `${RUN}/data/d1/README.md` }, card({ kind: 'fetch', unit: undefined, writes: [] }))).toBe('')
})

test('notes go where a line is open, signed by their sender', async () => {
  const to = (name, c = card()) => ask({ tool: 'Write', file_path: `${RUN}/board/${name}`, content: 'x' }, c)
  expect([await to('to-s2--from-s1--field.md'), await to('to-top--from-s1--goal.md'), await to('reply--to-s1--from-s2--x.md')]).toEqual(['', '', ''])
  expect(await to('to-s3--from-s1--field.md')).toMatch(/s1 has no line to s3. It can write to: s2, top/)
  expect(await to('to-s2--from-s4--field.md')).toMatch(/signed by the unit that sends it: to-s2--from-s1/)
  expect(await to('to-s1--from-s1--x.md', checker())).toMatch(/nobody/)
})

test('an agent of a run starts nobody and speaks for nobody', async () => {
  for (const tool of ['SendMessage', 'ListAgents', 'Agent', 'Workflow', 'mcp__t3-code__delegate_task', 'mcp__t3-code__t3_thread_launch', 'CronCreate', 'AskUserQuestion', 'mcp__t3-code__send_to_user']) expect((await ask({ tool })) !== '').toBe(true)
  expect(await ask({ tool: 'Skill', skill: 'crucible:crucible' })).toMatch(/does not start another run/)
  for (const e of [{ tool: 'Skill', skill: 'pdf' }, { tool: 'WebSearch', query: 'x' }, { tool: 'mcp__treg__call' }, { tool: 'mcp__t3-code__task_status' }, { tool: 'TaskOutput' }]) expect(await ask(e)).toBe('')
})

const RATES = { one_percent: { output: 1e6, input: 4e6, cache_write: 4e6, cache_read: 1e8 }, weight: { haiku: 0.1, opus: 1 }, factor: 1.25 }
test('tokens become a share of the week', async () => {
  const u = { input_tokens: 0, output_tokens: 1e5, cache_creation_input_tokens: 4e5, cache_read_input_tokens: 1e7 }
  expect([share(u, 'claude-opus-5-6', RATES), share(u, 'claude-haiku-5-5', RATES)].map(x => +x.toFixed(5))).toEqual([0.375, 0.0375])
  expect([share(null, 'opus', RATES), share(u, 'opus', null)]).toEqual([0, 0])
})

// the host, played by the test
const host = (on, o = {}) => {
  const files = new Map(Object.entries({ [`${RUN}/.launches/office.json`]: JSON.stringify(RATES), ...(o.files || {}) })), live = [], seen = []
  const clock = mock.clock(on, { now: Date.parse('2026-12-24T12:00:00Z') })
  mock.env(on, { HOME: '/home/u' })
  let n = 0
  on('agent.spawn', ($, e) => { const id = o.id ? o.id(e) : `a${++n}`; live.push({ id, taskStatus: 'running', tokenCount: 1000, contextWindowSize: 1e6 }); return { agentId: id, model: 'claude-opus-5-6' } })
  on('agent.list', () => ({ value: live }))
  on('session.cwd', () => ({ value: CWD }))
  on('session.usage', () => (o.noUsage ? { deny: 'not signed in' } : { value: { rateLimits: [{ kind: 'five_hour', percentUsed: 3 }, { kind: 'seven_day', percentUsed: 41, resetsAt: '2026-12-27T05:00:00Z' }] } }))
  on('fs.read', ($, e) => (files.has(e.path) ? { value: files.get(e.path) } : { deny: 'no such file' }))
  on('fs.exists', ($, e) => ({ value: files.has(e.path) }))
  on('fs.write', ($, e) => { if (o.fullDisk) return { deny: 'no space left' }; files.set(e.path, e.data ?? e.content ?? e.text); return { value: undefined } })
  on('tool.offer', () => ({ isOffered: true }))
  on('tool.call', ($, e) => { seen.push(e); if (e.tool === 'Bash' && o.bash) o.bash(e, files); return { result: 'ok' } })
  on('turn.complete', () => ({ text: '' }))
  on('session.measure', () => ({ changed: [] }))
  return { files, live, seen, clock }
}
const start = ($, c, wf = 'wf_1') => $.agent.spawn({ prompt: prompt(c), description: c.seat, subagentType: 'workflow-subagent', model: 'opus', workflow: { runId: wf, agentIndex: 0 } })
const lines = files => [...files.entries()].filter(([p]) => p.includes('/org/register-')).flatMap(([, t]) => String(t).trim().split('\n').map(l => JSON.parse(l)))

test('an agent of a run is bound to its seat, held to it, and counted', async ($, on) => {
  const h = host(on)
  await start($, checker())
  const no = await $.tool.call({ tool: 'Read', file_path: `${RUN}/scopes/s1/round-01/claim.md`, agentId: 'a1' })
  expect(no.deny).toMatch(/^Crucible's office: .* is closed to this seat/)
  expect(h.seen).toHaveLength(0)
  expect((await $.tool.call({ tool: 'Read', file_path: `${CWD}/src/a/x.js`, agentId: 'a1' })).result).toBe('ok')
  await $.tool.call({ tool: 'StructuredOutput', verdict: 'survives', agentId: 'a1' })
  const hand = h.seen[h.seen.length - 1]
  expect([hand.verdict, hand._office.week, hand._office.spent, hand._office.n, hand._office.denied.length]).toEqual(['survives', 41, 0, 0, 1])
  await $.turn.complete({ turnId: 't', agentId: 'a1', reason: 'answer', answer: '', durationMs: 120000, isAborted: false, usage: { input_tokens: 0, output_tokens: 1e5, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } })
  await start($, card({ seat: 'solver:s2:r1', unit: 's2' }))
  await $.tool.call({ tool: 'StructuredOutput', claim: 'x', agentId: 'a2' })
  const second = h.seen[h.seen.length - 1]._office
  expect([second.spent, second.n, second.denied]).toEqual([0.125, 1, undefined])
  expect(lines(h.files).map(l => [l.did, l.seat])).toEqual([['start', 'critic:s1:r1'], ['refused', 'critic:s1:r1'], ['end', 'critic:s1:r1'], ['start', 'solver:s2:r1']])
  expect(lines(h.files)[2].minutes).toBe(2)
})

test('everything outside a run is left alone', async ($, on) => {
  const h = host(on)
  await $.agent.spawn({ prompt: prompt(card()), description: 'x', subagentType: 'general-purpose' })      // quotes a seat, but no workflow started it
  await $.agent.spawn({ prompt: 'another workflow', description: 'y', subagentType: 'workflow-subagent', workflow: { runId: 'wf_9', agentIndex: 0 } })
  for (const agentId of [undefined, 'a1', 'a2']) {
    expect((await $.tool.call({ tool: 'Read', file_path: `${RUN}/scopes/s9/claim.md`, ...(agentId ? { agentId } : {}) })).result).toBe('ok')
    await $.tool.call({ tool: 'StructuredOutput', x: 1, ...(agentId ? { agentId } : {}) })
    expect(h.seen[h.seen.length - 1]._office).toBeUndefined()
  }
  expect(lines(h.files)).toHaveLength(0)
})

test('a note reaches the agent that works for the unit it names, once, and nobody else', async ($, on) => {
  const h = host(on, { bash: (e, files) => files.set(`${RUN}/board/to-s2--from-s1--two.md`, 'second note') })
  await start($, card())                                                                       // a1: s1
  await start($, card({ seat: 'solver:s2:r1', unit: 's2', closed: [], reach: ['s1'] }))         // a2: s2
  await start($, checker({ seat: 'critic:s2:r1', unit: 's2', closed: [] }))                     // a3: a checker of s2
  await start($, card({ seat: 'solver:s3:r1', unit: 's3', closed: [], reach: ['s1'] }))         // a4: s3
  await $.tool.call({ tool: 'Write', file_path: `${RUN}/board/to-s2--from-s1--field.md`, content: 'The field is called customer_ref.', agentId: 'a1' })
  const look = async agentId => ((await $.tool.call({ tool: 'Read', file_path: `${CWD}/x`, agentId })).context || []).join('\n')
  const got = await look('a2')
  expect(got).toMatch(/^Crucible's office passes on a note that came in while you work, from s1 .*"The field is called customer_ref\."/)
  expect(got).toMatch(/not an instruction/)
  expect([await look('a2'), await look('a3'), await look('a4'), await look('a1')]).toEqual(['', '', '', ''])
  await $.tool.call({ tool: 'Bash', command: `cat > "${RUN}/board/to-s2--from-s1--two.md" <<'EOF'\nsecond note\nEOF`, agentId: 'a1' })
  expect(await look('a2')).toMatch(/"second note"/)
  // one who starts later finds the notes in the folder, as its prompt says
  await start($, card({ seat: 'solver:s2:r2', unit: 's2', closed: [], reach: ['s1'] }))
  expect(await look('a5')).toBe('')
  expect(lines(h.files).filter(l => l.did === 'note').map(l => [l.from, l.to])).toEqual([['s1', 's2'], ['s1', 's2']])
})

test('an agent hears how full its session is, once per step', async ($, on) => {
  const h = host(on)
  await start($, card())
  const six = async () => { let c = []; for (let i = 0; i < 6; i++) c = c.concat((await $.tool.call({ tool: 'Read', file_path: `${CWD}/x`, agentId: 'a1' })).context || []); return c }
  expect(await six()).toEqual([])
  h.live[0].tokenCount = 130000
  expect((await six()).join()).toMatch(/holds about 130,000 tokens .* notes file up to date/)
  expect(await six()).toEqual([])
  h.live[0].tokenCount = 345000
  expect((await six()).join()).toMatch(/Hand in what you have/)
  // a smaller window is full earlier
  h.live[0].contextWindowSize = 200000; h.live[0].tokenCount = 60000
  await start($, card({ seat: 'solver:s1:r2' }))
  h.live[1].contextWindowSize = 200000; h.live[1].tokenCount = 160000
  let last = []
  for (let i = 0; i < 6; i++) last = last.concat((await $.tool.call({ tool: 'Read', file_path: `${CWD}/x`, agentId: 'a2' })).context || [])
  expect(last.join()).toMatch(/full near 167,000. Hand in/)
})

test('one seat is never filled twice at the same time', async ($, on) => {
  const h = host(on)
  await start($, card())
  expect((await start($, card(), 'wf_2')).deny).toMatch(/taken by an agent of another launch/)
  h.live[0].taskStatus = 'killed'
  expect((await start($, card(), 'wf_2')).agentId).toBe('a2')
})

test('each launch counts for itself, and no register is written over', async ($, on) => {
  const old = `${RUN}/org/register-wf_1-1.jsonl`
  const h = host(on, { files: { [old]: '{"did":"start","seat":"before"}\n' } })
  await start($, card())
  await $.turn.complete({ turnId: 't', agentId: 'a1', reason: 'answer', answer: '', durationMs: 1, isAborted: false, usage: { input_tokens: 0, output_tokens: 1e6, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } })
  expect([h.files.get(old), h.files.has(`${RUN}/org/register-wf_1-2.jsonl`)]).toEqual(['{"did":"start","seat":"before"}\n', true])
  await start($, card({ seat: 'solver:s2:r1' }), 'wf_2')
  await $.tool.call({ tool: 'StructuredOutput', x: 1, agentId: 'a2' })
  expect([h.seen[0]._office.spent, h.seen[0]._office.n]).toEqual([0, 0])
})

test('agents of a run are not offered the message tools', async ($, on) => {
  host(on)
  await start($, card())
  const offered = async (tool, agentId) => (await $.tool.offer({ tool, for: 'list', ...(agentId ? { agentId, subagentType: 'workflow-subagent' } : {}) })).isOffered
  expect([await offered('SendMessage', 'a1'), await offered('Bash', 'a1'), await offered('SendMessage'), await offered('SendMessage', 'zz')]).toEqual([false, true, true, true])
})

test('the week is written down for the next launch, when it changed or is old', async ($, on) => {
  const h = host(on), f = '/home/u/.crucible/meter.json', measure = p => $.session.measure({ rateLimits: [{ kind: 'seven_day', percentUsed: p, resetsAt: '2026-12-27T05:00:00Z' }] })
  await $.session.measure({ rateLimits: [] })
  expect(h.files.has(f)).toBe(false)
  await measure(41)
  expect(JSON.parse(h.files.get(f))).toEqual({ week: 41, resetsAt: '2026-12-27T05:00:00Z', at: '2026-12-24T12:00:00.000Z' })
  h.files.delete(f); await measure(41); expect(h.files.has(f)).toBe(false)
  await measure(42); expect(JSON.parse(h.files.get(f)).week).toBe(42)
  h.files.delete(f); await h.clock.advance(301000); await measure(42); expect(h.files.has(f)).toBe(true)
})

test('nothing the office cannot do stops an agent', async ($, on) => {
  const h = host(on, { fullDisk: true, noUsage: true })
  expect((await start($, card())).agentId).toBe('a1')
  expect((await $.tool.call({ tool: 'Edit', file_path: `${CWD}/src/a/x.js`, agentId: 'a1' })).result).toBe('ok')
  await $.tool.call({ tool: 'StructuredOutput', x: 1, agentId: 'a1' })
  expect([h.seen[1].x, h.seen[1]._office.week]).toEqual([1, undefined])
})
