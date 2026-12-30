#!/usr/bin/env python3
"""crucible_launch.py: what stands between a request and the engine. Used through crucible_run.py:

  new <three to six word name> [--session ID] [--cwd DIR]
        a folder for a new run; prints the two files the front desk writes (request.md, context.md) and earlier runs here
  launch <runDir | its handoff> --plan | --check | --go | --approved | --resume | --continue [--changed] | --close   [options]
        prints {"workflow": {scriptPath, args}, ...}: exactly what to pass to the Workflow tool (or, as args.json, to the runner)
        --plan      plan only, for approval (the first launch)      --go       plan and work in one launch, no approval
        --check     after approved-plan.json was changed by hand: puts it in order and prices it again, no agent runs
        --approved  work, with the plan in <runDir>/approved-plan.json (written by `save` from the planning result)
        --resume    the same launch again after a pause, a crash or a stop: finished agents are not run again
        --continue  a later session goes on with a run that was stopped or reached its ceiling; --changed when the user's
                    request changed (a new plan for what is left), else the same plan with a new ceiling
        --close     after a stop: one agent writes the best answer the finished work supports, and a handoff
     options, kept for the run's later launches: --depth quick|standard|deep|max  --mode race|exhaustive|staged  --profile NAME
        --pct N|rest|own (ceiling as a share of the week; rest = what is left of it, up to its reset; own = the plan's own)
        --agents N (ceiling in agents)  --no-evolve
        --trial-places N (how many trial sessions this machine runs at once for all parts together, when the user set a number)
        --no-helpers  --helper-depth N  --code-mode yes|no  --prior <atlas.md> (repeatable)  --flag /name (a flag of the local
        additions)  --data-budget $N  --set key=<json> (any other engine argument)  --session ID
     --new-engine takes the installed engine and model table instead of the ones the run started with; --refresh-data fetches
     shared outside data again instead of reusing it
  plan <runDir>      the plan waiting for approval: the organisation as a tree, what it costs, what to look at
  status <runDir>    how far a running run is
  week               what is known about this week's allowance

Kept under <runDir>/.launches/ (agents of a run have no business there):
  options.json     what was chosen for this run              engine.json      the engine version and model table it works with
  launch-<n>.js    the engine's arguments of launch n        plan-<n>.js      the approved plan
  finished.jsonl   what every finished agent returned        replay-<k>.js    the same, for the engine
  office.json      the rates the office mod (hooks/) measures a run with
A data file is a script that only returns an object: the engine reads it itself, no agent has to carry it.
Stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA_MAX, LAUNCH_MAX = 450_000, 500_000        # bytes; the host refuses a script file over 512 KB
FRESH = 60                # minutes: a reading of the week older than this says too little about what is left
METER = Path(os.environ.get("CRUCIBLE_METER", Path.home() / ".crucible" / "meter.json"))


def lay(rd: Path) -> Path:
    return rd / ".launches"


def _read(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except Exception:
        return default


def _write(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")      # two commands may write at the same moment
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False))
    os.replace(tmp, p)


def _projects() -> Path:
    if os.environ.get("CRUCIBLE_PROJECTS"):
        return Path(os.environ["CRUCIBLE_PROJECTS"])
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"


def write_data(path: Path, obj, what: str) -> int:
    """A data file for the engine. JSON is a JavaScript expression; two line separators are the exception older parsers know.
    One field a line: an agent that searches the project meets a line of it, not half a megabyte."""
    text = json.dumps(obj, ensure_ascii=False, indent=1).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    body = f"export const meta = {{ name: 'crucible-data', description: {json.dumps(what)} }}\nreturn {text}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return len(body.encode("utf-8"))


# ── a new run ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def new(name: str, session=None, cwd=None) -> int:
    here = Path(cwd or os.getcwd()).resolve()
    home = os.environ.get("CRUCIBLE_HOME")
    base = Path(home).expanduser() if home else here / ".crucible" / "runs"
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60].strip("-") or "run"
    base.mkdir(parents=True, exist_ok=True)
    for n in range(1, 100):
        rd = base / f"{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}-{slug}{f'-{n}' if n > 1 else ''}"
        try:
            rd.mkdir(); break
        except FileExistsError:      # two runs with one name in the same second
            continue
    rd = rd.resolve()
    if not home:       # run files stay out of the project's commits; local to this checkout
        try:
            ex = subprocess.run(["git", "rev-parse", "--git-path", "info/exclude"], cwd=here, capture_output=True, text=True, timeout=20)
            if ex.returncode == 0:
                f = (here / ex.stdout.strip()).resolve()
                have = f.read_text() if f.exists() else ""
                if ".crucible/" not in have.split():
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(have + ("" if not have or have.endswith("\n") else "\n") + ".crucible/\n")
        except Exception:
            pass
    _write(lay(rd) / "options.json", {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cwd": str(here), **({"session": session} if session else {})})
    print(json.dumps({"runDir": str(rd), "request": str(rd / "request.md"), "context": str(rd / "context.md"), "earlier_runs": earlier(here)}, indent=1, ensure_ascii=False))
    return 0


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def earlier(cwd: Path, most=12) -> list:
    """Runs made under this directory, newest first: a plan may build on what they settled (--prior <atlas>)."""
    import crucible_run as cr
    out, home = [], os.environ.get("CRUCIBLE_HOME")
    places = [cwd] + ([Path(home).expanduser().resolve()] if home else [])
    for r in reversed(cr._registry_rows()):
        a = Path(r.get("runDir", "")) / "atlas.md"
        if a.exists() and any(a.is_relative_to(p) for p in places):
            out.append({"atlas": str(a), "date": str(r.get("savedAt"))[:10], "problem": str(r.get("problem", ""))[:160]})
    return out[:most]


# ── what earlier launches finished ──────────────────────────────────────────────────────────────────────────────────────

def _first_prompt(d: Path, agent: str) -> str:
    """What an agent was sent: from its transcript, or from the runner's copy. In a terminal session the host puts the
    user's own message before the brief, so everything up to the first answer counts."""
    f, sent = d / f"agent-{agent}.jsonl", []
    try:
        with f.open(errors="replace") as fh:
            for _, line in zip(range(40), fh):
                r = json.loads(line)
                if r.get("type") == "assistant":
                    break
                c = (r.get("message") or {}).get("content") if r.get("type") == "user" else None
                if c:
                    sent.append(c if isinstance(c, str) else "".join(b.get("text", "") for b in c if isinstance(b, dict)))
    except Exception:
        pass
    if sent:
        return "\n".join(sent)
    p = d / "prompts" / f"{agent}.txt"
    return p.read_text(errors="replace") if p.exists() else ""


# the two lines the engine puts at the end of every prompt (engine: cardOf; the office reads them in the same way). A record
# that is merely quoted, without the line above it, is nobody's seat.
SEAT = re.compile(r"\(The orchestrator's record of this seat\.[^\n]*\)\s*\n\s*CRUCIBLE-SEAT (?=\{)")


def card(prompt: str) -> dict:
    """The seat record every agent of a run carries as the last line of its prompt."""
    at = None
    for at in SEAT.finditer(prompt):
        pass
    try:
        return json.JSONDecoder().raw_decode(prompt[at.end():])[0] if at else {}
    except ValueError:
        return {}


def _events(d: Path) -> list:
    out = []
    try:
        for l in (d / "journal.jsonl").read_text(errors="replace").splitlines():
            try:
                out.append(json.loads(l))
            except ValueError:      # a line cut by a crash, or read while it is written
                continue
    except OSError:
        pass
    return out


def _born(rd: Path) -> float:
    """When the run began. Its files say too little: every launch writes them again."""
    t = _iso((_read(lay(rd) / "options.json", {}) or {}).get("created"))
    m = re.match(r"(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)-", rd.name)      # the name of a run folder begins with its start, in UTC
    if t is None and m:
        t = _iso("{}-{}-{}T{}:{}:{}Z".format(*m.groups()))
    return t if t is not None else min([p.stat().st_mtime for p in (rd / "problem.md", rd / "request.md", rd) if p.exists()] or [0])


def _cards(d: Path) -> list:
    return [c for a in [e.get("agentId") for e in _events(d) if e.get("type") == "started"][:3] for c in [card(_first_prompt(d, a))] if c]


def launches_of(rd: Path, more=()) -> list:
    """The transcript folders of every launch of this run, oldest first. An agent's record says which run it belongs to."""
    rd, out = Path(rd), []
    born = _born(rd)
    for j in _projects().glob("*/*/subagents/workflows/wf_*/journal.jsonl"):
        try:
            if j.stat().st_mtime >= born - 120:
                out.append(j.parent)
        except OSError:
            continue
    known = [Path(x).expanduser() for x in more if x] + [rd / ".runner"]
    seen, mine = set(), []
    for d in known + out:
        if d in seen or not (d / "journal.jsonl").exists():
            continue
        seen.add(d)
        of = {c.get("run") for c in _cards(d)}
        if str(rd) in of or (d in known and not of):      # a folder somebody named counts too, unless its agents say they are another run's
            mine.append(d)
    return sorted(mine, key=lambda d: (d / "journal.jsonl").stat().st_mtime)


def collect(rd: Path, more=()) -> dict:
    """Everything finished agents of this run returned, by seat and content; kept in the run folder, because the host
    deletes transcripts after a while. Returns {key: record}."""
    store, f = {}, lay(rd) / "finished.jsonl"
    if f.exists():
        for l in f.read_text(errors="replace").splitlines():
            try:
                r = json.loads(l)
                store[r["k"]] = r
            except Exception:
                continue
    before = len(store)
    for d in launches_of(rd, more):
        ev = _events(d)
        results = {e.get("agentId"): e.get("result") for e in ev if e.get("type") == "result"}
        for e in ev:
            a = e.get("agentId")
            if e.get("type") != "started" or results.get(a) is None:
                continue
            p = _first_prompt(d, a)
            c = card(p)
            if c.get("run") != str(rd) or not c.get("call"):
                continue
            k = f"{c.get('seat')}|{c['call']}"
            if k in store:
                continue
            m = re.search(r" --allow ([0-9.]+) --depth-max ", p)
            store[k] = {"k": k, "a": a, "t": d.name, "r": results[a], **({"allow": float(m.group(1))} if m else {})}
    if len(store) != before:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp")
        tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in store.values()))
        os.replace(tmp, f)
    return store


def write_replay(rd: Path, store: dict, skip=lambda k: False) -> list:
    for old in lay(rd).glob("replay-*.js"):
        old.unlink()
    files, part, size = [], {}, 0

    def flush():
        nonlocal part, size
        if part:
            f = lay(rd) / f"replay-{len(files) + 1}.js"
            write_data(f, part, "what finished agents of this run returned")
            files.append(str(f))
        part, size = {}, 0
    for k, r in store.items():
        n = len(json.dumps({"": {k: r["r"]}}, ensure_ascii=False, indent=1).encode())
        if skip(k) or n > DATA_MAX:       # an agent whose result does not fit runs again
            continue
        if size + n > DATA_MAX:
            flush()
        part[k] = r["r"]; size += n
    flush()
    return files


# ── the week's allowance ────────────────────────────────────────────────────────────────────────────────────────────────

USAGE = _read(REPO / "references" / "plan-usage.json", {}) or {}


def _iso(t):
    try:
        return datetime.fromisoformat(str(t).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def week() -> dict:
    """What a session with the office mod last reported about the weekly window: used %, hours to its reset, age."""
    d = _read(METER, {}) or {}
    at, reset = _iso(d.get("at")), _iso(d.get("resetsAt"))
    if d.get("week") is None or at is None or (reset and reset < time.time()):
        return {}
    return {"used": d["week"], "hours_to_reset": round((reset - time.time()) / 3600, 1) if reset else None, "resets_at": d.get("resetsAt"), "minutes_old": round((time.time() - at) / 60)}


def share_of_week(stats: dict, model: str, weights: dict) -> float:
    """Percent of a week one agent's tokens drew, in a terminal session without a promotion."""
    one = USAGE.get("one_percent") or {"output": 1.1e6, "input": 4.7e6, "cache_write": 4.1e6, "cache_read": 1.5e8}
    fam = next((f for f in weights if f in str(model or "")), "opus")
    return weights.get(fam, 1) * sum((stats.get(k) or 0) / one[k] for k in one)


def surface() -> str:
    return "cli" if os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "cli" else "other"


def base_factor(where=None, at=None) -> float:
    """What the surface, a promotion and this installation's plan multiply an agent's share of the week with."""
    import crucible_run as cr
    at, s = at or time.time(), USAGE.get("surfaces") or {}
    f = float(s.get(where or surface(), s.get("other", 1)))
    for p in USAGE.get("promotions") or []:
        if (_iso(p.get("from")) or 0) <= at < (_iso(p.get("until")) or 0):
            f *= float(p.get("factor", 1))
    return f * float((cr.LOCAL or {}).get("week_factor", 1))


def calibration() -> dict:
    """What the engine's estimates are multiplied with, learned from the last five runs that were measured: "factor" for the
    share of a week (the office mod reports what the agents drew), "pace" for the time."""
    import crucible_run as cr
    seen, took = [], []
    for r in reversed(cr._registry_rows()):
        m, e = r.get("meter") or {}, r.get("efficiency") or {}
        if m.get("measured") and m.get("expected") and m.get("factor_used") and m.get("factor_base"):
            seen.append(m["measured"] / m["expected"] * m["factor_used"] / m["factor_base"])
        if m.get("minutes_shown") and e.get("active_s") and not m.get("wrapped"):
            took.append(e["active_s"] / 60 / max(1, sum(m["minutes_shown"]) / 2) * (m.get("pace_used") or 1))
    learned = lambda xs, lo, hi: max(lo, min(hi, statistics.median(xs[:5]))) if xs else 1.0
    b = base_factor()
    return {"factor": round(b * learned(seen, 0.4, 2.5), 3), "base": round(b, 3), "runs_measured": len(seen[:5]), "pace": round(learned(took, 0.1, 4), 2)}


def factor_of(rd: Path, d: Path) -> float:
    """What the agents of one launch (its transcript folder) are priced with: the surface and the promotion of that launch."""
    n = next((c.get("launch") for c in _cards(d)), None)
    f = ((_read(lay(rd) / "office.json", {}) or {}).get("factors") or {}).get(str(n))
    j = d / "journal.jsonl"
    return float(f) if f else base_factor(at=j.stat().st_mtime if j.exists() else None)


PER_AGENT = 0.2        # percent of a week an average agent of a run on Opus draws (engine: CALIB.perAgent)


def drawn(rd: Path, more=()) -> float:
    """Percent of a week this run has drawn so far: its agents, from their tokens, and the trial sessions they started."""
    import crucible_run as cr
    import crucible_helper as hp
    w, t = _weights(rd), hp.trials(rd).get("eq", 0) * PER_AGENT * base_factor()
    for d in launches_of(rd, more):
        f = factor_of(rd, d)
        for e in _events(d):
            if e.get("type") == "started":
                st = cr._agent_stats(d / f"agent-{e.get('agentId')}.jsonl")
                t += share_of_week(st, st.get("model"), w) * f
    return t


def _weights(rd: Path) -> dict:
    e = _read(lay(rd) / "engine.json", {}) or {}
    return (e.get("routing") or {}).get("weight") or _profile("balanced").get("weight") or {"opus": 1}


# ── launching ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def _profile(name=None) -> dict:
    table = _read(REPO / "routing.json", {}) or {}
    name = name or table.get("default")
    if name not in (table.get("profiles") or {}):
        raise SystemExit(json.dumps({"error": f"unknown routing profile {name!r}; choose one of {sorted(table.get('profiles') or {})}"}))
    return {k: v for k, v in table["profiles"][name].items() if k != "about"}


def _version(f: Path):
    m = re.search(r"const ENGINE_VERSION = '([^']+)'", f.read_text())
    return m.group(1) if m else None


def _engine(rd: Path, o: dict, fresh: bool, profile=None) -> tuple:
    """The engine and the model table of this run. A run keeps the ones it started with: with others the agents would be
    asked in other words, and nothing that is finished could be used again. Returns (record, note)."""
    f, dst, src = lay(rd) / "engine.json", rd / "crucible-engine.js", REPO / "engine" / "crucible-engine.js"
    e = _read(f) or {}
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    other = bool(e) and sha(src) != e.get("sha256")
    if e and dst.exists() and not fresh:
        if sha(dst) != e.get("sha256"):
            raise SystemExit(json.dumps({"error": f"{dst} was changed since this run started; launch with --new-engine to use the installed one"}))
        if profile and _profile(profile) != e["routing"]:      # typed for this launch: the user wants other models from here on
            e["routing"] = _profile(profile)
            _write(f, e)
            return e, f"the run goes on with the model table {profile!r}: finished agents that would now run on another model or effort run again"
        now = _version(src)
        return e, (f"this run keeps the engine it started with ({e['version']}); installed is {now if now != e['version'] else 'a later build of the same version'}" if other else None)
    shutil.copyfile(src, dst)
    prof = o.get("profile") or ("thorough" if o.get("depth") in ("deep", "max") and "thorough" in (_read(REPO / "routing.json", {}) or {}).get("profiles", {}) else None)
    e = {"version": _version(dst), "sha256": sha(dst), "routing": _profile(prof), "at": _now()}
    _write(f, e)
    return e, ("this run now has the engine installed today: a finished agent whose task it words in another way runs again" if other else None)


def _texts(rd: Path) -> tuple:
    """The request in the user's words and the front desk's context: request.md and context.md with every context-continue*.md
    (v6), else the sections of an older run's problem.md and its context*.txt."""
    import crucible_run as cr
    rq = rd / "request.md"
    problem = rq.read_text(errors="replace").strip() if rq.exists() else cr._problem_text(rd)
    order = lambda p: (p.stem != "context", int(re.sub(r"\D", "", p.stem) or 1), p.name)
    files = sorted([*rd.glob("context*.md"), *rd.glob("context*.txt")], key=order)
    context = "\n\n".join(t for t in (f.read_text(errors="replace").strip() for f in files) if t)
    return problem, context


def _problem_md(rd: Path, problem: str, context: str, o: dict):
    """problem.md is what the agents read: the user's words first, unchanged."""
    flags = [f"depth {o.get('depth') or 'standard'}"] + [str(x) for x in o.get("flags") or []] + ([f"data budget {o['dataBudget']}"] if o.get("dataBudget") else [])
    (rd / "problem.md").write_text(f"# Problem (the user's own words)\n{problem}\n\n# Flags\n{', '.join(flags)}\n\n# Context (from the session the request was made in)\n{context or '(none)'}\n")


def _parse(argv: list) -> tuple:
    """(phase, options, one-time switches)"""
    phase, o, once, i = None, {}, {}, 0
    names = {"--depth": "depth", "--mode": "mode", "--profile": "profile", "--session": "session", "--data-budget": "dataBudget"}
    while i < len(argv):
        a, v = argv[i], argv[i + 1] if i + 1 < len(argv) else None
        if a in ("--plan", "--check", "--go", "--approved", "--resume", "--continue", "--close"):
            phase = a[2:]
        elif a in ("--changed", "--new-engine", "--refresh-data"):
            once[a[2:]] = True
        elif a == "--no-evolve":
            o["noReflect"] = True
        elif a == "--no-helpers":
            o["noHelpers"] = True
        elif v is None:
            raise SystemExit(json.dumps({"error": f"{a} is unknown or needs a value"}))
        else:
            i += 1
            if a in ("--agents", "--helper-depth", "--trial-places") and not re.fullmatch(r"\d+", v):
                raise SystemExit(json.dumps({"error": f"{a} takes a whole number, not {v!r}"}))
            if a in names:
                o[names[a]] = v
            elif a == "--pct":
                o["maxPct"] = v if v == "rest" else None if v == "own" else float(v.rstrip("%"))
                o["maxAgents"] = None
            elif a == "--agents":
                o["maxAgents"], o["maxPct"] = int(v), None
            elif a == "--helper-depth":
                o["helperDepth"] = int(v)
            elif a == "--trial-places":
                o["trialPlaces"] = max(1, int(v))
            elif a == "--code-mode":
                o["codeMode"] = v in ("yes", "true", "1")
            elif a == "--prior":
                o.setdefault("prior", []).append(v)
            elif a == "--flag":
                o.setdefault("flags", []).append(v)
            elif a == "--set":
                k, _, x = v.partition("=")
                try:
                    o.setdefault("set", {})[k] = json.loads(x)
                except Exception:
                    o.setdefault("set", {})[k] = x
            else:
                raise SystemExit(json.dumps({"error": f"unknown option {a}"}))
        i += 1
    if o.get("depth") not in (None, "quick", "standard", "deep", "max"):
        raise SystemExit(json.dumps({"error": f"unknown depth {o['depth']!r}"}))
    return phase, o, once


def _local_args(o: dict, session) -> dict:
    """What this installation adds to every run (~/.crucible/local/local.json): "args", and "flags": {"/name": {args}}."""
    import crucible_run as cr
    loc = cr.LOCAL or {}
    fill = lambda v: v.replace("{session}", str(session or "none")) if isinstance(v, str) else v
    out = {k: fill(v) for k, v in (loc.get("args") or {}).items()}
    for f in o.get("flags") or []:
        extra = (loc.get("flags") or {}).get(f)
        if extra is None:
            raise SystemExit(json.dumps({"error": f"{f} is not a flag of this installation's local additions"}))
        out.update({k: fill(v) for k, v in extra.items()})
    return out


def launch(rd: Path, argv: list) -> int:
    import crucible_run as cr
    import crucible_helper as hp
    rd = Path(rd).expanduser().resolve()
    rd = rd.parent if rd.is_file() else rd      # a handoff names its run
    phase, given, once = _parse(argv)
    if not phase:
        print(json.dumps({"error": "say which launch this is: --plan, --check, --go, --approved, --resume, --continue or --close"})); return 1
    if not rd.is_dir():
        print(json.dumps({"error": f"no run folder at {rd}"})); return 1
    if not any(p.exists() for p in (lay(rd) / "options.json", rd / "request.md", rd / "problem.md")):
        print(json.dumps({"error": f"{rd} is no crucible run: it holds no request"})); return 1
    of, notes = lay(rd) / "options.json", []
    o = _read(of, {}) or {}
    current = given.pop("session", None) or o.get("session")
    for k, v in given.items():
        if k in ("prior", "flags"):
            o[k] = [*(o.get(k) or []), *[x for x in v if x not in (o.get(k) or [])]]
        elif k == "set":
            o[k] = {**(o.get(k) or {}), **v}
        else:
            o[k] = v
    o.setdefault("session", current)      # texts that name a session keep the first one: a later launch must ask in the same words
    old = not (lay(rd) / "engine.json").exists() and (rd / "problem.md").exists()      # a run made before v6
    if old and phase == "continue" and "depth" not in o:
        m = re.search(r"depth chosen: (\w+)", (rd / "problem.md").read_text(errors="replace")) or re.search(r"--depth (\w+)", (rd / "problem.md").read_text(errors="replace"))
        o["depth"] = m.group(1) if m else "standard"
        f = cr.data_flag(rd)
        if f and f not in (o.get("flags") or []):
            o["flags"] = [*(o.get("flags") or []), f]
    problem, context = _texts(rd)
    if not problem:
        print(json.dumps({"error": f"write the user's request, in their own words, to {rd / 'request.md'} first"})); return 1

    store, asked = collect(rd), phase
    typed, worked = "maxPct" in given or "maxAgents" in given, o.get("last") in ("go", "approved", "replan", "close")
    # which launch this is really
    plan_file = rd / "approved-plan.json"
    if phase == "resume" and o.get("last") in ("plan", "go", "approved", "replan", "close"):
        phase = o["last"]
    elif phase == "resume":
        phase = "approved" if plan_file.exists() else "plan"
    if phase == "continue":
        if once.get("changed") or old or not (plan_file.exists() and store):
            phase = "replan"
        else:
            phase, o["continued"] = "approved", (o.get("continued") or 0) + 1
    if phase in ("close", "replan"):
        cr.build_checkpoint(rd)
    if phase == "close":
        hp.reap(rd, "the run was stopped")
    was = (_read(lay(rd) / "planned.json", {}) or {}).get("plan")
    changed = bool(was) and plan_file.exists() and _plan_key(plan_file) != was
    if asked == "approved" and changed:
        print(json.dumps({"error": f"the plan was changed after it was priced: `launch {rd} --check`, pass its output to Workflow and `save` the result (no agent runs, it takes seconds). That puts the plan in order and prints its new price; then `--approved`"})); return 1
    if phase in ("approved", "check") and not plan_file.exists():
        print(json.dumps({"error": f"there is no plan to approve in {plan_file}: launch with --plan first and `save` its result"})); return 1

    engine, note = _engine(rd, o, bool(once.get("new-engine")), given.get("profile"))
    if note:
        notes.append(note)
    n = 1 + max([int(re.sub(r"\D", "", p.stem) or 0) for p in lay(rd).glob("launch-*.js")] or [0])
    calib, used = calibration(), week()
    args = {"runDir": str(rd), "problem": problem, "context": context, "mode": o.get("mode") or "auto", "depth": o.get("depth") or "standard",
            "domainChecklist": _ref("domain-checks.md"), "orgGuide": _ref("organisation.md"), "routing": engine["routing"], "expectVersion": engine["version"],
            "calib": {"factor": calib["factor"], "pace": calib["pace"]}, "host": {**cr.host_info(), "week": used or None}, "codeMode": bool(o.get("codeMode"))}
    args.update({"home": str(Path.home()), "cwd": o.get("cwd") or (str(rd.parents[2]) if rd.parent.name == "runs" else os.getcwd())})      # how agents read "~/x" and "src/x"
    args = {k: v for k, v in args.items() if v is not None}
    args.update(_local_args(o, o.get("session")))
    if o.get("prior"):
        args["priorAtlases"] = o["prior"]
    if o.get("noReflect"):
        args["noReflect"] = True
    if o.get("dataBudget") and args.get("dataRules"):
        args["dataBudget"] = o["dataBudget"]
    if re.search(r'"(codex|openrouter):', json.dumps(engine["routing"].get("roles", {}))):
        args["sessionId"] = current      # the relay agents of other providers find their task through the session that started them
    args.update(o.get("set") or {})

    # the ceiling. One typed before the work starts is for the whole run, one typed later counts from there; the engine is
    # told what is left of it for this launch. "rest" means the rest of the week it was said in: the run stops at that
    # week's reset, and a later launch does not read it as the rest of the next one.
    say, rest = None, o.get("maxPct") == "rest"
    if rest and used and (typed or not o.get("restUntil")):
        o["restUntil"] = used.get("resets_at")
    over = bool(rest and o.get("restUntil") and time.time() > (_iso(o["restUntil"]) or 0))
    if typed:
        o["before"] = {"agents": len(store), "pct": round(drawn(rd), 2)} if worked else {}
    if o.get("maxAgents"):          # what is left of them for this launch
        args["maxAgents"] = max(1, int(o["maxAgents"]) + (o.get("before") or {}).get("agents", 0) - len(store))
    elif rest and over and asked == "resume" and worked:
        args["wrapUp"] = "the week whose allowance this run was given to use up is over, and the new one was not part of it"
        notes.append(f"the week whose rest this run was given has ended, so this launch only finishes: an answer from what is there, and a handoff. Then ask the user whether to go on in the new week (`launch {rd} --continue --pct N`)")
    elif rest and over:
        o["maxPct"] = None
        notes.append("the week whose rest was meant has ended: the plan's own ceiling holds now. Tell the user; if this week's allowance may be used up too, add --pct rest again")
    elif rest:
        if not used or used["minutes_old"] > FRESH:
            notes.append("what is left of the week is not known in this session" + (f" (the last reading is {used['minutes_old'] // 60} hours old)" if used else "") + ", so the plan's own ceiling holds; name a share to set one")
        else:
            args["maxPct"] = left = max(0.5, round(97 - float(used["used"]), 1))
            if o.get("restUntil"):
                args["restUntil"] = int(_iso(o["restUntil"]))
            say = (f"The user wants this task done as thoroughly as it deserves and gives it what is left of this week's allowance: about {left:g}% of a week. That is room, not a target."
                   + (f" It lapses in {used['hours_to_reset']:g} hours, and the run is wrapped up then with what it has: plan no more than fits into that time, and let what decides the answer come first." if used.get("hours_to_reset") else ""))
    elif o.get("maxPct"):
        args["maxPct"] = max(0.5, round(float(o["maxPct"]) - (drawn(rd) - (o.get("before") or {}).get("pct", 0)), 1))
        say = f"The user set a ceiling of about {float(o['maxPct']):g}% of a week for this run."
    # the sentence about it is part of the planner's prompt: said in other words, nothing that is finished could be used again
    if not store or "allowance" not in o or (asked == "continue" and phase == "replan") or (typed and (phase == "plan" or not worked)):
        o["allowance"] = say
    if o["allowance"]:
        args["allowance"] = o["allowance"]

    # helper sessions under solvers: their allowance is part of a solver's prompt, so it stays what the first launch said
    hh = {} if o.get("noHelpers") or phase == "close" else hp.open_run(rd)
    if hh:
        if o.get("helperDepth"):
            hh["depthMax"] = int(o["helperDepth"])
        allow = o.get("helperAllow") or next((r["allow"] for r in store.values() if r.get("allow")), None)
        planned = _read(lay(rd) / "planned.json", {}) or {}
        cost = planned.get("cost") or {}
        if not allow and phase == "approved" and (cost.get("helpers") or {}).get("allowance"):
            allow = cost["helpers"]["allowance"]
            if args.get("maxPct") and (cost.get("ceiling") or {}).get("weeklyPct"):
                allow = max(0.3, round(allow * min(1, args["maxPct"] / cost["ceiling"]["weeklyPct"]), 2))
        if allow:
            hh["allow"] = o["helperAllow"] = allow
        args["helpers"] = hh

    # sessions that parts start to try out what they make: one pool for all of them, which counts what they use
    pool = {} if phase == "close" else hp.open_pool(rd, o.get("trialPlaces"))
    if pool:
        args["trials"] = pool

    if phase == "plan":
        args["planOnly"] = True
    elif phase in ("approved", "check"):
        try:
            plan = json.loads(plan_file.read_text())
            plan = plan.get("plan", plan)
            if not plan.get("scopes"):
                raise ValueError("it has no scopes")
        except Exception as x:
            print(json.dumps({"error": f"{plan_file} is not a usable plan: {x}"})); return 1
        if phase == "check":
            args["planOnly"] = True
            if changed:
                plan["review_status"] = "changed after its review; the change was put in order by code, no second agent has read it"
        pf = lay(rd) / f"plan-{n}.js"
        write_data(pf, plan, "the approved plan of this run")
        args["planData"] = str(pf)
    elif phase == "replan":
        args.update({"continueFrom": str(rd / "checkpoint.json"), "planOnly": True})
        if (rd / "crucible-handoff.md").exists():
            args["handoff"] = str(rd / "crucible-handoff.md")
    elif phase == "close":
        args["close"] = True
    if store and phase != "close":
        drop = (lambda k: k.startswith("fetch:") or ":fetch:" in k) if once.get("refresh-data") else (lambda k: False)
        args["replay"] = write_replay(rd, store, drop)
    if args["host"].get("ends_after_min") and phase not in ("plan", "check"):
        notes.append(cr.ENDS.format(args["host"]["ends_after_min"]))
    busy = _last_activity(rd)
    if busy is not None and busy < 90:
        notes.append(f"an agent of this run was active {busy:.0f} seconds ago: make sure its earlier launch has ended (stop it first), or two launches change the same files")

    lf = lay(rd) / f"launch-{n}.js"
    size = write_data(lf, args, "the arguments of one launch of this run")
    if size > LAUNCH_MAX:
        lf.unlink()
        print(json.dumps({"error": f"the request and its context come to {size // 1000} KB and the host takes about 500 at most: put long material into files (for example {rd / 'material'}/) and name them in context.md; agents read them there"})); return 1
    _problem_md(rd, problem, context, o)
    small = {"runDir": str(rd), "launch": str(lf)}
    _write(lay(rd) / "args.json", small)         # for the standalone runner (--args)
    of_launch = (_read(lay(rd) / "office.json", {}) or {}).get("factors") or {}      # launches of one run may be priced differently (surface, promotion)
    _write(lay(rd) / "office.json", {"one_percent": USAGE.get("one_percent"), "weight": _weights(rd), "factor": calib["base"], "factors": {**of_launch, str(n): calib["base"]}})      # what the office mod counts with
    o["last"], o["factor"] = o.get("last") if phase == "check" else phase, calib["factor"]
    _write(of, o)
    print(json.dumps({"workflow": {"scriptPath": str(rd / "crucible-engine.js"), "args": small}, "launch": phase, "finished_agents_at_hand": len(store) if phase != "close" else 0,
                      **({"notes": notes} if notes else {})}, indent=1, ensure_ascii=False))
    return 0


def _ref(name: str):
    """A reference file of the skill, by the path every agent can read it at."""
    p = Path.home() / ".claude" / "skills" / "crucible" / "references" / name
    if p.exists() and p.resolve() == (REPO / "references" / name).resolve():
        return f"~/.claude/skills/crucible/references/{name}"
    p = REPO / "references" / name
    return str(p) if p.exists() else None


def _last_activity(rd: Path):
    """Seconds since an agent of this run that has not returned last wrote something; None when none is open."""
    ds = launches_of(rd)
    if not ds:
        return None
    ev = _events(ds[-1])
    done = {e.get("agentId") for e in ev if e.get("type") == "result"}
    ts = [f.stat().st_mtime for e in ev if e.get("type") == "started" and e.get("agentId") not in done for f in [ds[-1] / f"agent-{e['agentId']}.jsonl"] if f.exists()]
    return time.time() - max(ts) if ts else None


# ── showing a plan and a run ────────────────────────────────────────────────────────────────────────────────────────────

def _short(t, n):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[: n - 1] + "…"


SHAPE = {"find": "looks for everything of a kind", "settle": "weighs the evidence for and against", "estimate": "independent estimates", "trace": "follows one chain to its end"}


def _plan_key(f: Path) -> str:
    """A plan's content, whatever its layout: has it been changed since it was priced?"""
    p = _read(f, {}) or {}
    return hashlib.sha1(json.dumps(p.get("plan", p) if isinstance(p, dict) else p, sort_keys=True).encode()).hexdigest()[:16]


def _long(minutes) -> str:
    lo, hi = minutes
    if hi <= 100:
        lo, hi = max(5, 5 * round(lo / 5)), max(10, 5 * round(hi / 5))
        return f"{lo} to {hi} minutes" if lo < hi else f"{hi} minutes"
    half = lambda x: f"{max(0.5, round(x / 30) / 2):g}"
    return f"{half(lo)} to {half(hi)} hours"


def _from(at, t) -> str:
    """A text without the folder the run was started in: what is left of a path fits on a line."""
    at = str(at or "").rstrip("/")
    return str(t or "").replace(at + "/", "") if at else str(t or "")


def started_in(rd: Path):
    return (_read(lay(rd) / "options.json", {}) or {}).get("cwd")


def tree(units: list, finals=None, width=150, at=None) -> str:
    """An organisation as an indented list: every unit under the team it belongs to."""
    kids, out = {}, []
    ids = {u["id"] for u in units}
    for u in units:
        kids.setdefault(u.get("parent") if u.get("parent") in ids else None, []).append(u)

    def walk(parent, level):
        for u in kids.get(parent, []):
            n = len(kids.get(u["id"], []))
            seats = u.get("seats")
            seats = len(seats) if isinstance(seats, list) else (seats or 0)
            tag = [t for t in (f"team of {n or 'about ' + str(u.get('expected_parts') or 3)}, its results joined by one agent" if u.get("team") else SHAPE.get(u.get("shape")),
                               f"{seats} agents who do not see each other" if seats else None, "essential" if u.get("critical") else None,
                               f"needs {', '.join(u['depends_on'])}" if u.get("depends_on") else None,
                               f"changes {_short(_from(at, ', '.join(u['writes'])), 90)}" if u.get("writes") else None,
                               f"kept apart from {', '.join(u['apart'])}" if u.get("apart") else None,
                               f"is not told: {_short(u['withhold'], 90)}" if str(u.get("withhold") or "").strip() else None,
                               finals.get(u["id"]) if finals else None) if t]
            out.append(f"{'  ' * level}- {u['id']}: {_short(u.get('title'), width)}{' (' + '; '.join(tag) + ')' if tag else ''}")
            walk(u["id"], level + 1)
    walk(None, 0)
    return "\n".join(out)


def keep_plan(rd: Path, result: dict) -> str:
    """The result of a planning launch: the plan goes to approved-plan.json, where the user's changes are made and the next
    launch reads it. Returns what the front desk needs to write its message."""
    import crucible_run as cr
    f = rd / "approved-plan.json"
    if f.exists():
        cr._set_aside(f)
    # a part that is kept from before keeps what was still open on it: the planner names the part, the record knows the rest
    was = {s.get("id"): s for s in (_read(rd / "checkpoint.json", {}) or {}).get("scopes") or []}
    for e in result["plan"].get("established") or []:
        s = was.get(e.get("id"))
        if s:
            e["open"] = [{"id": x.get("id"), "severity": x.get("severity"), "class": x.get("class"), "blocks_acceptance": bool(x.get("blocking")), "issue": x.get("issue"), "failing_check": x.get("failing_check")}
                         for x in s.get("open_findings") or []]
            e["caveats"] = s["caveats"] if isinstance(s.get("caveats"), list) else list(dict.fromkeys(str(x) for v in s.get("review") or [] for k in ("material_flaws", "fixable_flaws") for x in v.get(k) or []))
    f.write_text(json.dumps(result["plan"], indent=1, ensure_ascii=False))
    _write(lay(rd) / "planned.json", {"cost": result.get("cost"), "org": result.get("org"), "at": _now(), "plan": _plan_key(f)})
    return plan_text(rd)


def plan_text(rd: Path) -> str:
    rd = Path(rd).expanduser().resolve()
    p = _read(rd / "approved-plan.json", {}) or {}
    p = p.get("plan", p)
    d = _read(lay(rd) / "planned.json", {}) or {}
    c, org, w = d.get("cost") or {}, d.get("org") or {}, week()
    est, top = c.get("estimate") or {}, c.get("ceiling") or {}
    out = [f"PLAN (for you; put it into plain words for the user). File: {rd / 'approved-plan.json'}",
           f"deliverable: {_from(started_in(rd), p.get('deliverable'))}", f"done means: {_short(p.get('success_definition'), 700)}", "parts:", tree(p.get("scopes") or [], at=started_in(rd))]
    if p.get("why_split"):
        out.append(f"why more than one part: {_short(p['why_split'], 400)}")
    if p.get("shared_data"):
        out.append("looked up once and shared: " + "; ".join(_short(x.get("what"), 120) for x in p["shared_data"]))
    if p.get("established"):
        out.append("already settled and kept: " + "; ".join(_short(x.get("title") or x.get("id"), 90) for x in p["established"]))
    if p.get("integration_notes"):
        out.append(f"how the parts come together: {_short(p['integration_notes'], 500)}")
    if p.get("rethink_after"):
        out.append(f"the plan is looked at again after: {', '.join(p['rethink_after'])}")
    for k, t in (("assumptions", "assumed"), ("risks", "risks")):
        if p.get(k):
            out.append(f"{t}: " + "; ".join(_short(x, 200) for x in p[k][:6]))
    rs = str(p.get("review_status") or "")
    if rs and not re.match(r"(approved|skipped)", rs):
        out.append(f"SAY: {rs}")
    if p.get("lint"):
        out.append("LOOK AT (found by code, still open): " + " | ".join(_short(x, 260) for x in p["lint"]))
    writes = [u["id"] for u in p.get("scopes") or [] if u.get("writes")]
    if writes:
        out.append(f"files are changed by {', '.join(writes)} only, and only after the exploring parts have reported")
    later = [x for x in p.get("later") or [] if isinstance(x, dict) and x.get("what")] if p.get("horizon") == "multi_layer" else []
    if d.get("plan") and _plan_key(rd / "approved-plan.json") != d["plan"]:
        out.append(f"cost: OUT OF DATE, the plan was changed after it was priced (it was {est.get('weeklyPct')}%, at most {top.get('weeklyPct')}%). `launch {rd} --check`, then Workflow and `save`, gives the new one; no agent runs")
        return "\n".join(out)
    if not est:
        out.append(f"cost: NOT PRICED YET. `launch {rd} --check`, then Workflow and `save`, gives the price; no agent runs")
        return "\n".join(out)
    cost = f"about {est.get('weeklyPct')}% of a week expected, wraps up at {top.get('weeklyPct')}% ({est.get('agents')} agents expected, at most {top.get('agents')}; {org.get('units')} parts, {org.get('teams')} teams)"
    out.append(f"cost: {cost}" + (f"; this week {w['used']:g}% is used" + (f" and it resets in {w['hours_to_reset']:g} hours" if w.get("hours_to_reset") else "") if w else ""))
    if c.get("trials"):
        t = c["trials"]
        out.append(f"SAY: about {t.get('weeklyPct')}% of a week of that price is for trying things out: {t.get('sessions')} sessions, {t.get('hours')} hours of them, up to {t.get('places')} side by side")
    if p.get("horizon") == "multi_layer":
        out.append("SAY: the work goes in stages. " + (f"Of that price about {(c.get('first') or {}).get('weeklyPct')}% is for the stage planned here; the rest is a rough estimate of what comes after it (" + "; ".join(f"{_short(x['what'], 90)}: about {x.get('parts') or 1} {x.get('difficulty') or 'moderate'} part(s)" for x in later) + "), planned once the first findings are in"
                   if later else "What comes after this stage is planned once the first findings are in, and is not in that price"))
    if c.get("minutes"):
        out.append(f"time: roughly {_long(c['minutes'])}, a rough guess" + (f"; SAY: that may be longer than the {w['hours_to_reset']:g} hours to the reset" if w.get("hours_to_reset") and c["minutes"][1] > 60 * w["hours_to_reset"] else ""))
    if (_read(lay(rd) / "options.json", {}) or {}).get("maxPct") == "rest":
        out.append("SAY: it uses this week's allowance only. At the reset it stops and gives what it has; going on after that is their decision")
    if c.get("critical"):
        out.append(f"essential parts (they start first and their budget is kept): {', '.join(c['critical'])}; the others give way if the budget runs short")
    return "\n".join(out)


def status(rd: Path) -> int:
    """How far a running run is, for a front desk that is asked."""
    import crucible_run as cr
    rd = Path(rd).expanduser().resolve()
    ds = launches_of(rd)
    if not ds and list(lay(rd).glob("launch-*.js")):
        print(json.dumps({"state": "starting: no agent has begun yet"})); return 0
    if not ds:
        print(json.dumps({"error": f"no launch of {rd} found"})); return 1
    ev = _events(ds[-1])
    started = {e.get("agentId"): e.get("label") for e in ev if e.get("type") == "started"}
    done = {e.get("agentId") for e in ev if e.get("type") == "result"}
    ck = json.loads(cr.build_checkpoint(rd, str(ds[-1]), write=False))
    first = [s for a in list(started)[:5] for s in [cr._agent_stats(ds[-1] / f"agent-{a}.jsonl")["first"]] if s]
    tops = [s for s in ck["scopes"] if not s.get("parent")]
    say = {"finished": "finished", "reviewed": "checked and reviewed", "in_review": "under review", "in_rounds": "being worked on and checked", "gathering": "being worked on", "contract_only": "started", "not_started": "not started"}
    units = lambda ls: {str(l).split(":")[1] for l in ls if ":" in str(l)}
    has = lambda s, xs: any(b == s["id"] or b.startswith(f"{s['id']}.") or b in (s.get("parts") or []) for b in xs)
    begun, now = units(started.values()), units(l for a, l in started.items() if a not in done)      # the first result of a part has no verdict yet
    busy = lambda s: (s["stage"] in ("not_started", "contract_only") and has(s, begun)) or (s.get("unchecked") and not s.get("rounds"))
    def state(s: dict) -> str:
        w = say["gathering"] if busy(s) else say["in_rounds"] if s.get("repair_open") else "finished and checked" if s["stage"] == "reviewed" and not s.get("review") else say.get(s["stage"], s["stage"])
        return w if not w.startswith("being ") or has(s, now) else w[len("being "):] + ", nobody is at it now"
    act = _last_activity(rd)
    print(json.dumps({"minutes": round((time.time() - _iso(min(first))) / 60) if first else None, "agents_working": len(started) - len(done & set(started)), "agents_finished": len(done),
                      "last_activity_seconds_ago": round(act) if act is not None else None, "week_percent_drawn": round(drawn(rd), 1),
                      "parts": [{"part": s.get("title") or s["id"], "state": state(s)} for s in tops]}, indent=1, ensure_ascii=False))
    return 0


def main(argv: list) -> int:
    if len(argv) >= 2 and argv[0] == "new":
        o, words, i = {}, [], 1
        while i < len(argv):
            if argv[i] in ("--session", "--cwd") and i + 1 < len(argv):
                o[argv[i][2:]] = argv[i + 1]; i += 2
            elif argv[i].startswith("-"):
                print(json.dumps({"error": f"{argv[i]} is not an option of `new <a few words> [--session ID] [--cwd FOLDER]`"})); return 1
            else:
                words.append(argv[i]); i += 1
        return new(" ".join(words), o.get("session"), o.get("cwd"))
    if len(argv) >= 2 and argv[0] == "launch":
        if argv[1] in ("--help", "-h"):
            print(__doc__); return 0
        return launch(Path(argv[1]), argv[2:])
    if len(argv) >= 2 and argv[0] == "plan":
        print(plan_text(Path(argv[1]))); return 0
    if len(argv) >= 2 and argv[0] == "status":
        return status(Path(argv[1]))
    if argv and argv[0] == "week":
        print(json.dumps({**week(), "calibration": calibration()}, indent=1)); return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.path.insert(0, str(REPO / "scripts"))
    sys.exit(main(sys.argv[1:]))
