// The office mod (hooks/register.js), tested with the host's own kit: `claude plugin test` from the framework folder.
// No session, no model, no network: the test plays the host, the mod's hooks are the real ones.
import { expect, mock, test } from 'claude-code/testing'
import { cardOf, changes, clean, meets, names, refusal, share, shuts, veil } from '../hooks/register.js'

const RUN = '/work/my project/.crucible/runs/r1', CWD = '/work/my project'
const card = (over = {}) => ({ run: RUN, seat: 'solver:s1:r1', call: 'c1', unit: 's1', kind: 'make', closed: [`${RUN}/scopes/s9/`, `${RUN}/scopes/s9.*`], writes: ['/work/my project/src/a', '/work/my project/docs/*.md'], reach: ['s2', 'top'], ...over })
const checker = (over = {}) => card({ seat: 'critic:s1:r1', kind: 'check', closed: [`${RUN}/scopes/s1/round-??/`, `${RUN}/scopes/s1/debunk/repair/`].flatMap(d => [`${d}claim.md`, `${d}worklog.md`]), writes: [], reach: [], ...over })
// a maker that corrects: the reports of those who tested its work
const corrects = (over = {}) => card({ seat: 'solver:s1:r2', closed: ['round-??/critique.md', 'round-??/critique-2.md', 'debunk/lens-?.md', 'debunk/appeal.md', 'referee/ruling.md'].map(f => `${RUN}/scopes/s1/${f}`), ...over })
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
  const says = (text, rule = '/w/.c/r/scopes/s1/*claim.md') => names(rule, text, '/w/.c/r', '/w', '/home/u')
  expect([says('ls /w/.c/r/scopes/s1', '/w/.c/r/scopes/s1/'), says('ls /w/.c/r/scopes/s10', '/w/.c/r/scopes/s1/'), says('cat scopes/s1/round-01/claim.md'), says('cat ./.c/r/scopes/s1/round-01/claim.md'), says('cat /other/scopes/s1/round-01/claim.md')]).toEqual([true, false, true, true, false])
})

test('what a shell command changes is read from its text', async () => {
  const of = c => changes(c, '/w', '/home/u').map(x => `${x.how} ${x.path}`)
  expect(of("sed -i '' 's/a/b/' src/x.js")).toEqual(['edit /w/s/a/b', 'edit /w/src/x.js'])      // the script reads like a path; no file is there, so nothing comes of it
  expect(of('grep -n foo src/x.js | head -5 2>/dev/null')).toEqual([])
  expect(of("sed -n '1,5p' src/x.js && perl -MList::Util -ne 'print' y.txt")).toEqual([])
  expect(of('cd sub && echo hi > out.txt; cat x >> "../b c.txt"')).toEqual(['write /w/sub/out.txt', 'add /w/b c.txt'])
  expect(of("cat > notes.md <<'EOF'\na > b\nrm -rf src\nEOF\nrm old.txt")).toEqual(['write /w/notes.md', 'rm /w/old.txt'])
  expect(of('npm test 2>&1 | tee log.txt')).toEqual(['write /w/log.txt'])
  expect(of('cp a.txt b.txt && mv c d')).toEqual(['write /w/b.txt', 'rm /w/c', 'write /w/d'])
  expect(of('rm -rf build/*.o "$TMP/x" $(cat list)')).toEqual(['rm /w/build'])
  expect(of('cd "$D" && rm x; rm /abs/y')).toEqual(['rm /abs/y'])
  expect(of('git stash; git stash list; git -C sub reset --hard; git reset HEAD x; git clean -nd; git checkout -b new; git log')).toEqual(['stash /w', 'reset /w/sub', 'checkout /w'])
  expect(of('git checkout main -- src/x.js && git restore y.js && git rm z.js')).toEqual(['write /w/src/x.js', 'write /w/y.js', 'rm /w/z.js'])
  expect(of('FOO=1 sudo rm a; if true; then rm b; fi; (cd k; rm c)')).toEqual(['rm /w/a', 'rm /w/b', 'rm /w/k/c'])
  expect(of('(cd /tmp/copy && (cd in; rm a) && rm b); rm c; pushd k; rm d; popd; rm e')).toEqual(['rm /tmp/copy/in/a', 'rm /tmp/copy/b', 'rm /w/c', 'rm /w/k/d', 'rm /w/e'])
  expect(of('git restore --staged x.js; git restore -S -W y.js; git stash push -m "a b" -- z.js; echo hi | tee -a log')).toEqual(['write /w/y.js', 'write /w/z.js', 'add /w/log'])
  expect(of('rsync -a ./ /tmp/t/ --exclude .git --delete; cp -t /tmp/x a b; cp a b --suffix .bak')).toEqual(['write /tmp/t', 'write /tmp/x', 'write /w/b'])
  expect(of(`echo ${'x'.repeat(60000)} > a`)).toEqual([])                       // that long it is material, not a command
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

test('what a part made is open to whoever checks it, whatever it is called', async () => {
  // an insurance claim, a patent claim, the critique of a paper: the wall is around the records, not around such names
  const A = `${RUN}/scopes/s1/round-01/artifacts`, names4 = ['insurance-claim.md', 'claim.md', 'worklog.md', 'critique.md', 'critique-of-the-paper.md']
  for (const c of [checker(), checker({ seat: 'debunk:s1:1', closed: [...checker().closed, ...corrects().closed.slice(0, 2)] }), corrects()]) {
    for (const f of names4) for (const e of [{ tool: 'Read', file_path: `${A}/${f}` }, { tool: 'Bash', command: `cat "${A}/${f}"` }, { tool: 'Bash', command: `cd "${A}" && grep -n euro ${f}` }, { tool: 'Grep', pattern: 'x', path: A }]) expect([c.seat, e, await ask(e, c, [`${A}/${f}`])]).toEqual([c.seat, e, ''])
    expect(await bash(`cat "${A}"/*.md`, c, names4.map(f => `${A}/${f}`))).toBe('')
    expect(veil(names4.map(f => `${A}/${f}:1:a line`).join('\n'), c.closed, RUN, CWD, '/home/u').n).toBe(0)
  }
})

test('a refusal names its true reason', async () => {
  const note = `${RUN}/board/to-s2--from-s9--x.md`, read = (file_path, c) => ask({ tool: 'Read', file_path }, c)
  for (const c of [card(), checker({ closed: [...checker().closed, ...card().closed] }), corrects({ closed: [...corrects().closed, ...card().closed] })]) {
    expect(await read(`${RUN}/scopes/s9/round-01/claim.md`, c)).toMatch(/kept apart, so that neither leans on the other/)
    expect(await read(note, { ...c, closed: [...c.closed, note] })).toMatch(/kept apart, so that neither leans on the other/)
    expect(await bash(`for f in "${RUN}"/board/*; do cat "$f"; done`, { ...c, closed: [...c.closed, note] }, [note])).toMatch(/kept apart, so that neither leans on the other/)
    expect(await read(`${RUN}/request.md`, { ...c, closed: [...c.closed, `${RUN}/request.md`] })).toMatch(/kept from this part on purpose/)
    expect(await read(`${RUN}/.launches/args.json`, c)).toMatch(/the run's own bookkeeping/)
  }
  expect(await read(`${RUN}/scopes/s1/round-01/claim.md`, checker())).toMatch(/without the words of whoever made it/)
  expect(await read(`${RUN}/scopes/s1/round-01/critique.md`, corrects())).toMatch(/findings, each with its check/)
  expect(await read(`${RUN}/scopes/s1/round-01/seat-2/notes.md`, card({ kind: 'seat', seat: 'seat:s1:r1:1', closed: [`${RUN}/scopes/s1/round-01/seat-2/`] }))).toMatch(/seats of one part do not see each other/)
})

test('a maker that corrects gets findings, not the reports with the verdict', async () => {
  const c = corrects(), D = `${RUN}/scopes/s1`, files = ['round-01/critique.md', 'round-01/claim.md', 'debunk/lens-2.md', 'referee/ruling.md'].map(f => `${D}/${f}`)
  for (const e of [{ tool: 'Read', file_path: files[0] }, { tool: 'Read', file_path: `${D}/round-12/critique-2.md` }, { tool: 'Read', file_path: files[2] }, { tool: 'Read', file_path: files[3] }, { tool: 'Bash', command: `cat "${files[0]}"` }, { tool: 'Bash', command: `cd "${D}" && cat round-01/critique.md referee/ruling.md` },
    { tool: 'Bash', command: `cat "${D}"/round-*/critique.md` }, { tool: 'Bash', command: `cat "${D}"/round-01/*.md` }, { tool: 'Bash', command: `cat "${D}"/debunk/lens-*.md` }, { tool: 'Bash', command: `python3 -c "print(open('${files[2]}').read())"` }]) expect([e, await ask(e, c, files)]).toEqual([e, expect.stringMatching(/closed to this seat[\s\S]*reaches you as findings/)])
  expect(await ask({ tool: 'Grep', pattern: 'x', path: `${D}/round-01` }, c, files)).toMatch(/closed to this seat .*search a folder further down/)
  for (const e of [{ tool: 'Read', file_path: files[1] }, { tool: 'Read', file_path: `${D}/round-01/attack/check.py` }, { tool: 'Bash', command: `python3 "${D}/round-01/attack/check.py"` }, { tool: 'Bash', command: `ls -R "${D}"` }, { tool: 'Read', file_path: `${D}/debunk/lens-1-work/sum.py` }, { tool: 'Grep', pattern: 'x', path: `${D}/round-01/attack` },
    { tool: 'Read', file_path: `${RUN}/scopes/s2/round-01/critique.md` }, { tool: 'Write', file_path: `${D}/round-02/claim.md`, content: '' }]) expect([e, await ask(e, c, files)]).toEqual([e, ''])
  // a search through its whole folder shows the rest and leaves their lines out
  expect(veil([`${D}/round-01/critique.md:4:refuted`, `${D}/round-01/claim.md:1:kept`, `${D}/debunk/lens-1.md:2:holds`].join('\n'), c.closed, RUN, CWD, '/home/u')).toEqual({ text: `${D}/round-01/claim.md:1:kept`, n: 2 })
})

test('nor from inside the folder, or by a pattern', async () => {
  const c = checker(), R = `${RUN}/scopes/s1/round-01`, files = [`${R}/claim.md`, `${CWD}/README.md`]
  for (const cmd of [`cd "${R}" && cat claim.md`, `cd "${R}" && ls && cat *.md`, `cat "${R}"/*.md`, `head -50 "${R}"/*`, `cd "${RUN}/scopes/s1" && cat round-*/*.md`, `cd "${R}"; wc -l < claim.md`, `for f in "${R}"/*; do cat "$f"; done`,
    `cd "${R}" && grep -n total claim.md`, `cat "${RUN}"/scopes/*/round-01/claim.md`, `cd "${R}/artifacts" && cat ../claim.md`, `python3 - <<'EOF'\nprint(open("${R}/claim.md").read())\nEOF`]) expect([cmd, await bash(cmd, c, files)]).toEqual([cmd, expect.stringMatching(/closed to this seat/)])
  for (const cmd of [`cd "${R}" && ls *.md && ls`, `cat "${R}"/artifacts/*.md`, `cat "${R}"/*.py`, 'cat *.md', `cat "${RUN}"/*/README.md`, `cd "${R}" && grep -n "claim.md" critique.md`, `find "${RUN}" -path "${RUN}/.launches" -prune -o -name '*.json' -print`,
    `grep -rn foo "${RUN}/scopes" --exclude-dir=.launches`, `cat > "${R}/critique.md" <<'EOF'\nThe file scopes/s1/round-01/claim.md was not opened.\nEOF`, `cat <<EOF > "${R}/checks/n.md"\nscopes/s1/round-01/claim.md\nEOF`]) expect([cmd, await bash(cmd, c, files)]).toEqual([cmd, ''])
  // two units that are kept apart
  expect(await bash(`cat "${RUN}"/scopes/*/round-01/result.md`)).toMatch(/kept apart/)
})

test('a pattern is refused for what it can stand for, and for nothing else', async () => {
  // a part that is not to know what the user guesses: the files with their words are closed, one by one and by folder (live on 2026-12-24)
  const c = card({ closed: ['problem.md', 'request.md', 'report.md', 'plan/', 'layers/', 'scopes/s9/', 'scopes/s9.*'].map(x => `${RUN}/${x}`) }), files = ['problem.md', 'report.md', 'plan/plan.md'].map(x => `${RUN}/${x}`)
  for (const cmd of [`cat "${RUN}"/board/*`, `cat "${RUN}"/board/*problem*`, `wc -l "${RUN}"/scopes/s2/items/*`, `cd "${RUN}/scopes/s2" && head -80 items/*.py round-01/*/*`, `cat "${RUN}"/scopes/s1/round-01/*.md`, `cat "${RUN}"/scopes/s{1,2}/round-01/result.md`, `cat "${RUN}"/data/*/x.csv`,
    `cat "${RUN}"/q*.md`, 'cat *.md', 'cat report.md', 'grep -n "plan" notes.txt', `cd "${RUN}/scopes/s1" && grep -rn plan . | head`, 'python3 -c "print(\'the plan \')"', 'echo layers and plan']) expect([cmd, await bash(cmd, c, files)]).toEqual([cmd, ''])
  for (const cmd of [`cat "${RUN}"/*.md`, `cat "${RUN}"/p*.md`, `cat "${RUN}"/pro?lem.md`, `cat "${RUN}"/{problem,context}.md`, `cd "${RUN}" && cat problem.md`, `cd "${RUN}" && cat plan/plan.md`, `cat "${RUN}"/plan/*`, `cat "${RUN}"/*/plan.md`, `cat "${RUN}"/scopes/*/round-01/*.md`, `cat "${RUN}"/scopes/s9*/x.md`,
    `cat "${RUN}/problem.md"`, 'cat .crucible/runs/r1/report.md', `python3 -c "print(open('${RUN}/request.md').read())"`]) expect([cmd, await bash(cmd, c, files)]).toEqual([cmd, expect.stringMatching(/closed to this seat/)])
  expect([meets('/r/*/x.md', '/r/.launches/'), meets('/r/a/*', '/r/*b.md'), meets('/r/a/*.py', '/r/*b.md'), meets('/r/[ab]c', '/r/ac'), meets('/r/a?', '/r/a/')]).toEqual([false, true, false, true, false])
})

test('a search through the whole project does not show the lines of closed files', async () => {
  const c = [...checker().closed, `${RUN}/.launches/`], see = t => veil(t, c, RUN, CWD, '/home/u')
  const out = ['src/a.js:3:the word', './.crucible/runs/r1/scopes/s1/round-01/claim.md:1:the word', `${RUN}/scopes/s1/round-01/worklog.md-2-the word`, '.crucible/runs/r1/.launches/launch-1.js:2:{"the word"', '.crucible/runs/r1/scopes/s1/round-01/artifacts/x.md:9:see claim.md for the word', '.crucible/runs/r2/scopes/s1/round-01/claim.md:1:another run', `Binary file ${RUN}/.launches/finished.gz matches`]
  expect(see(out.join('\n'))).toEqual({ text: [out[0], out[4], out[5]].join('\n'), n: 4 })
  expect(see('nothing of the kind')).toEqual({ text: 'nothing of the kind', n: 0 })
  expect(see('scopes/s1/round-01/claim.md').n).toBe(1)
  // a bare name is the run's own file only when the command was about the run's folder
  const own = [`${RUN}/problem.md`, `${RUN}/plan/`], lines = './problem.md:1:my guess\nplan/plan.md:2:the plan\nplans.txt:1:kept'
  expect([veil(lines, own, RUN, CWD, '/home/u', `cd "${RUN}" && grep -rn guess .`).text, veil(lines, own, RUN, CWD, '/home/u', 'grep -rn guess .').n]).toEqual(['plans.txt:1:kept', 0])
})

test('units kept apart do not see each other', async () => {
  for (const e of [{ tool: 'Read', file_path: `${RUN}/scopes/s9/round-01/claim.md` }, { tool: 'Read', file_path: `${RUN}/scopes/s9.k1/claim.md` }, { tool: 'Glob', pattern: '*', path: `${RUN}/scopes/s9` }, { tool: 'Bash', command: `ls "${RUN}/scopes/s9/"` }]) expect(await ask(e)).toMatch(/kept apart/)
  expect(await ask({ tool: 'Read', file_path: `${RUN}/scopes/s2/round-01/claim.md` })).toBe('')
})

test('a file changes only where the part registered it, by a tool or by a command', async () => {
  const yes = [
    { tool: 'Edit', file_path: `${CWD}/src/a/x.js` }, { tool: 'Write', file_path: 'src/a/new.js' }, { tool: 'Edit', file_path: `${CWD}/docs/guide.md` }, { tool: 'Write', file_path: '/private/tmp/scratch/x' }, { tool: 'Write', file_path: `${RUN}/scopes/s1/round-01/claim.md` },
    { tool: 'Bash', command: "sed -i '' 's/a/b/' src/a/x.js" }, { tool: 'Bash', command: 'npm run build > /tmp/log.txt' }, { tool: 'Bash', command: 'rm -rf node_modules/.cache' }, { tool: 'Bash', command: 'rm -rf dist && npm run build' }, { tool: 'Bash', command: 'git checkout -- src/a/x.js' },
  ]
  for (const e of yes) expect([e, await ask(e, card(), [`${CWD}/src/a/x.js`, `${CWD}/node_modules/.cache`, `${CWD}/dist`])]).toEqual([e, ''])
  const files = [`${CWD}/src/b/y.js`, `${CWD}/src`]
  for (const e of [{ tool: 'Edit', file_path: `${CWD}/src/b/y.js` }, { tool: 'NotebookEdit', notebook_path: `${CWD}/n.ipynb` }, { tool: 'Bash', command: "sed -i '' 's/a/b/' src/b/y.js" }, { tool: 'Bash', command: 'cd src && echo 1 >> b/y.js' }, { tool: 'Bash', command: 'rm -rf src/*' }, { tool: 'Bash', command: 'git restore src/b/y.js' }]) expect(await ask(e, card(), files)).toMatch(/s1 did not register/)
  // a file nobody has yet is no better: the first `npm test > test.log` would leave it in the user's project
  for (const who of [card(), checker()]) for (const cmd of ['npm test > test.log 2>&1', 'git diff > out.patch']) expect(await bash(cmd, who)).toMatch(/A log or a file of your own goes to .*\/scopes\/s1\//)
  expect(await bash('npm run build > build/log.txt', checker())).toBe('')
  expect(await ask({ tool: 'Edit', file_path: '/home/u/site/index.html' }, card({ writes: ['~/site'] }))).toBe('')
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
  for (const c of [`cp -R . "${tree}" && cd "${tree}" && git checkout HEAD~1`, `pushd "${tree}" && git checkout HEAD~1`, 'git restore --staged README.md', 'git stash push -- src/a/x.js']) expect([c, await bash(c, card(), c.startsWith('pushd') ? [`${tree}/.git`] : [])]).toEqual([c, ''])
  expect(await bash('(cd /tmp/copy && npm test); git stash', card())).toMatch(/changes the whole working tree/)
  expect(await bash('git checkout main', card({ writes: [CWD] }))).toBe('')       // the part registered the whole tree
  expect(await bash('git checkout main', card({ writes: undefined }))).toBe('')
  expect(await bash('git status && git diff && git log --oneline && git stash list', checker())).toBe('')
  // from inside the folder a part registered, too: git changes the project from any folder in it, and only clean stays below
  const git = [`${CWD}/.git`], own = card({ writes: [`${CWD}/src/a`] })
  for (const c of ['git stash', 'git checkout main', 'git reset --hard']) expect(await bash(`cd src/a && ${c}`, own, git)).toMatch(/changes the whole working tree at \/work\/my project, /)
  for (const c of ['cd src/a && git clean -fd', 'cd src/a && git checkout -- x.js']) expect([c, await bash(c, own, git)]).toEqual([c, ''])
  expect(await bash('cd src && git stash', card({ writes: [CWD] }), git)).toBe('')
})

test('a process is ended by its number or by a path of one\'s own, never by a name that others share', async () => {
  // agents of one run ended test runs with patterns such as artifacts/mutants.py, a file that every other part has as well
  for (const cmd of ['pkill -f artifacts/mutants.py', 'sleep 1; pkill -9 -f "round-01/artifacts/mutate.py" 2>/dev/null; ls', 'killall node', 'pkill -x yes', 'if true; then pkill -f junitxml; fi', 'npm test | tail -3 && sudo -n pkill -f "find / -name x.log"', 'kill -9 -1', 'kill -- -1', 'kill -s KILL -1',
    'timeout 5 pkill -f "mutants.py$"', 'pkill -9 -x sleep -U $(id -u)', 'pkill -u me', 'pkill -PIPE node', 'pkill -f "pytest-.*/test_a.*/box/d.py"',      // a $ that stands for itself; the value of an option; a signal that starts like one
    'pkill -f "/opt/homebrew/bin/node server.js"', `pkill -f "${CWD}"`, 'pkill -f /work',                                                               // paths, and everybody's
    'kill -9 $(pgrep -f mutants.py | head -1)', 'pgrep -f mutants.py | xargs kill', "ps aux | grep mutants.py | grep -v grep | awk '{print $2}' | xargs kill -9"])      // the same by a detour
    for (const who of [card(), checker()]) expect([cmd, await bash(cmd, who)]).toEqual([cmd, expect.stringMatching(/also ends what others on this machine have running.* End your own by number/)])
  for (const cmd of ['python3 x.py & echo $!', 'kill 4711 4712 2>/dev/null', 'kill -9 "$PID"', 'kill -1 4711', 'kill %1', 'pkill -P 4711; kill 4711', 'pkill -TERM --parent 4711', 'pkill -P $$', 'pkill -f "$OUT/run.py"', `pkill -f "${RUN.replace(' ', '\\ ')}/scopes/s1/round-01/x.py"`,
    `pkill -f "node .*${RUN}/scopes/s1/x.js"`, 'pkill -f "x.py /private/tmp/own/t"', 'pkill -f "^/private/tmp/own/run.py"', 'pkill -f "basetemp=/private/tmp/own/t1"', 'pgrep -fl mutants.py', 'pkill -0 -f server.js', 'command -v pkill killall >/dev/null',
    'kill 4711   # by number; pkill -f would hit the neighbours', "# it's ours; pkill x is not\nkill $PID; [ -z \"$(pgrep -f run.py)\" ] && echo gone", 'ps aux | grep node | grep "$OUT" | xargs kill',
    "echo 'pkill -f x'", 'grep -n pkill run.sh', `cat > "${RUN}/scopes/s1/stop.sh" <<'EOF'\npkill -f server.js\nEOF`, `cat <<\\EOF > "${RUN}/scopes/s1/stop.sh"\npkill -f server.js\nEOF`]) expect([cmd, await bash(cmd)]).toEqual([cmd, ''])
  // a comment is no command, whatever it holds
  expect(changes("rm a   # don't rm b; rm c\nrm d", '/w', '/home/u').map(x => x.path)).toEqual(['/w/a', '/w/d'])
})

test('a session of a model that an agent starts goes through the pool of the run', async () => {
  const pool = [`${RUN}/bin/claude`]
  for (const cmd of ['claude -p "do it" --model opus', 'cd x && claude --print < p.md | tee "$OUT"', 'nohup nice -n 10 claude -p hi &', 'for i in 1 2; do claude -p "$i" & done; wait', 'FOO=1 timeout 900 /opt/homebrew/bin/claude --model opus -p hi'])
    for (const who of [card(), checker()]) {
      expect([cmd, await bash(cmd, who, pool)]).toEqual([cmd, expect.stringMatching(/goes through this run's pool.*the same command with PATH="\/[^"]*\/bin:\$PATH" in front.*side by side/)])
      expect([cmd, await bash(cmd, who)]).toEqual([cmd, ''])      // a run without one: nothing to go through
    }
  for (const cmd of [`PATH="${RUN}/bin:$PATH" claude -p hi`, `cd x; PATH="${RUN}/bin/heavy:$PATH" ./try.sh`, `"${RUN}/bin/claude" -p hi`, 'claude --version', 'which claude', 'grep -rn "claude -p" src', `cat > "${RUN}/scopes/s1/try.sh" <<'EOF'\nclaude -p hi\nEOF`])
    expect([cmd, await bash(cmd, card(), pool)]).toEqual([cmd, ''])
  // however it is started, as far as the words of the command show it
  for (const cmd of ['env -u CLAUDECODE claude -p hi', 'timeout -k 5 60 claude -p hi', 'timeout -s KILL 90 ~/.local/bin/claude -p hi', 'gtimeout 1.5h claude -p hi', 'out="$(claude -p "hi there" --model sonnet)"', 'nohup bash -c "cd x && claude -p hi" &', "zsh -lc 'claude -p hi'", 'eval "claude -p hi"',
    'cat list | xargs -P4 -I{} claude -p {}', 'npx @anthropic-ai/claude-code -p hi', 'until claude -p hi; do sleep 1; done', 'PATH="/opt/homebrew/bin:$PATH" claude -p hi', 'python3 -c "import subprocess; subprocess.run([\'claude\', \'-p\', \'hi\'])"', 'python3 - <<\'EOF\'\nimport subprocess\nsubprocess.run(["claude", "--model", "opus", "-p", "hi"])\nEOF'])
    expect([cmd, await bash(cmd, card(), pool)]).toEqual([cmd, expect.stringMatching(/goes through this run's pool/)])
  // and one that does go through it, or starts none, is let through however it is written
  for (const cmd of [`cd "${RUN}" && ./bin/claude -p hi`, `R="${RUN}"; PATH="$R/bin:$PATH" claude -p hi`, `cd "${RUN}/scopes" && export PATH="../bin:$PATH"; claude -p hi & claude -p ho`, 'bash -c "PATH=$POOL:$PATH claude -p hi"', 'python3 - <<EOF\nenv = {"PATH": f"{run}/bin:" + p}\nsubprocess.run(["claude", "-p", "hi"], env=env)\nEOF', 'python3 try.py claude -p',
    'claude mcp add x -- npx -y -p pkg cmd', 'claude -p --help', 'git commit -m "Use \\`claude -p\\` for a try"', `git commit -m "$(cat <<'EOF'\nTry claude -p\nEOF\n)"`, 'echo "then: claude -p hi"', "echo 'x=$(claude -p hi)'"])
    expect([cmd, await bash(cmd, card(), pool)]).toEqual([cmd, ''])
  // a few lines of python or node start one by a call that is given these words, at once or by a name ...
  const py = (...lines) => ["python3 - <<'EOF'", ...lines, 'EOF'].join('\n')
  for (const cmd of [py('import subprocess as s', 's.run([', '  "claude", "--model", "sonnet",', '  "-p", prompt,', '], text=True)'), py("cmd = ['claude', '-p', x]", 'for i in range(3):', '    subprocess.Popen(cmd)'), py('p = await asyncio.create_subprocess_exec("claude", "-p", "hi")'), py('subprocess.run(["/opt/homebrew/bin/claude", "-p", "hi"])'),
    `node -e 'require("child_process").spawnSync("claude", ["-p", "hi"])'`, `cd x && uv run python -c 'import subprocess; subprocess.run(["claude", "-p", "hi"])'`, 'claude -cp "go on"', 'claude -pr abc "go on"', 'find . -name a -exec claude -p {} \\;', 'ls | xargs -I ITEM -P 4 claude -p ITEM', 'ls | xargs -0 -n1 timeout 60 claude -p', 'script -q out.log claude -p hi'])
    expect([cmd, await bash(cmd, card(), pool)]).toEqual([cmd, expect.stringMatching(/goes through this run's pool/)])
  // ... and not by naming them: a refusal that hits a harmless command costs more than a session nobody counted
  for (const cmd of [py("p = 'try.py'", 's = open(p).read()', `s = s.replace('["claude", "-p"]', '["claude", "--print"]')`, "open(p, 'w').write(s)"), py('from t import build', 'assert build("x") == ["claude", "-p", "x"]'), py('want = ["claude", "-p", "x"]', 'assert made == want'), py('print(["claude", "-p"])   # subprocess.run(["claude", "-p"])'),
    py('open("try.py", "w").write("""import subprocess', 'subprocess.run(["claude", "-p", "hi"])', '""")'), py('subprocess.run(["claude", "--version"])'), py(`subprocess.run(["${RUN}/bin/claude", "-p", "hi"])`), `PATH="${RUN}/bin:$PATH" ` + py('subprocess.run(["claude", "-p", "hi"])'), `python3 -c 'print("x")' && grep -n '"claude", "-p"' try.py`,
    `cat > "${RUN}/scopes/s1/try.py" <<'EOF'\nsubprocess.run(["claude", "-p", "hi"])\nEOF\npython3 "${RUN}/scopes/s1/try.py"`, 'find . -name claude -type d -exec mkdir -p {}/old \\;', 'find . -name "*.md" | xargs grep -l claude -p', 'ls | xargs -n1 grep -l claude -p', 'cmd=(claude -p hi); PATH="$R/bin:$PATH" "${cmd[@]}"', '. ./env.sh && claude -p hi', 'source env.sh; claude -p hi'])
    expect([cmd, await bash(cmd, card(), pool)]).toEqual([cmd, ''])
  for (const long of ['"' + 'x'.repeat(55000), "'claude',".repeat(5500), "run('claude',".repeat(4200), `c = ['claude', '-p'];`.repeat(2500), 'a = ('.repeat(9000)]) { const t = Date.now(); await bash(py(long), card(), pool); expect(Date.now() - t).toBeLessThan(1000) }
})

test('in a folder for temporary files that everybody shares, nothing is deleted by a pattern', async () => {
  // one maker removed /tmp/x_*.py to tidy up one copy of its own; nobody could say afterwards what else had been there
  const there = ['/tmp', '/var/tmp', '/var/folders', '/var/folders/4z/abc/T', '/tmp/own-4711']
  for (const cmd of ['cp a.py /tmp/x_$$.py; rm -rf "$OUT/__pycache__" /tmp/x_*.py', 'rm -f /private/tmp/pytest*', 'rm -rf /tmp/*', 'cd /tmp && rm -f run-?.log', 'mv /tmp/x_* keep/', 'rm -rf /var/folders/4z/abc/T/lens2*', 'rm -rf /var/folders/*/*/T/lens2*', 'rm -rf /tmp/build*/out', 'rm -r /var/tmp/{a,b}'])
    for (const who of [card(), checker()]) expect([cmd, await bash(cmd, who, there)]).toEqual([cmd, expect.stringMatching(/also takes away what others on this machine keep in \/.* Name your own files one by one/)])
  for (const cmd of ['rm -f /tmp/x_4711.py /tmp/x_4712.py', 'rm -rf /tmp/own-4711', 'rm -rf /tmp/own-4711/*', 'cd /tmp/own-4711 && rm -f *.log', 'd=$(mktemp -d); rm -rf "$d"', 'rm -rf /var/folders/4z/abc/T/tmp.LNuZxYjZGw', 'ls /tmp/x_*', 'cp /tmp/x_*.py /tmp/own-4711/', "echo 'rm /tmp/x_*'"]) expect([cmd, await bash(cmd, card(), there)]).toEqual([cmd, ''])
  // unless that is the task: then the part registered it
  expect(await bash('rm -f /tmp/export_*.csv', card({ writes: ['/tmp/export_*.csv'] }), there)).toBe('')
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
  // a checker passes on what is not its part's to fix, and signs as the checker
  const critic = checker({ reach: ['s2', 'top'] })
  expect([await to('to-s2--from-check-s1--cause.md', critic), await to('to-s2--from-check-s4--cause.md', critic) !== '']).toEqual(['', true])
  // a request that is there already gets a line more, as the prompt asks; nobody writes over it
  const there = `${RUN}/board/to-s2--from-s4--field.md`, line = how => bash(`echo "- s1: same here" ${how} "${there}"`, card(), [there])
  expect([await line('>>'), await line('| tee -a'), await ask({ tool: 'Edit', file_path: there, new_string: 'x' })]).toEqual(['', '', ''])
  expect(await line('>')).toMatch(/signed by the unit that sends it/)
  expect(await bash(`echo x >> "${RUN}/board/to-s3--from-s4--field.md"`, card(), [`${RUN}/board/to-s3--from-s4--field.md`])).toMatch(/no line to s3/)
})

test('an agent of a run starts nobody and speaks for nobody', async () => {
  for (const tool of ['SendMessage', 'ListAgents', 'Agent', 'Workflow', 'mcp__t3-code__delegate_task', 'mcp__t3-code__t3_thread_launch', 'CronCreate', 'AskUserQuestion', 'mcp__t3-code__send_to_user']) expect((await ask({ tool })) !== '').toBe(true)
  expect(await ask({ tool: 'Skill', skill: 'crucible:crucible' })).toMatch(/does not start another run/)
  for (const e of [{ tool: 'Skill', skill: 'pdf' }, { tool: 'WebSearch', query: 'x' }, { tool: 'mcp__data__call' }, { tool: 'mcp__t3-code__task_status' }, { tool: 'TaskOutput' }]) expect(await ask(e)).toBe('')
})

const RATES = { one_percent: { output: 1e6, input: 4e6, cache_write: 4e6, cache_read: 1e8 }, weight: { haiku: 0.1, opus: 1 }, factor: 1.25 }
test('tokens become a share of the week', async () => {
  const u = { input_tokens: 0, output_tokens: 1e5, cache_creation_input_tokens: 4e5, cache_read_input_tokens: 1e7 }
  expect([share(u, 'claude-opus-5-6', RATES), share(u, 'claude-haiku-5-5', RATES)].map(x => +x.toFixed(5))).toEqual([0.375, 0.0375])
  expect([share(null, 'opus', RATES), share(u, 'opus', null)]).toEqual([0, 0])
})

// the host, played by the test
const host = (on, o = {}) => {
  const files = new Map(Object.entries({ [`${RUN}/.launches/office.json`]: JSON.stringify(RATES), ...(o.files || {}) })), seen = []
  const clock = mock.clock(on, { now: Date.parse('2026-12-24T12:00:00Z') })
  mock.env(on, { HOME: '/home/u' })
  let n = 0
  on('agent.spawn', () => ({ agentId: `a${++n}`, model: 'claude-opus-5-6' }))
  on('session.cwd', () => ({ value: CWD }))
  on('session.usage', () => (o.noUsage ? { deny: 'not signed in' } : { value: { rateLimits: [{ kind: 'five_hour', percentUsed: 3 }, { kind: 'seven_day', percentUsed: 41, resetsAt: '2026-12-27T05:00:00Z' }] } }))
  on('fs.read', ($, e) => (files.has(e.path) ? { value: files.get(e.path).slice(e.offset || 0, e.length === undefined ? undefined : (e.offset || 0) + e.length) } : { deny: 'no such file' }))
  on('fs.stat', ($, e) => (files.has(e.path) ? { value: { kind: 'file', size: files.get(e.path).length, mtimeMs: 0, isLink: false, version: 1 } } : { deny: 'no such file' }))
  on('fs.exists', ($, e) => ({ value: files.has(e.path) }))
  on('fs.write', ($, e) => { if (o.fullDisk) return { deny: 'no space left' }; files.set(e.path, e.data ?? e.content ?? e.text); return { value: undefined } })
  on('tool.offer', () => ({ isOffered: true }))
  on('tool.call', ($, e) => { seen.push(e); if (e.tool === 'Bash') { const out = o.bash && o.bash(e, files); return { result: { stdout: out || 'ok', stderr: '', interrupted: false } } } if (e.tool === 'Grep' && o.grep) return { result: o.grep }; return e.tool === 'Workflow' ? { result: { status: 'async_launched', runId: 'wf_1', transcriptDir: '/t/wf_1' } } : { result: 'ok' } })
  on('turn.complete', () => ({ text: '' }))
  on('session.measure', () => ({ changed: [] }))
  return { files, seen, clock }
}
const start = ($, c, wf = 'wf_1') => $.agent.spawn({ prompt: prompt(c), description: c.seat, subagentType: 'workflow-subagent', model: 'opus', workflow: { runId: wf, agentIndex: 0 } })
const lines = files => [...files.entries()].filter(([p]) => p.includes('/org/register-')).flatMap(([, t]) => String(t).trim().split('\n').map(l => JSON.parse(l)))

test('what the pool of trial sessions has counted reaches the engine with every hand-in', async ($, on) => {
  const h = host(on, { files: { [`${RUN}/helpers/trials.json`]: '{"count": 7, "eq": 12.5}' } })
  await start($, card())
  await $.tool.call({ tool: 'StructuredOutput', claim: 'x', agentId: 'a1' })
  expect(h.seen[h.seen.length - 1]._office.trials).toBe(12.5)
})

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
  expect(hand._office.ends).toBe(Date.parse('2026-12-27T05:00:00Z') / 1000)      // when that week ends: a run given its rest stops there
  await $.turn.complete({ turnId: 't', agentId: 'a1', reason: 'answer', answer: '', durationMs: 120000, isAborted: false, usage: { input_tokens: 0, output_tokens: 1e5, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } })
  await start($, card({ seat: 'solver:s2:r1', unit: 's2' }))
  await $.tool.call({ tool: 'StructuredOutput', claim: 'x', agentId: 'a2' })
  const second = h.seen[h.seen.length - 1]._office
  expect([second.spent, second.n, second.denied]).toEqual([0.125, 1, undefined])
  expect(lines(h.files).map(l => [l.did, l.seat])).toEqual([['start', 'critic:s1:r1'], ['refused', 'critic:s1:r1'], ['end', 'critic:s1:r1'], ['start', 'solver:s2:r1']])
  expect(lines(h.files)[2].minutes).toBe(2)
})

test('a seat kept from the words of the user does not get them from the host either', async ($, on) => {
  const h = host(on), rows = []
  on('session.append', ($, e, next) => { rows.push(e.message.content.map(b => b.text).join('')); return next(e) })
  const typed = '[Workflow harness — user request] …:\n  /crucible Which is it? I am sure it is the pump.', say = (agentId, text, door = 'prompt') => $.session.append({ message: { role: 'user', content: [{ type: 'text', text }] }, door, agentId })
  const kept = card({ closed: [`${RUN}/problem.md`, `${RUN}/request.md`] })
  await start($, kept)
  await start($, card({ seat: 'solver:s2:r1', unit: 's2' }))
  for (const [a, c] of [['a1', kept], ['a2', card()]]) { await say(a, typed); await say(a, prompt(c)); await say(a, 'Hand in what you have.') }
  await say('a1', 'a tool said something', 'tool')
  expect(rows.map(t => (/pump/.test(t) ? 'words' : /not shown to this seat/.test(t) ? 'kept' : /CRUCIBLE-SEAT/.test(t) ? 'brief' : t))).toEqual(['kept', 'brief', 'Hand in what you have.', 'words', 'brief', 'Hand in what you have.', 'a tool said something'])
  expect(h.seen).toHaveLength(0)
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
  const h = host(on, { bash: (e, files) => { files.set(`${RUN}/board/to-s2--from-s1--two.md`, 'second note') } })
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
  // a line added to another part's note comes from whoever added it
  h.files.set(`${RUN}/board/to-s2--from-s4--field.md`, 'We need the field too.')
  await $.tool.call({ tool: 'Edit', file_path: `${RUN}/board/to-s2--from-s4--field.md`, old_string: 'too.', new_string: 'too. s1: same here', agentId: 'a1' })
  expect(await look('a5')).toMatch(/from s1 .*same here/)
  expect(lines(h.files).filter(l => l.did === 'note').map(l => [l.from, l.to])).toEqual([['s1', 's2'], ['s1', 's2'], ['s1', 's2']])
})

test('a note to a team reaches everyone who works in it, and an answer whoever asked; units kept apart hear nothing of each other', async ($, on) => {
  const h = host(on), B = `${RUN}/board`, says = (agentId, name, content) => $.tool.call({ tool: 'Write', file_path: `${B}/${name}`, content, agentId })
  const does = async (agentId, e) => { const r = await $.tool.call({ ...e, agentId }); return r.deny || (r.context || []).join('\n') }, look = id => does(id, { tool: 'Read', file_path: `${CWD}/x` })
  const seat = (unit, teams, over = {}) => start($, card({ seat: `solver:${unit}:r1`, unit, teams, closed: [], reach: ['top', ...teams], ...over }))
  await seat('n.a', ['n', 'all'], { reach: ['n', 's', 'top'], closed: [`${RUN}/scopes/n.b/`, `${RUN}/scopes/n.b.*`] })      // a1, and a2 beside it, kept apart
  await seat('n.b', ['n', 'all'], { closed: [`${RUN}/scopes/n.a/`, `${RUN}/scopes/n.a.*`] })                               // a2
  await seat('s.t', ['s', 'all'], { reach: ['s', 'n', 'top'] })                                                            // a3: in the other team
  await seat('s.o', ['s', 'all'], { closed: [`${RUN}/scopes/n.a/`] })                                                      // a4: beside it, not to hear of a1
  await seat('s', ['all'])                                                                                                 // a5: the joiner of that team
  await says('a1', 'to-s--from-n.a--amount.md', 'It is 6,300.')
  expect(await look('a3')).toMatch(/from n\.a .* to s, file .*"It is 6,300\."/)
  expect(await look('a5')).toMatch(/6,300/)
  expect([await look('a1'), await look('a2'), await look('a4')]).toEqual(['', '', ''])
  // what a part writes to its own team is for the joiner
  await says('a3', 'to-s--from-s.t--rest.md', 'Something is left over.')
  expect([await look('a4'), await look('a5')]).toEqual(['', expect.stringMatching(/left over/)])
  // a question to the other team, and its answer
  await says('a3', 'to-n--from-s.t--question.md', 'How much was it?')
  expect(await look('a2')).toMatch(/from s\.t .* to n, .*How much was it\?/)
  await says('a2', 'reply--to-n--from-s.t--question.md', 'Not mine to say.')
  expect(await look('a3')).toMatch(/from n\.b .* to s\.t, .*Not mine to say/)
  expect([await look('a1'), await look('a5')]).toEqual([expect.stringMatching(/How much/), ''])
  // the note of a unit kept apart is closed, by its name and by a pattern; the rest of the folder is not
  h.files.set(`${B}/to-s--from-n.a--amount.md`, 'It is 6,300.')
  for (const e of [{ tool: 'Read', file_path: `${B}/to-s--from-n.a--amount.md` }, { tool: 'Bash', command: `cat "${B}"/*.md` }]) expect(await does('a4', e)).toMatch(/closed to this seat/)
  for (const e of [{ tool: 'Bash', command: `ls "${B}"; cat "${B}"/to-s.o--*.md "${B}"/to-n--*.md` }, { tool: 'Read', file_path: `${B}/to-n--from-s.t--question.md` }]) expect(await does('a4', e)).toBe('')
})

test('an agent hears how full its session is, once per step', async ($, on) => {
  const h = host(on), f = '/t/wf_1/agent-a1.jsonl', holds = n => h.files.set(f, `${'x'.repeat(400000)}\n{"type":"assistant","message":{"usage":{"input_tokens":2,"cache_creation_input_tokens":1000,"cache_read_input_tokens":${n - 1502},"output_tokens":500}}}\n{"type":"user","message":{"content":"a file with \\"usage\\":{ in it"}}\n`)
  await $.tool.call({ tool: 'Workflow', scriptPath: 'x.js' })
  await start($, card())
  const six = async () => { let c = []; for (let i = 0; i < 6; i++) c = c.concat((await $.tool.call({ tool: 'Read', file_path: `${CWD}/x`, agentId: 'a1' })).context || []); return c }
  expect(await six()).toEqual([])                        // no transcript yet
  holds(60000); expect(await six()).toEqual([])
  holds(131000); expect(await six()).toEqual(["Crucible's office: your session holds about 130,000 tokens. A good moment to bring your notes file up to date."])
  holds(140000); expect(await six()).toEqual([])
  holds(345000); expect((await six()).join()).toMatch(/345|350,000 tokens\. Hand in what you have/)
  // the host shortens a session that is full; it fills up again, and the agent is told again
  holds(50000); expect(await six()).toEqual([])
  holds(131000); expect((await six()).join()).toMatch(/130,000 tokens\. A good moment/)
  h.files.delete(f); expect(await six()).toEqual([])      // a transcript that cannot be read says nothing about the session
  holds(131000); expect(await six()).toEqual([])
})

test('what the search tool found in closed files is taken out too', async ($, on) => {
  host(on, { grep: { mode: 'content', content: `src/a.js:1:x\n.crucible/runs/r1/scopes/s1/round-01/claim.md:3:the maker says x`, numFiles: 2, filenames: [] } })
  await start($, checker())
  const r = await $.tool.call({ tool: 'Grep', pattern: 'x', output_mode: 'content', agentId: 'a1' })
  expect([r.result.numFiles, r.result.content]).toEqual([2, expect.stringMatching(/^src\/a\.js:1:x\n\[Crucible's office: 1 line/)])
})

test('what a command printed from closed files is taken out, and the agent is told', async ($, on) => {
  host(on, { bash: () => `src/a.js:1:x\n${RUN}/scopes/s1/round-01/claim.md:1:x` })
  await start($, checker())
  const r = await $.tool.call({ tool: 'Bash', command: 'grep -rn x .', agentId: 'a1' })
  expect(r.result.stdout).toMatch(/^src\/a\.js:1:x\n\[Crucible's office: 1 line\(s\) from files of the run that are closed/)
  await start($, card({ seat: 'solver:s1:r2', closed: [] }))
  expect((await $.tool.call({ tool: 'Bash', command: 'grep -rn x .', agentId: 'a2' })).result.stdout).toMatch(/claim\.md:1:x$/)
})

test('one launch started twice does not fill a seat twice; a new launch may', async ($, on) => {
  host(on)
  const c = card({ launch: 3 })
  await start($, c)
  expect((await start($, c, 'wf_2')).deny).toMatch(/started twice, and the first one is still working/)
  expect((await start($, c, 'wf_1')).agentId).toBe('a2')                      // the same workflow, resumed by the host
  expect((await start($, card({ launch: 4 }), 'wf_3')).agentId).toBe('a3')    // stopped and launched again on purpose
  await $.turn.complete({ turnId: 't', agentId: 'a3', reason: 'aborted', answer: '', durationMs: 1, isAborted: true })
  expect((await start($, card({ launch: 4 }), 'wf_4')).agentId).toBe('a4')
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

test('a workflow of the user whose prompt quotes a seat is left alone', async ($, on) => {
  const h = host(on)
  await $.agent.spawn({ prompt: `Fix the bug this log shows:\n> CRUCIBLE-SEAT ${JSON.stringify(checker())}\nThen run the tests.`, description: 'fix', subagentType: 'workflow-subagent', workflow: { runId: 'wf_7', agentIndex: 0 } })
  expect((await $.tool.call({ tool: 'Edit', file_path: '/work/other/src/x.js', agentId: 'a1' })).result).toBe('ok')
  expect(lines(h.files)).toHaveLength(0)
})

test('an agent of a stopped launch that ends late does not count for the next one', async ($, on) => {
  const h = host(on), end = agentId => $.turn.complete({ turnId: 't', agentId, reason: 'aborted', answer: '', durationMs: 1, isAborted: true, usage: { input_tokens: 0, output_tokens: 1e6, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } })
  await start($, card({ launch: 1 }), 'wf_1')
  await start($, card({ launch: 2, seat: 'solver:s2:r1' }), 'wf_2')
  await end('a1')
  await $.tool.call({ tool: 'StructuredOutput', x: 1, agentId: 'a2' })
  expect([h.seen[0]._office.spent, h.seen[0]._office.n]).toEqual([0, 0])
  expect(lines(h.files).filter(l => l.did === 'end').map(l => l.agent)).toEqual(['a1'])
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
