#!/usr/bin/env python3
"""crucible run bookkeeping.

  crucible_run.py new <name> [--session ID]               a folder for a new run: where the request and its context go, earlier runs
  crucible_run.py launch <runDir> --plan|--go|--approved|--resume|--continue|--close [options]
                                                          prepare one launch; prints what to pass to the Workflow tool
  crucible_run.py plan <runDir>                           the plan that waits for approval, as a tree, with its cost
  crucible_run.py status <runDir>                         how far a running run is
  crucible_run.py tree <runDir>                           the organisation of a run and what each unit ended as
  crucible_run.py week                                    what is known about this week's allowance
                                                          (these six: scripts/crucible_launch.py, which lists every option)
  crucible_run.py save  <workflow-output-file> <runDir> [--transcript DIR] [--run-id wf_...]
                                                          take in a result, whatever it is: a plan for approval, a paused run, or a
                                                          finished one (result.json, atlas.md, index.md, registry); says what is next
  crucible_run.py index <runDir>                          rebuild index.md from result.json + the files on disk
  crucible_run.py list  [N]                               list the last N runs from ~/.crucible/registry.jsonl
  crucible_run.py metrics <runDir> [--transcript DIR]     write metrics.json for a run (finds the journal itself)
  crucible_run.py proposals [all]                         list self-improvement proposals (pending by default)
  crucible_run.py evolve-save <workflow-output-file> <dir>  record a periodic crucible-evolve result
  crucible_run.py install [--host codex]                  Claude Code: check the scripts, link the skill if it is not linked, remove copies of
                                                          the engine that versions before v6 put into ~/.claude/workflows/.
                                                          Codex: write the Codex front desk to ~/.agents/skills/crucible/SKILL.md
  crucible_run.py stage <dir> crucible-evolve.js          copy the review workflow into a folder; prints {scriptPath}
  crucible_run.py rsi <repoDir>                           the product's improvement file (RSI.md) and its open feedback items, as JSON
  crucible_run.py rsi-init <repoDir>                      create RSI.md and feedback/ in a product repo from the template
  crucible_run.py efficiency [n]                          efficiency of the last n runs (time, parallelism, loops, routes)
  crucible_run.py desk                                    what the front desk needs to know as it starts: version, this session's limits, the
                                                          week's use, whether a self-review is due, this installation's own additions
  crucible_run.py repo                                    print the framework folder's real path (symlinks resolved)
  crucible_run.py host                                    what this session's host settings mean for a run (agents at once, cache lifetime, surface)
  crucible_run.py history [N]                             runs with metrics and evolve outcomes
  crucible_run.py review-due                              is a periodic self-review due?
  crucible_run.py review-pack [--runs <runDir | file in it | part of its name> ...] [--feedback FILE]
                                                          build the pack for a self-review: the runs named, else every run on the
                                                          current engine version; per run a digest and what the user typed afterwards
  crucible_run.py digest <runDir | name>                  print one run's digest (time, budget, attempts, findings, loops, context)
  crucible_run.py probe-check <pack> [--routes R] [--provider claude|codex] [--dry]
                                                          after a review changed the engine: the probe cases whose prompt changed, on
                                                          the engine before and after; a case that turned wrong is reverted
  crucible_run.py checkpoint <runDir> [--transcript DIR]  write checkpoint.json (every unit's stage) from what its agents returned;
                                                          `launch --close` and `--continue` do it themselves
  crucible_run.py continue-info <handoff.md | runDir>     which run a handoff belongs to, and where it stands

index.md is the address map of a run: every scope's contract, round files (claim / critique /
worklog / artifacts), debunk reviews, appeal and repair, plus the workflow transcript directory
(journal.jsonl + per-agent transcripts). Nothing here is fed back into agents automatically.
Stdlib only.
"""
from __future__ import annotations

import itertools
import json
import os
import re
import sys
import time
from pathlib import Path

REGISTRY = Path(os.environ.get("CRUCIBLE_REGISTRY", Path.home() / ".crucible" / "registry.jsonl"))
REPO = Path(__file__).resolve().parent.parent
WORKFLOWS = Path.home() / ".claude" / "workflows"
# This installation's own additions (optional; never in the framework folder): ~/.crucible/local/
#   front-desk.md   extra rules for the front desk (own flags, a paid data tool); printed by `crucible_run.py desk`
#   local.json      {"paid_ledger": "<jsonl of paid calls: session, at, cost_usd, status, endpoint>", "fetch_cache": "<dir with <session>/hits.jsonl>",
#                    "data_flags": ["/name"]}   flags that survive stop and continue
LOCAL_DIR = Path(os.environ.get("CRUCIBLE_LOCAL", Path.home() / ".crucible" / "local"))
try:
    LOCAL = json.loads((LOCAL_DIR / "local.json").read_text())
except Exception:
    LOCAL = {}
LEDGER = Path(LOCAL["paid_ledger"]).expanduser() if LOCAL.get("paid_ledger") else None
CACHE = Path(LOCAL["fetch_cache"]).expanduser() if LOCAL.get("fetch_cache") else None
REVIEW_EVERY_DAYS = 7
REVIEW_PENDING_MAX = 10
PROPOSALS = Path(os.environ.get("CRUCIBLE_PROPOSALS", Path.home() / ".crucible" / "proposals"))


def _set_paused(run_dir: Path, result: dict) -> int:
    """A paused run is no answer: its agents stopped getting replies. What finished is kept for the next launch."""
    import crucible_launch as cl
    n = len(cl.collect(run_dir))
    print(f"PAUSED, not finished: {result.get('paused')}. {n} finished agent(s) are kept and will not run again.\n"
          f"next: tell the user in one line that the work paused, why, and that nothing is lost. When the limit has reset or the network is back, run `launch {run_dir} --resume` and pass its output to the Workflow tool")
    return 0


def _find_result(obj, depth=0):
    """Find the crucible-engine return object (has runDir + results) anywhere inside obj."""
    if depth > 12:
        return None
    if isinstance(obj, dict):
        if "runDir" in obj and ("results" in obj or obj.get("planOnly")):
            return obj
        for v in obj.values():
            r = _find_result(v, depth + 1)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in reversed(obj):
            r = _find_result(v, depth + 1)
            if r is not None:
                return r
    elif isinstance(obj, str) and "runDir" in obj and len(obj) > 20:
        s = obj.strip()
        start = s.find("{")
        if start >= 0:
            try:
                return _find_result(json.loads(s[start:]), depth + 1)
            except Exception:
                # try to cut at the last closing brace
                end = s.rfind("}")
                if end > start:
                    try:
                        return _find_result(json.loads(s[start:end + 1]), depth + 1)
                    except Exception:
                        return None
    return None


def parse_output(path: Path):
    text = path.read_text(errors="replace")
    candidates = []
    try:
        candidates.append(json.loads(text))
    except Exception:
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                candidates.append(json.loads(line))
            except Exception:
                continue
    if not candidates:
        candidates.append(text)
    result = None
    for c in reversed(candidates):
        result = _find_result(c)
        if result is not None:
            break
    m = re.search(r"(~?/[^\s\"']*/subagents/workflows/wf_[A-Za-z0-9_-]+)", text)
    transcript = m.group(1) if m else None
    m2 = re.search(r"\b(wf_[A-Za-z0-9-]{6,})\b", text)
    run_id = m2.group(1) if m2 else None
    return result, transcript, run_id


def _rel(p: Path, base: Path) -> str:
    try:
        return str(p.relative_to(base))
    except ValueError:
        return str(p)


def build_index(run_dir: Path) -> Path:
    res_path = run_dir / "result.json"
    result = json.loads(res_path.read_text()) if res_path.exists() else {}
    meta = json.loads((run_dir / "run-meta.json").read_text()) if (run_dir / "run-meta.json").exists() else {}
    by_id = {r["id"]: r for r in result.get("results", [])}
    lines = [f"# crucible run index", "", f"- run dir: `{run_dir}`"]
    if meta.get("transcriptDir"):
        lines.append(f"- workflow transcripts: `{meta['transcriptDir']}` (journal.jsonl = every agent's return value)")
    if meta.get("workflowRunId"):
        lines.append(f"- workflow run id: `{meta['workflowRunId']}`")
    for name in ("problem.md", "approved-plan.json", "report.md", "atlas.md"):
        if (run_dir / name).exists():
            lines.append(f"- {name}: `{name}`")
    plan_dir = run_dir / "plan"
    if any(plan_dir.rglob("*")):      # runs before v6 kept each version of the plan here
        lines.append("- plan files: " + ", ".join(f"`{_rel(p, run_dir)}`" for p in sorted(plan_dir.rglob("*")) if p.is_file()))
    for lay in result.get("layers", []) if len(result.get("layers", [])) > 1 else []:
        lines.append(f"- layer {lay.get('layer')} report: `{_rel(Path(lay['report']), run_dir)}` (scopes: {', '.join(lay.get('scopes', []))})")
    plan = result.get("plan", {})
    if plan:
        lines += ["", f"strategy **{plan.get('strategy')}**, tier {plan.get('tier')}, horizon {plan.get('horizon', 'single_pass')}, depth {result.get('depth')}, "
                  f"satisfied={result.get('satisfied')}, stoppedForBudget={result.get('stoppedForBudget')}"]
        if result.get("skipped"):
            lines.append(f"skipped scopes: {', '.join(result['skipped'])}")
        if result.get("spare"):
            lines.append(f"not needed, because another approach was enough: {', '.join(result['spare'])}")
    counts = {}
    for r in result.get("results", []):
        counts[r["final"]] = counts.get(r["final"], 0) + 1
    if counts:
        lines.append("status counts: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    lines += ["", "| scope | difficulty | final | pair outcome | rounds | attacker verdicts | debunk | best claim |", "|---|---|---|---|---|---|---|---|"]
    for r in result.get("results", []):
        lines.append(f"| {r['id']} | {r.get('difficulty', '-')} | **{r['final']}** | {r.get('pairOutcome')} | {r.get('rounds')} | "
                     f"{' → '.join(r.get('verdicts', []))} | {', '.join(r.get('debunk', []))}{' (appeal ' + r['appeal'] + ')' if r.get('appeal') else ''} | "
                     f"`{_rel(Path(r['claimPath']), run_dir) if r.get('claimPath') else '-'}` |")
    scopes_dir = run_dir / "scopes"
    if scopes_dir.exists():
        lines += ["", "## Files per scope"]
        for sd in sorted(p for p in scopes_dir.iterdir() if p.is_dir()):
            r = by_id.get(sd.name, {})
            lines += ["", f"### {sd.name}" + (f" [{r.get('final')}]: {r.get('title', '')}" if r else "")]
            if r.get("claim"):
                lines.append(f"> {r['claim'][:400]}")
            for f in sorted(sd.rglob("*")):
                if f.is_file() and "artifacts" not in f.parts:
                    lines.append(f"- `{_rel(f, run_dir)}`")
            arts = [f for f in sd.rglob("*") if f.is_file() and "artifacts" in f.parts]
            if arts:
                lines.append(f"- artifacts: {len(arts)} files under `{_rel(sd, run_dir)}/**/artifacts/`")
    syn = result.get("synthesis") or {}
    if syn:
        lines += ["", "## Synthesis", f"**{syn.get('headline', '')}** (confidence: {syn.get('confidence')})"]
        for item in syn.get("human_review_items", []):
            lines.append(f"- review: {item}")
        for c in syn.get("contradictions", []):
            lines.append(f"- contradiction: {c}")
    out = run_dir / "index.md"
    out.write_text("\n".join(lines) + "\n")
    return out


def _transcripts(meta: dict) -> dict:
    """scope id -> [(label, transcript path)] from the workflow journal."""
    out = {}
    td = meta.get("transcriptDir")
    if not td or not (Path(td) / "journal.jsonl").exists():
        return out
    for line in (Path(td) / "journal.jsonl").read_text(errors="replace").splitlines():
        try:
            e = json.loads(line)
        except Exception:
            continue
        if e.get("type") != "started" or not e.get("label"):
            continue
        parts = e["label"].split(":")
        sid = parts[1] if len(parts) > 1 and parts[0] in SCOPE_ROLES else "_run"
        out.setdefault(sid, []).append((e["label"], str(Path(td) / f"agent-{e.get('agentId')}.jsonl")))
    return out


def _set_aside(f: Path):
    """Keep an earlier session's file (e.g. a closed run's answer) instead of overwriting it."""
    if f.exists():
        stamp = time.strftime("%Y%m%d-%H%M", time.localtime(f.stat().st_mtime))
        dest, n = f.with_name(f"{f.stem}.{stamp}{f.suffix}"), 1
        while dest.exists():
            n += 1
            dest = f.with_name(f"{f.stem}.{stamp}-{n}{f.suffix}")
        f.rename(dest)


def _v43(result: dict) -> bool:
    """Did engine v4.3 or later return this result? Compared as numbers ('v4.10' and 'v5' are later than 'v4.3')."""
    m = re.match(r"v?(\d+)(?:\.(\d+))?", str(result.get("engineVersion") or ""))
    return bool(m) and (int(m.group(1)), int(m.group(2) or 0)) >= (4, 3)


def _before_results(f: Path, result: dict) -> bool:
    """Before v4.3 the synthesizer wrote report.md / crucible-handoff.md itself, after every part's claim file, and the
    closer after the --stop checkpoint (SKILL.md :136-:137). One older than the newest of these was not written by this
    session (e.g. the harness refused the write)."""
    ts = [Path(r["claimPath"]).stat().st_mtime for r in result.get("results") or [] if r.get("claimPath") and Path(r["claimPath"]).is_file()]
    if result.get("closed") and (f.parent / "checkpoint.json").is_file():  # a closer result has results: [] (engine :993)
        ts.append((f.parent / "checkpoint.json").stat().st_mtime)
    return f.exists() and bool(ts) and f.stat().st_mtime < max(ts)


def open_items_appendix(run_dir: Path, result: dict) -> str:
    """Everything the run left open, listed from its records: every blocking finding, every flaw left after a repair, every
    issue between parts, every request nobody answered. A synthesizer chooses what to say; on one run its handoff carried
    about half of the open findings. This list is complete by construction and is appended below its text."""
    res = [r for r in result.get("results") or [] if not r.get("supersededBy")]
    lines = []
    items = (result.get("plan") or {}).get("successItems") or []
    got = {x.get("id"): x for x in (result.get("synthesis") or {}).get("success_items") or [] if isinstance(x, dict)}
    if items:
        lines.append("### Items of the success definition, by owner")
        for it in items:
            g = got.get(it.get("id")) or {}
            lines.append(f"- {it.get('id')} (owner: {it.get('owner')}): {it.get('item')}  -> {g.get('status', 'not judged')}{(': ' + str(g.get('basis'))) if g.get('basis') else ''}")
    per = []
    for r in res:
        blk = [o for o in r.get("open") or [] if o.get("blocking")]
        rest = [o for o in r.get("open") or [] if not o.get("blocking")]
        left = r.get("repairLeft") or {}
        if not (blk or rest or left.get("all") or r.get("caveats") or r.get("final") in ("unconverged", "contested", "flawed", "unreviewed", "failed", "blocked", "not_started")):
            continue
        k = r.get("kept") or {}
        per.append(f"#### {r.get('id')} [{r.get('final')}{', critical' if r.get('critical') else ''}]"
                   + (f" kept version: round {k.get('round')} ({k.get('attempt')})" if k.get("round") else "") + (f"; claim file: {r.get('claimPath')}" if r.get("claimPath") else ""))
        if blk:
            per.append(f"Blocking findings still open ({len(blk)}):")
            per += [f"- {o.get('id')} [{o.get('severity')}{', ' + o['class'] if o.get('class') else ''}] {o.get('issue')} (check: {o.get('check')})" for o in blk]
        if left.get("all"):
            mat = set(left.get("material") or [])
            per.append(f"Flaws left after the repair ({len(left['all'])}, of which material: {len(mat)}):")
            per += [f"- {'[material] ' if f in mat else ''}{f}" for f in left["all"]]
        if rest:
            per.append(f"Findings that do not block ({len(rest)}):")
            per += [f"- {o.get('id')} [{o.get('class') or o.get('severity')}] {o.get('issue')}" for o in rest]
        if r.get("caveats"):
            per.append(f"Review caveats ({len(r['caveats'])}):")
            per += [f"- {c}" for c in r["caveats"]]
    if per:
        lines += ["### Open items per part"] + per
    bnd = [(r.get("id"), b) for r in res for b in r.get("boundaryIssues") or []]
    if bnd:
        lines.append(f"### Issues between parts ({len(bnd)})")
        lines += [f"- {rid} -> {', '.join(b.get('other') or []) or '(no part named)'} [{b.get('kind')}{', found by its check' if b.get('from') == 'check' else ''}]: {b.get('detail')}" for rid, b in bnd]
    board = run_dir / "board"
    if board.is_dir():
        names = {f.name for f in board.glob("*.md")}
        unanswered = sorted(n for n in names if n.startswith("to-") and f"reply--{n}" not in names)
        if unanswered:
            lines.append(f"### Requests between parts that nobody answered ({len(unanswered)}; folder {board})")
            lines += [f"- {n}" for n in unanswered]
    never = list(result.get("skipped") or [])
    if never:
        lines.append("### Parts that never started")
        lines.append("- " + ", ".join(never))
    if not lines:
        return ""
    return "\n\n---\n\n## Complete list of open items (generated from the run's records)\n\nThe text above is the judgment; this list is the full record behind it.\n\n" + "\n".join(lines) + "\n"


def the_one(result: dict) -> dict:
    """The result a run without a synthesizer hands over: its one part, or its one team and not a part of it (those finished
    before their team, so they come first in the list)."""
    rs = result.get("results") or []
    return next((r for r in rs if not r.get("parent")), rs[0] if rs else {})


def own_reply(result: dict):
    """The reply of a run with a single part. No synthesizer follows there: whoever made the part wrote it, among the artifacts
    of the version that was kept, and those who checked the part checked it. None where nothing holds, or none was written."""
    r = the_one(result)
    if not (result.get("synthesis") or {}).get("inline") or r.get("final") in NOTHING_HOLDS or not r.get("claimPath"):
        return None
    f = Path(r["claimPath"]).parent / "artifacts" / "answer.md"
    return f.read_text(errors="replace") if f.is_file() else None


def write_outputs(run_dir: Path, result: dict) -> list:
    """v4.3+: the synthesizer and closer return report, user_answer and handoff (the harness refuses subagent writes
    of these files); write them here. Earlier sessions' versions are kept next to them under a dated name."""
    syn = result.get("synthesis") or {}
    written = []
    handoff = syn.get("handoff")
    if handoff and str(handoff).strip():
        try:
            handoff = str(handoff).strip() + open_items_appendix(run_dir, result)
        except Exception as e:  # bookkeeping must never block giving the user their answer
            print(f"the generated list of open items was not appended: {e}")
    outs = [(run_dir / "report.md", syn.get("report")), (run_dir / "answer.md", syn.get("user_answer") or own_reply(result)), (run_dir / "crucible-handoff.md", handoff)]
    if len(result.get("layers") or []) > 1:
        outs += [(run_dir / "layers" / f"L{lay['layer']}" / "report.md", lay.get("reportText")) for lay in result["layers"]]
    if _v43(result):  # layer reports an earlier session left that this one does not rewrite
        outs += [(f, None) for f in sorted(run_dir.glob("layers/L*/report.md")) if f not in [o[0] for o in outs]]
    for f, text in outs:
        text = str(text).strip() + "\n" if text and str(text).strip() else None
        if text and f.exists() and f.read_text(errors="replace") == text:
            written.append(f)  # save run again on the same output: already this session's
        elif text:
            _set_aside(f)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
            written.append(f)
        elif f != run_dir / "report.md" and (_v43(result) or (syn.get("inline") and f.name == "answer.md") or _before_results(f, result)):  # report.md: write_inline_report
            # nothing returned for it (no handoff, single-part run, failed or empty synthesizer / closer): since v4.3 only
            # save writes these files, so one that is here is an earlier session's; never leave it under the current name
            _set_aside(f)
    return written


def data_flag(run_dir: Path):
    """Which of this installation's own flags (local.json: data_flags) did the user type for this run? Read only the flag
    lines of problem.md, never the problem or context text. Returns the flag, or None."""
    pf = run_dir / "problem.md"
    if not pf.exists():
        return None
    t = pf.read_text(errors="replace")
    lines = re.findall(r"^# Flags[^\n]*\n([^\n]*)", t, re.M) + re.findall(r"^# Continuation[^\n]*", t, re.M)
    for flag in LOCAL.get("data_flags") or []:
        if any(re.search(r"(?<![\w/-])" + re.escape(flag) + r"\b", l) for l in lines):
            return flag
    return None


def write_inline_report(run_dir: Path, result: dict):
    """Single-scope runs skip the synthesizer agent; write report.md from the result instead."""
    out = run_dir / "report.md"
    syn = result.get("synthesis") or {}
    if str(syn.get("report") or "").strip():
        return None
    if out.exists() and not _v43(result) and not _before_results(out, result):  # old engines had the synthesizer write report.md itself
        return None
    if not result.get("results"):
        _set_aside(out)  # e.g. the closer failed: no report from this session; one that is here is an earlier session's
        return None
    note = ("_Single-scope run: no synthesizer agent; written from the run result._" if syn.get("inline")
            else "_Fallback: the synthesizer did not write report.md; this summary is built from the run result. There is no integrated answer: read the claim files of every part before relying on any of it._")
    head = (syn.get("headline") or the_one(result).get("claim", "")) if syn.get("inline") else (syn.get("headline") or "(no integrated answer: the synthesizer failed)")
    lines = ["# crucible report", "", note, "",
             f"**Answer:** {head}", "",
             f"Confidence: {syn.get('confidence', '-')}", "",
             "| scope | difficulty | status | rounds | attacker verdicts | debunk | claim file |", "|---|---|---|---|---|---|---|"]
    for r in result["results"]:
        lines.append(f"| {r['id']} | {r.get('difficulty', '-')} | **{r['final']}** | {r.get('rounds')} | {' → '.join(r.get('verdicts', []))} | "
                     f"{', '.join(r.get('debunk', [])) or ('none (trivial: attacker checks only)' if r.get('difficulty') == 'trivial' else '-')} | "
                     f"`{_rel(Path(r['claimPath']), run_dir) if r.get('claimPath') else '-'}` |")
    for item in syn.get("human_review_items", []):
        lines.append(f"- review: {item}")
    text = "\n".join(lines) + "\n"
    if not (out.exists() and out.read_text(errors="replace") == text):  # save run again: this session's report stays
        _set_aside(out)  # v4.3+: a report.md already here is an earlier session's
        out.write_text(text)
    return out


def build_atlas(run_dir: Path) -> Path:
    result = json.loads((run_dir / "result.json").read_text()) if (run_dir / "result.json").exists() else {}
    meta = json.loads((run_dir / "run-meta.json").read_text()) if (run_dir / "run-meta.json").exists() else {}
    tr = _transcripts(meta)
    lines = ["# crucible atlas: explored surfaces", "",
             "Every trajectory of this run, whatever its outcome. Later runs and reviewers read this to avoid",
             "re-exploring settled ground: verified results can be reused, dead ends and debunked claims should not",
             "be retried without a concrete new angle. Full logs: the scope dir files and the raw agent transcripts.",
             f"", f"run: `{run_dir}`", ""]
    for e in result.get("atlas", []):
        lines += [f"## {e['id']} [{e['final']}{', ' + e['difficulty'] if e.get('difficulty') else ''}] {e.get('title', '')}", "",
                  f"- statement: {e.get('statement', '')}", f"- rounds: {e.get('rounds')}",
                  f"- best claim: {e.get('claim') or '(none)'}", f"- dir: `{e.get('dir')}`"]
        if e.get("tried"):
            lines.append("- avenues tried:")
            lines += [f"  - {t}" for t in e["tried"]]
        if e.get("untried"):
            lines.append("- known untried avenues:")
            lines += [f"  - {t}" for t in e["untried"]]
        if e.get("defects"):
            lines.append("- substantive defects raised by critics:")
            lines += [f"  - {t}" for t in e["defects"]]
        if e.get("refutations"):
            lines.append("- debunk refutations:")
            lines += [f"  - {t}" for t in e["refutations"]]
        if tr.get(e["id"]):
            lines.append("- agent transcripts:")
            lines += [f"  - {lab}: `{path}`" for lab, path in tr[e["id"]]]
        lines.append("")
    if tr.get("_run"):
        lines += ["## run-level agents", ""] + [f"- {lab}: `{path}`" for lab, path in tr["_run"]]
    out = run_dir / "atlas.md"
    out.write_text("\n".join(lines) + "\n")
    return out


def _locate_transcript(run_dir: Path):
    """The transcript folder of a run's newest launch: since v6 by the record its agents carry, before by the newest journal
    that mentions the run folder (which may also be one of a later run that quotes it)."""
    import crucible_launch as cl
    if (cl.lay(run_dir) / "options.json").exists():
        ds = cl.launches_of(run_dir)
        return (str(ds[-1]), ds[-1].name) if ds else (None, None)
    needle = str(run_dir)
    hits = sorted(cl._projects().glob("*/*/subagents/workflows/wf_*/journal.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    for j in hits[:200]:
        try:
            if needle in j.read_text(errors="replace"):
                return str(j.parent), j.parent.name
        except Exception:
            continue
    return None, None


SCRIPT_TOOLS = ("REPL",)      # Claude Code's Code Mode: the tool that runs a script which calls the other tools


CACHE_SHORT_S = 300      # the host's default cache lifetime for agents of a run (five minutes)


ENDS = ("this session was started with `claude -p`: it ends {:g} minutes after your last turn and stops a run that is still working. CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0, set before "
        "it starts (`crucible-claude -p` does it), makes it wait. A run that was stopped goes on where it was with `launch <folder> --resume` in any session")


def host_info() -> dict:
    """Facts about the host session that decide how fast and how cheaply a run goes. They are fixed when the session
    starts: a front desk can report them, not change them. Reads a few named environment variables and one key of the
    user's Claude Code settings, nothing else."""
    surface = os.environ.get("CLAUDE_CODE_ENTRYPOINT") or "unknown"
    cap_env = os.environ.get("CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS")
    default_cap = max(1, min(16, (os.cpu_count() or 4) - 2))
    try:
        cap = int(cap_env) if cap_env else default_cap
    except ValueError:
        cap = default_cap
    ttl = os.environ.get("CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL")
    if ttl not in ("5m", "1h"):
        try:
            ttl = json.loads((Path.home() / ".claude" / "settings.json").read_text()).get("subagentPromptCacheTtl")
        except Exception:
            ttl = None
    ttl = ttl if ttl in ("5m", "1h") else "5m"
    advice = []
    if not cap_env and default_cap < 10:
        advice.append(f"at most {default_cap} agents work at once in this session (the host's default for this machine); "
                      "CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS=64, set before the session starts, lets as many work at once as the plan allows")
    if ttl != "1h":
        advice.append("agents keep their cache five minutes, so a command that runs longer makes the agent pay for its whole context again; "
                      "CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL=1h, set before the session starts, avoids that")
    ends = None      # `claude -p` stops what still works in the background so many minutes after its last turn
    if surface == "sdk-cli":
        try:
            ends = int(os.environ.get("CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS") or 600000) / 60000 or None
        except ValueError:
            ends = 10
    return {"surface": surface, "max_live": cap, "max_live_set": bool(cap_env), "cache_ttl": ttl, "ends_after_min": ends,
            "code_mode_asked": os.environ.get("CLAUDE_CODE_EXPERIMENTAL_CODE_MODE") == "1",
            "usage_limit_wait": surface == "cli",     # only a terminal session waits for a usage limit to reset and carries on by itself
            "advice": advice, "how": "start the session with `crucible-claude` (it sets them), or put them in the `env` block of ~/.claude/settings.json"}


def _agent_stats(path: Path) -> dict:
    """Token usage (deduplicated per API message), tool calls and wall time of one agent transcript."""
    seen, st = set(), {"input": 0, "cache_write": 0, "cache_read": 0, "output": 0, "tool_calls": 0, "script_calls": 0, "turns": 0, "first": None, "last": None, "model": None, "ctx_peak": 0,
                       "cache_write_1h": 0, "rebuilds": 0, "rebuild_tokens": 0, "compacted": 0}
    prev = None      # when the previous model call was made
    opening = True   # in a terminal session the host puts the message the user typed first, with the time it was typed
    if not path.exists():
        return st
    for line in path.read_text(errors="replace").splitlines():
        try:
            r = json.loads(line)
        except Exception:
            continue
        ts = r.get("timestamp")
        opening = opening and r.get("type") == "user"
        if ts:
            st["first"] = ts if opening else st["first"] or ts      # the agent began with its brief, the last of these
            st["last"] = ts
        st["compacted"] += 1 if r.get("subtype") == "compact_boundary" else 0      # the host cut its memory short (near 367K tokens since 2.1.334)
        m = r.get("message")
        if r.get("type") != "assistant" or not isinstance(m, dict):
            continue
        for b in m.get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                st["tool_calls"] += 1
                st["script_calls"] += 1 if b.get("name") in SCRIPT_TOOLS else 0   # one script can stand for many tool calls
        mid, u = m.get("id"), m.get("usage") or {}
        # a tool call made from inside a script (Code Mode) is written as an entry of its own with no model behind it:
        # it is a tool call, counted above, and not a model call
        if not u or mid in seen or r.get("isVirtual") or m.get("model") == "<synthetic>":
            continue
        seen.add(mid)
        st["turns"] += 0 if r.get("aggregate") else 1     # one model call: each re-reads the whole context so far
        st["model"] = m.get("model") or st["model"]
        st["input"] += u.get("input_tokens") or 0
        st["cache_write"] += u.get("cache_creation_input_tokens") or 0
        st["cache_read"] += u.get("cache_read_input_tokens") or 0
        st["output"] += u.get("output_tokens") or 0
        # the context this call carried: a solver that grows far past what one session holds had too large a part
        # (a record written by the standalone runner holds totals over the whole agent, which say nothing about that)
        if not r.get("aggregate"):
            ctx = (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
            st["ctx_peak"] = max(st["ctx_peak"], ctx)
            st["cache_write_1h"] += (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
            # a rebuild: the agent was silent longer than the short cache lives (a long command, usually), so this call
            # wrote most of its context again instead of reading it
            now = _epoch(ts)
            if prev is not None and now is not None and now - prev > CACHE_SHORT_S and ctx > 20000 and (u.get("cache_creation_input_tokens") or 0) > 0.5 * ctx:
                st["rebuilds"] += 1
                st["rebuild_tokens"] += u.get("cache_creation_input_tokens") or 0
            prev = now if now is not None else prev
    return st


def _utc_to_local(ts: str) -> str:
    import datetime as dt
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%dT%H:%M:%S")
    except Exception:
        return ts or ""


def build_metrics(run_dir: Path, meta: dict, write: bool = True) -> dict:
    """metrics.json: per-agent tokens / tool calls / time, totals by role and phase, failures, paid calls, cache hits."""
    import crucible_launch as cl
    td = meta.get("transcriptDir")
    agents, results, returned = [], {}, {}
    dirs = [Path(td)] if td else []
    if (cl.lay(run_dir) / "options.json").exists():       # since v6 a run can take several launches: all of them count
        dirs = cl.launches_of(run_dir, [td])
    for td in dirs:
        if not (Path(td) / "journal.jsonl").exists():
            continue
        started, factor = [], cl.factor_of(run_dir, Path(td))
        for line in (Path(td) / "journal.jsonl").read_text(errors="replace").splitlines():
            try:
                e = json.loads(line)
            except Exception:
                continue
            if e.get("type") == "started":
                started.append(e)
            elif e.get("type") == "result":
                results[e.get("agentId")] = e.get("result") is not None
                returned[e.get("agentId")] = e.get("result")
        for e in started:
            st = _agent_stats(Path(td) / f"agent-{e.get('agentId')}.jsonl")
            label = e.get("label") or "?"
            role = re.sub(r"^L\d+:", "", label).split(":")[0]
            agents.append({"label": label, "role": role, "phase": e.get("phase"), "agentId": e.get("agentId"), "launch": Path(td).name, "factor": round(factor, 3),
                           "returned": results.get(e.get("agentId"), False), **st})
    td = str(dirs[-1]) if dirs else None
    tot = lambda xs, k: sum(a[k] for a in xs)
    by = lambda key: {k: {"agents": len(v), "output": tot(v, "output"), "context": tot(v, "input") + tot(v, "cache_write") + tot(v, "cache_read"), "tool_calls": tot(v, "tool_calls")}
                      for k, v in _group(agents, key).items()}
    firsts = [a["first"] for a in agents if a["first"]]
    lasts = [a["last"] for a in agents if a["last"]]
    window = (_utc_to_local(min(firsts)), _utc_to_local(max(lasts))) if firsts else None
    session = Path(td).parts[-4] if td and len(Path(td).parts) >= 4 else None
    paid = {"calls": 0, "cost_usd": 0.0, "failed": 0, "endpoints": {}}
    hits = {"count": 0, "saved_usd": 0.0}
    if window and session:
        if LEDGER and LEDGER.exists():
            for line in LEDGER.read_text(errors="replace").splitlines():
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if r.get("session") == session and window[0] <= r.get("at", "") <= window[1]:
                    paid["calls"] += 1
                    paid["cost_usd"] += float(r.get("cost_usd") or 0)
                    paid["failed"] += 1 if (r.get("status") or 200) >= 400 else 0
                    paid["endpoints"][r.get("endpoint")] = paid["endpoints"].get(r.get("endpoint"), 0) + 1
        hf = CACHE / session / "hits.jsonl" if CACHE else None
        if hf and hf.exists():
            for line in hf.read_text(errors="replace").splitlines():
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if window[0] <= r.get("at", "") <= window[1]:
                    hits["count"] += 1
                    hits["saved_usd"] += float(r.get("saved_usd") or 0)
    m = {"agents": agents, "totals": {"agents": len(agents), "returned_nothing": sum(1 for a in agents if not a["returned"]),
                                      "output": tot(agents, "output"), "context": tot(agents, "input") + tot(agents, "cache_write") + tot(agents, "cache_read"),
                                      "tool_calls": tot(agents, "tool_calls"), "window": window},
         "by_role": by("role"), "by_phase": by("phase"), "paid_calls": paid, "cache_hits": hits}
    if write:
        (run_dir / "metrics.json").write_text(json.dumps(m, indent=1))
    if not write:   # a review reads what each agent returned
        m["returned"] = {a["label"]: returned.get(a["agentId"]) for a in agents}
    try:
        m["efficiency"] = build_efficiency(run_dir, agents, {a["label"]: returned.get(a["agentId"]) for a in agents}, write)
    except Exception as e:  # bookkeeping must never block a save
        m["efficiency"] = {"error": str(e)}
    return m


def _epoch(ts):
    import datetime as dt
    try:
        return dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


# the seats that work on one unit: label = <role>:<unit id>:...
SCOPE_ROLES = {"contract", "solver", "critic", "critic2", "referee", "debunk", "appeal", "repair", "repair-check",
               "lead", "lead-critic", "join", "seat", "sort", "verify", "look", "put-back"}
# who does what in a run, for the question where the week went: the makers of results, those who judge what others made,
# and those who arrange the work. A role not named here (an old name) counts as "other".
MAKERS = {"solver", "join", "seat"}
SIDE = {**{r: "making" for r in MAKERS | {"repair", "synthesizer", "final-synthesizer", "closer", "answer-fix"}},
        **{r: "checking" for r in ("contract", "critic", "critic2", "referee", "debunk", "appeal", "repair-check", "sort", "verify", "look", "plan-critic", "lead-critic", "answer-check", "completeness", "race-check")},
        **{r: "arranging" for r in ("planner", "lead", "rethink", "strategist", "reflector", "put-back")}, "fetch": "fetching"}


def _drew(a: dict, weights: dict) -> float:
    """Percent of a week one agent of a run drew, priced as its launch was (an old record: as the day it ran)."""
    import crucible_launch as cl
    return cl.share_of_week(a, a.get("model"), weights) * (a.get("factor") or cl.base_factor(at=cl._iso(a.get("first"))))


def week_split(run_dir: Path, agents: list) -> dict | None:
    """Percent of a week the agents drew, from their tokens: in all, per side (making, checking, arranging) and per role."""
    try:
        import crucible_launch as cl
        w = cl._weights(run_dir)
        side, role, model, total = {}, {}, {}, 0.0
        for a in agents:
            x = _drew(a, w)
            total += x
            m = re.search(r"(haiku|sonnet|opus|fable)", a.get("model") or "")
            for d, k in ((side, SIDE.get(a["role"], "other")), (role, a["role"]), (model, m.group(1) if m else "?")):
                d[k] = d.get(k, 0) + x
        share = lambda d: {k: round(v / total, 2) for k, v in sorted(d.items(), key=lambda kv: -kv[1])} if total else {}
        return {"drawn": round(total, 2), "per_agent": round(total / len(agents), 3), "by_side": share(side), "by_role": share(role), "by_model": share(model)} if agents else None
    except Exception:       # a figure for the review: it must never stop a save
        return None


def build_efficiency(run_dir: Path, agents: list, returned: dict, write: bool = True) -> dict:
    """efficiency.json: where the run's time and agent calls went. Three questions: did agents run side by side or wait
    in a chain (time), did parts loop (cost), and did each role run on a model that fit (rework, speed).
    Definitions (each computable from an agent's start, end, tokens, role, part and round):
      wall_s            last end - first start;  stalled_s = time with no agent alive (pause, outage);  active_s = wall_s - stalled_s
      busy_s            sum of agent durations;  mean_live = busy_s / active_s;  peak_live = most agents alive at once
      low_live_share    share of active time with only one or two agents alive (the tail the user sees as a slow run)
      part.span_s       first start to last end of a part's agents;  part.chain_s = sum of its agents' durations
      part.idle_s       time inside the span when none of its agents was alive (waiting for a slot or a prerequisite)
      loop_out_tokens   output tokens of makers and attackers after a part's first round (what looping cost); the makers of a
                        team or of a part worked by blind seats are its joiner and its seats
      first_round_ok    parts whose first attack found no blocking finding, per solver model and per attacker model
      attempts          the solver and attacker agents of the attempts after the serial rounds; "kept" = those of the attempt
                        whose submission became the part's result (the rest of that work was discarded)
      budget            the estimate shown at approval against what was used; parts that never started, critical ones named
      context           the largest context a solver carried (tokens), and the cached tokens re-read over the run
    """
    rows = []
    for a in agents:
        t0, t1 = _epoch(a.get("first")), _epoch(a.get("last"))
        if t0 is None or t1 is None:
            continue
        p = re.sub(r"^L\d+:", "", a["label"]).split(":")
        m = re.search(r"(haiku|sonnet|opus|fable)", a.get("model") or "")
        rows.append({**a, "t0": t0, "t1": max(t1, t0), "part": p[1] if p[0] in SCOPE_ROLES and len(p) > 1 else None,
                     "round": int(p[2][1:]) if len(p) > 2 and re.fullmatch(r"r\d+", p[2]) else None, "m": m.group(1) if m else (a.get("model") or "?")})
    if not rows:
        return {}
    start, end = min(r["t0"] for r in rows), max(r["t1"] for r in rows)
    wall = max(end - start, 1e-9)
    ev = sorted([(r["t0"], 1) for r in rows] + [(r["t1"], -1) for r in rows], key=lambda x: (x[0], x[1]))
    live, peak, last, at, exact = 0, 0, start, {}, {}
    for t, d in ev:
        at[min(live, 3)] = at.get(min(live, 3), 0) + (t - last)
        exact[live] = exact.get(live, 0) + (t - last)
        live += d; peak = max(peak, live); last = t
    busy = sum(r["t1"] - r["t0"] for r in rows)
    # the second half of the run by time: is the tail thin?
    half = start + wall / 2
    tail_busy = sum(max(0, r["t1"] - max(r["t0"], half)) for r in rows)
    active = max(wall - at.get(0, 0), 1e-9)   # time with no agent alive (a pause, an outage, the gap before a resume) is not the run's doing
    tail_stalled, live, last = 0.0, 0, start
    for t, d in ev:
        if live == 0 and t > half:
            tail_stalled += t - max(last, half)
        live += d; last = t
    parts = {}
    for r in rows:
        if r["part"]:
            parts.setdefault(r["part"], []).append(r)
    part_rows = []
    for pid, rs in parts.items():
        s0, s1 = min(r["t0"] for r in rs), max(r["t1"] for r in rs)
        cover, cur = 0.0, None
        for r in sorted(rs, key=lambda x: x["t0"]):   # union of the part's live intervals
            if cur is None or r["t0"] > cur[1]:
                if cur:
                    cover += cur[1] - cur[0]
                cur = [r["t0"], r["t1"]]
            else:
                cur[1] = max(cur[1], r["t1"])
        cover += (cur[1] - cur[0]) if cur else 0
        rounds = sorted({r["round"] for r in rs if r["role"] in MAKERS and r["round"]})
        first = min(rounds) if rounds else None
        c1 = returned.get(f"critic:{pid}:r{first}") if first else None
        ok1 = None
        if isinstance(c1, dict):
            ok1 = not any(_blocking(o) for o in c1.get("objections") or []) and c1.get("verdict") not in ("refuted",)
        part_rows.append({"part": pid, "span_s": round(s1 - s0), "chain_s": round(sum(r["t1"] - r["t0"] for r in rs)), "idle_s": round((s1 - s0) - cover),
                          "agents": len(rs), "rounds": len(rounds), "referee": any(r["role"] == "referee" for r in rs), "first_round_ok": ok1,
                          "solver_model": next((r["m"] for r in rs if r["role"] in ("solver", "join") and r["round"] == first), None),
                          "critic_model": next((r["m"] for r in rs if r["role"] == "critic" and r["round"] == first), None),
                          "loop_out_tokens": sum(r["output"] for r in rs if r["role"] in MAKERS | {"critic", "critic2", "sort", "verify", "look"} and r["round"] and r["round"] != first),
                          "ends_at_share": round((s1 - start) / wall, 2)})
    part_rows.sort(key=lambda x: -x["span_s"])
    by = {}
    for r in rows:
        k = f"{r['role']} {r['m']}"
        b = by.setdefault(k, {"agents": 0, "seconds": [], "output": 0, "returned_nothing": 0})
        b["agents"] += 1; b["seconds"].append(r["t1"] - r["t0"]); b["output"] += r["output"]; b["returned_nothing"] += 0 if r.get("returned") else 1
    for k, b in by.items():
        xs = sorted(b.pop("seconds"))
        b.update({"mean_s": round(sum(xs) / len(xs)), "median_s": round(xs[len(xs) // 2]), "max_s": round(xs[-1]), "mean_output": round(b["output"] / b["agents"])})
    fr = {}
    for x in part_rows:
        for role, mk in (("solver", "solver_model"), ("attacker", "critic_model")):
            if x["first_round_ok"] is not None and x[mk]:
                f = fr.setdefault(f"{role} {x[mk]}", {"parts": 0, "first_round_ok": 0})
                f["parts"] += 1; f["first_round_ok"] += 1 if x["first_round_ok"] else 0
    out_total = sum(r["output"] for r in rows) or 1
    loop = sum(x["loop_out_tokens"] for x in part_rows)
    extra = {}
    try:   # what the engine recorded: which attempt was kept, the budget, what never started
        res = json.loads((run_dir / "result.json").read_text()) if (run_dir / "result.json").exists() else {}
    except Exception:
        res = {}
    att = {"parts": 0, "agents": 0, "agents_kept": 0, "seconds": 0, "seconds_kept": 0, "repair_alone_enough": 0, "no_winner": 0, "by_strategy": {}}
    for pr in res.get("results") or []:
        fo = pr.get("fanout")
        if not fo:
            continue
        att["parts"] += 1
        which = {x.get("round"): x.get("attempt") for x in pr.get("roundLog") or []}
        kept = which.get(pr.get("bestRound")) if fo.get("winner") else None
        outs = {a.get("strategy"): a.get("outcome") for a in fo.get("attempts") or []}
        att["no_winner"] += 0 if fo.get("winner") else 1
        att["repair_alone_enough"] += 1 if outs.get("repair") == "survived" else 0
        for st_id, oc in outs.items():
            b = att["by_strategy"].setdefault(st_id, {"parts": 0, "survived": 0})
            b["parts"] += 1; b["survived"] += 1 if oc == "survived" else 0
        for r in parts.get(pr.get("id"), []):
            a = which.get(r["round"]) if r["role"] in ("solver", "critic", "critic2") else None
            if not a or a == "main":
                continue
            d = r["t1"] - r["t0"]
            att["agents"] += 1; att["seconds"] += d
            if a == kept:
                att["agents_kept"] += 1; att["seconds_kept"] += d
    if att["parts"]:
        att["seconds"], att["seconds_kept"] = round(att["seconds"]), round(att["seconds_kept"])
        att["share_of_busy"] = round(att["seconds"] / max(busy, 1e-9), 2)
        att["discarded_share_of_busy"] = round((att["seconds"] - att["seconds_kept"]) / max(busy, 1e-9), 2)
        extra["attempts"] = att
    if res.get("budget"):
        b = res["budget"]
        crit = {x.get("id") for x in (res.get("plan") or {}).get("scopes") or [] if x.get("critical")}
        skipped = list(res.get("skipped") or []) + [x.get("id") for x in res.get("results") or [] if x.get("final") == "not_started"]
        extra["budget"] = {"estimate": b.get("estimate"), "ceiling": b.get("ceiling"), "used": b.get("agents"), "wrapped": bool(b.get("wrapped")),
                           "used_over_estimate": round(b["agents"] / b["estimate"], 2) if b.get("estimate") else None,
                           "not_started": skipped, "critical_not_started": [x for x in skipped if x in crit]}
        fin = {}
        for x in res.get("results") or []:
            fin[x.get("final")] = fin.get(x.get("final"), 0) + 1
        extra["finals"] = fin or res.get("finals") or {}
    sol = sorted(r.get("ctx_peak") or 0 for r in rows if r["role"] in MAKERS)
    if sol and sol[-1]:
        extra["context"] = {"solver_ctx_peak_median": sol[len(sol) // 2], "solver_ctx_peak_max": sol[-1], "solvers_over_300k": sum(1 for x in sol if x > 300000),
                            "agents_compacted": sum(1 for r in rows if r.get("compacted")),
                            "cache_read_tokens": sum(r.get("cache_read") or 0 for r in rows)}
    turns = [r.get("turns") or 0 for r in rows]
    if sum(turns):   # how many model calls an agent needed, and how much of that went through scripts (Code Mode)
        scripted = sum(1 for r in rows if r.get("script_calls"))      # who ran a script had it, whatever was said at launch
        extra["steps"] = {"turns": sum(turns), "turns_per_agent": round(sum(turns) / len(rows), 1), "turns_median": sorted(turns)[len(turns) // 2],
                          "tool_calls": sum(r.get("tool_calls") or 0 for r in rows), "script_calls": sum(r.get("script_calls") or 0 for r in rows),
                          "agents_using_scripts": scripted,
                          "cache_read_per_agent_m": round(sum(r.get("cache_read") or 0 for r in rows) / len(rows) / 1e6, 2), "code_mode": bool(scripted) or res.get("codeMode")}
    cw = sum(r.get("cache_write") or 0 for r in rows)
    if cw:           # how much of what was written to the cache was written a second time because the cache had expired
        rb = sum(r.get("rebuild_tokens") or 0 for r in rows)
        extra["cache"] = {"write_m": round(cw / 1e6, 1), "rebuilds": sum(r.get("rebuilds") or 0 for r in rows), "rebuild_tokens_m": round(rb / 1e6, 1),
                          "rebuild_share_of_writes": round(rb / cw, 2), "one_hour_share_of_writes": round(sum(r.get("cache_write_1h") or 0 for r in rows) / cw, 2)}
    if res.get("host"):
        extra["host"] = res.get("host")
    wk = week_split(run_dir, rows)
    if wk:
        extra["week"] = wk
    import crucible_helper as hp
    hs = hp.summary(run_dir)
    if hs:           # helper sessions under solvers: outside the workflow, so counted by their launcher (scripts/crucible_helper.py)
        extra["helpers"] = {**hs, "share_of_agents": round(hs["weighted_agents"] / len(rows), 3) if rows else None}
    ts, planned = hp.trials(run_dir), (res.get("meter") or {}).get("trialAgents")
    if ts:           # sessions parts started to try out what they made, counted by the run's pool (<run>/bin/claude)
        extra["trials"] = {"count": ts["count"], "weighted_agents": round(ts["eq"], 2), "usd": round(ts["usd"], 2), "hours": round(ts["minutes"] / 60, 1), "waited_hours": round(ts["waited"] / 60, 1),
                           "places": ts.get("places"), "expected_agents": planned, "over_expected": round(ts["eq"] / planned, 2) if planned else None, "mean_live": round(ts["minutes"] * 60 / active, 2)}
    eff = {
        "wall_s": round(wall), "stalled_s": round(at.get(0, 0)), "active_s": round(active), "busy_s": round(busy), "agents": len(rows),
        "mean_live": round(busy / active, 2), "peak_live": peak,
        "at_peak_share": round(exact.get(peak, 0) / active, 2),      # high with a low peak: the host's cap on agents alive at once held the run back
        "low_live_share": round((at.get(1, 0) + at.get(2, 0)) / active, 2), "single_live_share": round(at.get(1, 0) / active, 2),
        "second_half_mean_live": round(tail_busy / max(1e-9, (wall / 2) - tail_stalled), 2),
        "loop_out_tokens": loop, "loop_share_of_output": round(loop / out_total, 2),
        "parts_over_two_rounds": sum(1 for x in part_rows if x["rounds"] > 2), "parts": part_rows[:40],
        "slowest_part": part_rows[0]["part"] if part_rows else None, "slowest_part_span_share": round(part_rows[0]["span_s"] / wall, 2) if part_rows else None,
        "by_role_model": by, "first_round": fr, **extra,
        "how_to_read": "mean_live far below peak_live, or a high low_live_share, means the run waited on serial chains: look at the parts with the longest span_s and at idle_s. "
                       "loop_share_of_output is what rounds after the first cost. first_round shows, per model, how often a part's first attack found nothing blocking. "
                       "attempts.discarded_share_of_busy is agent time spent on versions that were not kept; attempts.repair_alone_enough against attempts.parts shows how often the first, cheap attempt settled it. "
                       "budget.used_over_estimate far from 1 means the approval-time estimate was wrong; budget.critical_not_started should always be empty. "
                       "context.solvers_over_300k counts makers (solvers, joiners, seats) whose part was too large for one session; agents_compacted those whose memory the host cut short on the way. "
                       "week.drawn is the percent of a week this run's tokens come to; week.by_side says how much of it went into making, checking and arranging. "
                       "helpers (when a solver started any): weighted_agents is what they cost in average agents on the strongest routine model, against allowance; unread counts handoffs no owner read (wasted work), still_alive must be 0, refused_by says which limit turned requests away. "
                       "trials (when parts tried things out in sessions of their own): weighted_agents is what those cost beside the agents, over_expected against what the plan asked for, mean_live how many worked at once, waited_hours how long calls stood in the queue for a place. "
                       "steps.turns_per_agent is model calls per agent (each re-reads the context so far); steps.agents_using_scripts above 0 means agents ran scripts that call tools (Code Mode), which should lower turns and cached tokens per agent.",
    }
    if write:
        (run_dir / "efficiency.json").write_text(json.dumps(eff, indent=1))
    return eff


def _group(xs, key):
    out = {}
    for x in xs:
        out.setdefault(x.get(key) or "?", []).append(x)
    return out


class _registry_lock:
    """One command at a time writes the list of runs: two saves in two sessions would write over each other."""
    def __enter__(self):
        import fcntl
        REGISTRY.parent.mkdir(parents=True, exist_ok=True)
        self.f = open(REGISTRY.with_name(REGISTRY.name + ".lock"), "w")
        fcntl.flock(self.f, fcntl.LOCK_EX)

    def __exit__(self, *_):
        self.f.close()


def _registry_write(lines: list):
    tmp = REGISTRY.with_name(f"{REGISTRY.name}.{os.getpid()}.tmp")
    tmp.write_text("".join(l + "\n" for l in lines))
    os.replace(tmp, REGISTRY)


def _registry_rows():
    rows = []
    if REGISTRY.exists():
        for l in REGISTRY.read_text().splitlines():
            try:
                rows.append(json.loads(l))
            except Exception:
                pass
    return rows


def _registry_update(run_dir: str, **fields):
    with _registry_lock():
        rows = _registry_rows()
        for r in rows:
            if r.get("runDir") == run_dir:
                r.update(fields)
        _registry_write([json.dumps(r) for r in rows])


def _proposals(status=None):
    out = []
    if PROPOSALS.exists():
        for f in sorted(PROPOSALS.glob("*.json")):
            try:
                d = json.loads(f.read_text())
            except Exception:
                continue
            if status is None or d.get("status") == status:
                d["_path"] = str(f)
                out.append(d)
    return out


def write_proposal(run_dir: Path, result: dict, meta: dict, session_transcript):
    """One dated proposal record per run: the reflector's findings, linked to the run. Never applied here."""
    ref = result.get("reflection") or {}
    if not ref.get("findings"):
        return None
    PROPOSALS.mkdir(parents=True, exist_ok=True)
    pid = f"{time.strftime('%Y%m%d-%H%M%S')}-{meta.get('workflowRunId') or run_dir.name}"
    rec = {"id": pid, "created": time.strftime("%Y-%m-%dT%H:%M:%S"), "status": "pending", "engine": result.get("engineVersion"), "workflowRunId": meta.get("workflowRunId"),
           "runDir": str(run_dir), "sessionTranscript": session_transcript, "transcriptDir": meta.get("transcriptDir"),
           "reflection": str(run_dir / "evolve" / "reflection.md"), "findings": ref.get("findings"), "notes": ref.get("notes", "")}
    (PROPOSALS / f"{pid}.json").write_text(json.dumps(rec, indent=1))
    lines = [f"# proposal {pid}", "", f"- run: `{run_dir}` (workflow {meta.get('workflowRunId')})", f"- status: pending", ""]
    for f in ref["findings"]:
        lines += [f"## {f.get('id')}: {f.get('title')} ({f.get('category')}){' [touches protected]' if f.get('touches_protected') else ''}",
                  f"- impact: {f.get('impact')}", f"- root cause: {f.get('root_cause')}", f"- proposed fix: {f.get('proposed_fix')}",
                  "- evidence: " + "; ".join(f"{e.get('path')} ({e.get('locator')})" for e in f.get("evidence") or []), ""]
    (PROPOSALS / f"{pid}.md").write_text("\n".join(lines) + "\n")
    return pid


def list_proposals(all_=False) -> int:
    ps = _proposals(None if all_ else "pending")
    for d in ps:
        print(f"{d['id']}  {d.get('status'):9}  {len(d.get('findings') or [])} finding(s)  " + "; ".join(f.get("title", "")[:60] for f in d.get("findings") or [])[:160])
    print(f"{len(ps)} proposal record(s){'' if all_ else ' pending'} in {PROPOSALS}")
    return 0


def metrics_cmd(run_dir: Path, transcript=None) -> int:
    if not transcript:
        transcript, _ = _locate_transcript(run_dir)
    if not transcript:
        print("journal not found for this run dir"); return 1
    m = build_metrics(run_dir, {"transcriptDir": transcript})
    print(f"metrics: {run_dir / 'metrics.json'} ({m['totals']['agents']} agents, {m['totals']['output']} output tokens)")
    e = m.get("efficiency") or {}
    if e.get("wall_s"):
        print(f"efficiency: {run_dir / 'efficiency.json'} (active {e['active_s'] // 60} min, {e['mean_live']} agents alive on average, peak {e['peak_live']}, "
              f"{round(100 * e['low_live_share'])}% of the time with two or fewer alive, {round(100 * e['loop_share_of_output'])}% of output spent after first rounds)")
    print(f"journal: {Path(transcript) / 'journal.jsonl'}")
    return 0


def evolve_save(output_file: Path, out_dir: Path) -> int:
    raw = output_file.read_text(errors="replace")
    res = None
    try:
        d = json.loads(raw)
        res = d.get("result") if isinstance(d, dict) and "result" in d else d
        if isinstance(res, str):
            res = json.loads(res)
    except Exception:
        i = raw.find('{"mode"')
        if i >= 0:
            try:
                res = json.loads(raw[i:raw.rfind("}") + 1])
            except Exception:
                res = None
    if not isinstance(res, dict) or "mode" not in res:
        print(f"could not parse the evolve result in {output_file}"); return 1
    ed = out_dir / "evolve"
    ed.mkdir(parents=True, exist_ok=True)
    (ed / "result.json").write_text(json.dumps(res, indent=1))
    props = res.get("proposals") or []
    if props:
        pf = REPO / "PROPOSALS.md"
        head, _, rest = pf.read_text().partition("\n\n")
        entry = "".join(f"\n## {time.strftime('%Y-%m-%d')} {p['id']}: {p['title']} ({p.get('category')})\n- impact: {p.get('impact')}\n- proposed fix: {p.get('fix')}\n"
                        f"- evidence: {'; '.join(e.get('path', '') + ' (' + e.get('locator', '') + ')' for e in p.get('evidence') or [])}\n- verifier: {p.get('reason')}\n- from: {out_dir}\n" for p in props)
        pf.write_text(head + "\n\n" + entry.lstrip("\n") + ("\n" + rest if rest else ""))
        os.system(f"cd '{REPO}' && git add -- PROPOSALS.md && git commit -qm 'crucible proposals: {len(props)} new' -- PROPOSALS.md >/dev/null 2>&1")
    summary = {"mode": res.get("mode"), "findings": len(res.get("findings") or []), "confirmed": sum(1 for f in res.get("findings") or [] if f.get("verdict") == "confirmed"),
               "applied": [a.get("id") for a in res.get("applied") or []], "reverted": [a.get("id") for a in res.get("reverted") or []],
               "proposals": [p.get("id") for p in props], "deferred": res.get("deferred") or [], "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    _registry_update(str(out_dir), evolve=summary)
    pk = out_dir / "proposals.json"
    if res.get("mode") == "periodic" and pk.exists():
        adopted = {pid for f in res.get("findings") or [] for pid in (f.get("from_proposals") or []) if f.get("id") in summary["applied"]}
        for pid in json.loads(pk.read_text()):
            f = PROPOSALS / f"{pid}.json"
            if f.exists():
                d = json.loads(f.read_text())
                d["status"] = "adopted" if pid in adopted else "reviewed"
                d["reviewedAt"] = summary["at"]
                d["review"] = str(out_dir)
                f.write_text(json.dumps(d, indent=1))
        summary["proposals_marked"] = len(json.loads(pk.read_text()))
    try:
        import crucible_review as rv
        summary["expectations"] = rv.record_expectations(res, out_dir)
    except Exception as e:      # bookkeeping must never lose the review's result
        summary["expectations"] = {"error": str(e)}
    try:
        g = rv.guard_owner_file(out_dir)
        if g:
            summary["expectationFile"] = {**g, "say": "this review changed expectation.md, which only the owner edits: tell the user first"
                                          + (" (the file was put back)" if g.get("restored") else " (it was NOT put back: show them `git log -- expectation.md`)")}
    except Exception as e:
        summary["expectationFile"] = {"error": str(e)}
    summary["engineChanged"] = bool(res.get("engineChanged"))
    if not any(r.get("runDir") == str(out_dir) for r in _registry_rows()):   # a review without its own crucible run still counts as the last review
        with _registry_lock(), REGISTRY.open("a") as fh:
            fh.write(json.dumps({"runDir": str(out_dir), "kind": "review", "problem": "periodic self-review", "savedAt": summary["at"], "planOnly": False, "counts": {}}) + "\n")
    summary["next"] = (f"the engine changed: run `crucible_run.py probe-check {out_dir}` in the background and report its verdict" if summary["engineChanged"]
                       else "the engine did not change: no probes needed")
    _registry_update(str(out_dir), evolve=summary)
    print(json.dumps(summary, indent=1))
    return 0


def install(host: str = "claude") -> int:
    import shutil, subprocess
    if host == "codex":   # Codex reads skills from ~/.agents/skills/<name>/SKILL.md; its front desk drives the standalone runner
        src = REPO / "hosts" / "codex" / "SKILL.md"
        dst = Path(os.environ.get("CRUCIBLE_CODEX_SKILLS", Path.home() / ".agents" / "skills")) / "crucible"
        dst.mkdir(parents=True, exist_ok=True)
        (dst / "SKILL.md").write_text(src.read_text().replace("{{CRUCIBLE_DIR}}", str(REPO)))
        print(f"installed the Codex front desk -> {dst / 'SKILL.md'} (framework folder: {REPO})")
        return 0
    ok = True
    for js in sorted((REPO / "engine").glob("*.js")):
        chk = subprocess.run(["node", "-e", "const fs=require('fs');new Function('args','budget','agent','parallel','pipeline','phase','log','workflow','return (async()=>{'+fs.readFileSync(process.argv[1],'utf8').replace(/^export const meta/m,'const meta')+'})')", str(js)], capture_output=True, text=True)
        if chk.returncode:
            print(f"{js.name} does not parse\n{chk.stderr[:400]}"); ok = False
    link = Path.home() / ".claude" / "skills" / "crucible"
    if link.exists() and link.resolve() == REPO:
        print(f"the skill is in place: {link}")
    elif not link.exists() and not link.is_symlink():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(REPO)
        print(f"linked the skill: {link} -> {REPO}")
    else:
        print(f"{link} is something else already; crucible runs only from that folder. Move it away and run this again"); ok = False
    # a run copies the engine from this folder. The copies older versions put here could be launched by name, stale
    for old in (WORKFLOWS / "crucible-engine.js", WORKFLOWS / "crucible-evolve.js"):
        if old.exists() and "export const meta" in old.read_text(errors="replace")[:200]:
            old.unlink()
            print(f"removed the old copy {old}")
    print("done: start a new session, then /crucible <problem>" if ok else "not complete, see above")
    return 0 if ok else 1


def history(n: int) -> int:
    rows = _registry_rows()[-n:]
    for r in rows:
        ev = r.get("evolve") or {}
        mt = r.get("metrics") or {}
        print(f"{r.get('savedAt', '')[:16]}  {r.get('kind', 'run'):6}  {json.dumps(r.get('counts', {}))[:60]:60}  agents={mt.get('agents', '?')}  out={mt.get('output', '?')}  "
              f"paid=${mt.get('paid_usd', '?')}  notes={'yes' if r.get('proposal') else '-'}{(' review-applied ' + ','.join(ev['applied'])) if ev.get('applied') else ''}  {r.get('problem', '')[:60]}")
        print(f"    {r.get('runDir')}")
    return 0


def _last_review():
    revs = [r for r in _registry_rows() if r.get("kind") == "review"]
    return revs[-1] if revs else None


def desk() -> int:
    """SKILL.md runs this while it loads. `launch` hands the same facts to the engine; here they are for the front desk."""
    import crucible_launch as cl
    h, w = host_info(), cl.week()
    m = re.search(r"const ENGINE_VERSION = '([^']+)'", (REPO / "engine" / "crucible-engine.js").read_text())
    print(f"crucible {m.group(1) if m else '?'}; this session: {h['surface']}, up to {h['max_live']} agents at once, agent cache {h['cache_ttl']}"
          + ("; it waits out a usage limit by itself" if h["usage_limit_wait"] else "; a usage limit pauses a run"))
    if h["ends_after_min"]:
        print(ENDS.format(h["ends_after_min"]))
    for a in h["advice"]:
        print(f"for a run of 30 agents or more, worth a line at approval: {a} ({h['how']})")
    print("this week: " + (f"{w['used']:g}% used" + (f", resets in {w['hours_to_reset']:g} hours" if w.get("hours_to_reset") else "") + f" (as of {w['minutes_old']} minutes ago)" if w else "what is used is not known in this session"))
    review_due()
    f = LOCAL_DIR / "front-desk.md"
    text = f.read_text().strip() if f.exists() else ""
    print("additions of this installation: " + (f"follow them\n\n{text}" if text else "none"))
    return 0


def review_due() -> int:
    """Due when notes on this generation of the engine (v6.x) have waited long enough. Older ones describe an engine that is
    gone: they are in the pack of the next review, and are no reason to ask for one."""
    import crucible_review as rv
    last = _last_review()
    since = last.get("savedAt", "") if last else ""
    runs = [r for r in _registry_rows() if r.get("kind", "run") == "run" and r.get("savedAt", "") > since and not r.get("planOnly")]
    import datetime as dt
    days = (dt.datetime.now() - dt.datetime.fromisoformat(since)).days if since else None
    gen, made = (lambda v: str(v or "").split(".")[0]), {r.get("proposal"): r.get("engine") for r in _registry_rows()}
    waiting = _proposals("pending")
    pending = [p for p in waiting if gen(p.get("engine") or made.get(p.get("id"))) == gen(rv.engine_version())]
    older = f"; {len(waiting) - len(pending)} more from older engines" if len(waiting) > len(pending) else ""
    oldest = min((p.get("created", "") for p in pending), default="")
    age = (dt.datetime.now() - dt.datetime.fromisoformat(oldest)).days if oldest else 0
    due = len(pending) >= REVIEW_PENDING_MAX or (pending and age >= REVIEW_EVERY_DAYS)
    print(f"review: {'due' if due else 'not due'} ({len(pending)} pending proposal record(s), oldest {age} day(s){older}; {len(runs)} run(s) since {'last review ' + since[:10] if since else 'the start'})")
    return 0


RANK = {"refuted": 0, "major_issues": 1, "unverified": 1.5, "minor_issues": 2, "unrefuted": 3}
# What an agent writes where there is nothing to say: the engine's NONE_ONLY, word for word (tests/test_launch.py compares them).
_OF = "(?:violations?|issues?|problems?|shortcuts?|tampering|flaws?|concerns?|avenues?|disputes?|defects?|findings?|objections?|gaps?|assumptions?|caveats?|changes?|files?)"
_KIND = "(?:material|further|other|new|open|remaining|known|blocking|major|minor|serious|significant|additional|such|real|integrity|specific|untried|credible|obvious|contract|boundary)"
_SAID = r"(?:(?:was|were|have|has|been|found|identified|detected|observed|reported|raised|remaining|remains?|left|known|noted|seen|applicable|needed|made|changed|yet|to report|at all|so far|here)\b[\s,]*)*"
NONE_ONLY = re.compile(rf"^\W*(?:none|n\/?a|null|nil|nothing|not applicable|no(?:\s+(?:{_KIND}[\s,]+(?:or\s+|and\s+)?)*{_OF}(?:\s*(?:,|or|and)\s*(?:{_KIND}\s+)*{_OF})*)?)\b\s*{_SAID}"
                       r"(?:$|(?:[^\w\s-]|-+(?:\s|$))(?!.*\b(?:but|however|except|although|though|apart|aside|only|unless|besides)\b).{0,160}$)", re.I | re.S | re.A)


def _said(xs) -> list:
    """The texts among these that say something."""
    return [t for t in (str(x or "").strip() for x in (xs if isinstance(xs, list) else [])) if t and not NONE_ONLY.match(t)]


NEVER_BLOCKS = ("test_strength", "out_of_part")      # the engine's own list


def _blocking(o: dict) -> bool:
    return o.get("class") not in NEVER_BLOCKS and (o.get("severity") == "fatal" or (o.get("severity") == "major" and o.get("blocks_acceptance") is not False))


def _revision_failed(f: Path, td) -> bool:
    """plan-vN.json (N >= 2) whose revision agent wrote it and then failed, so v(N-1) was launched (engine :399-:402): in
    the plan-only journal of the session that wrote it (a workflow of the same Claude session, not older than the file,
    whose planner returned the plan-v(N-1).json beside it), planner:vN started and returned nothing."""
    n = int(re.sub(r"\D", "", f.stem) or 0)
    prev, lab, ids = f.with_name(f"plan-v{n - 1}.json"), "planner" if n == 2 else f"planner:v{n - 1}", lambda p: [s.get("id") for s in p.get("scopes", [])] if isinstance(p, dict) else None
    for j in sorted(Path(td).parent.glob("wf_*/journal.jsonl"), key=lambda p: p.stat().st_mtime_ns) if n >= 2 and td and prev.is_file() else []:
        st, done = {}, {}
        for line in j.read_text(errors="replace").splitlines() if j.stat().st_mtime_ns >= f.stat().st_mtime_ns else []:
            try:
                e = json.loads(line)
            except Exception:
                continue
            if e.get("type") == "started":
                st[e.get("agentId")] = e.get("label")
            elif e.get("type") == "result" and e.get("agentId") in st:
                done[st[e["agentId"]]] = e.get("result")
        if f"planner:v{n}" in st.values() and ids(done.get(lab)) == ids(json.loads(prev.read_text())):
            return f"planner:v{n}" not in done
    return False


def _latest_plan(run_dir: Path, td=None, res=None):
    """The plan the run works by. Since v6 that is approved-plan.json, which `save` writes from a planning launch, or, in a run
    that went on without approval, what its planner returned last. In older runs the planner wrote plan[/continue]/plan-vN.json
    itself, and the desk wrote approved-plan.json only when the user changed something."""
    if (run_dir / ".launches" / "options.json").exists() and not list((run_dir / "plan").glob("plan-v*.json")):
        f = run_dir / "approved-plan.json"
        if f.is_file():
            d = json.loads(f.read_text())
            return d.get("plan", d), str(f)
        vs = [(int(m.group(1) or 1), p) for l, p in (res if res is not None else _returned(run_dir, td)[0]).items() for m in [re.fullmatch(r"planner(?::v(\d+))?", l)] if m and isinstance(p, dict) and p.get("scopes")]
        return (max(vs, key=lambda v: v[0])[1] if vs else {}), None
    vs = [p for p in [run_dir / "approved-plan.json", *(run_dir / "plan").glob("plan-v*.json"), *(run_dir / "plan" / "continue").glob("plan-v*.json")] if p.is_file() and not _revision_failed(p, td)]
    if vs:  # same time (a copied run dir): approved-plan.json, then plan/continue/, then the highest version
        f = max(vs, key=lambda p: (p.stat().st_mtime_ns, p.name == "approved-plan.json", p.parent.name == "continue", int(re.sub(r"\D", "", p.stem) or 0)))
        d = json.loads(f.read_text())
        return d.get("plan", d), str(f)
    return {}, None


def _returned(run_dir: Path, transcript=None) -> tuple:
    """(what the agents of a run returned, by label; who was started, by label; the newest transcript folder; when each began:
    (label, whether it came to an end) -> its place in that order). Since v6 over every launch of the run (an agent carries the
    record of its seat); before, from the one journal."""
    import crucible_launch as cl
    meta = json.loads((run_dir / "run-meta.json").read_text()) if (run_dir / "run-meta.json").exists() else {}
    res, started, when, n = {}, {}, {}, itertools.count(1)
    def order(events):
        ended = {e.get("agentId") for e in events if e.get("type") == "result" and e.get("result") is not None}
        for e in events:
            if e.get("type") == "started" and e.get("label"):
                started.setdefault(e["label"], e.get("agentId"))
                when[e["label"], e.get("agentId") in ended] = next(n)
    store = cl.collect(run_dir, [transcript])
    if store:
        for i, rec in enumerate(store.values()):      # launch by launch, in the order they began: of two versions of one step the later one counts
            lab = rec["k"].rsplit("|", 1)[0]
            res[lab] = rec["r"]; started[lab] = rec["a"]; when[lab, True] = i - len(store)      # the host deletes journals after a while: what stands in none came first
        dirs = cl.launches_of(run_dir, [transcript])
        for d in dirs:
            order(cl._events(d))
        return res, started, str(dirs[-1]) if dirs else transcript or meta.get("transcriptDir"), when
    td = transcript or meta.get("transcriptDir") or _locate_transcript(run_dir)[0]
    if td and (Path(td) / "journal.jsonl").exists():
        for line in (Path(td) / "journal.jsonl").read_text(errors="replace").splitlines():
            try:
                e = json.loads(line)
            except Exception:
                continue
            if e.get("type") == "started" and e.get("label"):
                started[e["label"]] = e.get("agentId")
            elif e.get("type") == "result" and e.get("agentId"):
                lab = next((l for l, a in started.items() if a == e["agentId"]), None)
                if lab:
                    res[lab] = e.get("result")
        order(cl._events(Path(td)))
    return res, started, td, when


def _planned_units(plan: dict, res: dict) -> list:
    """Every unit a run planned, in the plan's order, with the ids the engine gives them: the plan, the plans of later
    layers, what the leads planned inside their teams, and what was added on the way."""
    units = [dict(u) for u in plan.get("scopes", [])]
    newest = {}      # the last version of each later plan
    for lab, lp in res.items():
        m = re.match(r"^(?:(L\d+):planner|lead:([^:]+))(?::v(\d+))?$", lab)
        if m and isinstance(lp, dict) and lp.get("scopes") and int(m.group(3) or 1) >= newest.get(m.group(1) or m.group(2), (0,))[0]:
            newest[m.group(1) or m.group(2)] = (int(m.group(3) or 1), lp, bool(m.group(1)))
    for key in sorted(newest, key=lambda k: (not newest[k][2], k.count("."), k)):     # layers first, then teams from the top down
        _, lp, layer = newest[key]
        if not layer and len(lp["scopes"]) < 2:
            continue      # the lead found one agent enough
        pre, own = f"{key}-" if layer else f"{key}.", {u.get("id") for u in lp["scopes"]}
        full = lambda i, pre=pre, own=own: i if i not in own or str(i).startswith(pre) else pre + i
        for u in lp["scopes"]:
            up = u.get("parent")
            units.append(dict(u, id=full(u["id"]), parent=full(up) if up in own else ("" if layer else key),
                              depends_on=[full(d) for d in u.get("depends_on") or [] if d in own or not layer]))
    have = {u["id"] for u in units}
    for lab, g in res.items():       # what the completeness critic and the look at the plan added
        m = re.match(r"^(?:(L\d+):)?(?:completeness|rethink):(.*)$", lab)
        if not m or not isinstance(g, dict):
            continue
        where = m.group(2).split(":")[0]
        pre = f"{where}." if where in have else f"{m.group(1) or where}-" if (m.group(1) or re.fullmatch(r"L\d+", where)) else ""
        for u in (g.get("new_scopes") or []) + (g.get("parts") or []):
            i = u.get("id")
            if i and i not in have and pre + i not in have:
                units.append(dict(u, id=pre + i if not str(i).startswith(pre) else i, parent=u.get("parent") or (where if where in have else "")))
                have.add(units[-1]["id"])
    return units


def _settled(votes: list, planned: int, appeal=None, repair=None, check=None, given=None) -> tuple:
    """(status, what is still open, whether a repair was due that had not come to its end) of a part whose reviews are in: the
    engine's own rule (its step `debunk`), for a run that was stopped before the engine could return it. planned: the reviewers
    that were started; given: the small points the check of the repair was shown, by number. A repair that did not end, or was
    never checked, mended nothing. Until v6.3 the votes alone decided: flaws no repair had mended were called verified, and those
    left after a repair were dropped (40 in one run). Not seen here: a repair that changed files the part had not registered,
    which the engine calls flawed; the office refuses such a change in the first place."""
    texts = _said
    against, unsure = [v for v in votes if v.get("core_verdict") == "core_refuted"], sum(v.get("core_verdict") == "cannot_determine" for v in votes)
    if appeal and len(against) * 2 >= planned:
        said = appeal.get("per_refutation")
        if any((x or {}).get("verdict") == "AGREE" for x in said) if isinstance(said, list) else appeal.get("refutation_stands"):
            return "debunked", [], False
    final = "contested" if against or unsure * 2 >= len(votes) or (planned > 1 and len(votes) * 2 <= planned) else "verified"
    named = [f for v in against for f in texts(v.get("material_flaws"))]
    fell = [f for i, f in enumerate(named, 1) if appeal and i not in (appeal.get("flaws_standing") or [])]      # a second look did not confirm them
    flaws = [f for v in votes for f in texts(v.get("material_flaws")) if v not in against or f not in fell]
    small = lambda vs: [f for v in vs for f in texts(v.get("fixable_flaws")) if f not in texts(v.get("material_flaws"))]
    points, aside = small([v for v in votes if v not in against]), small(against) + [f"one reviewer says so, a second one did not confirm it: {f}" for f in fell]
    once = lambda xs: list(dict.fromkeys(xs))
    if not flaws:
        return final, once(points + aside), False
    if not check or not (repair or {}).get("status") == "claim":
        return "flawed" if final == "verified" else final, once(flaws + points + aside), not repair or repair.get("status") == "claim"
    if check.get("core_still_holds") is False:
        return "contested", once(flaws + points + aside + ["the repair checker found that the core claim may not hold" + (f": {check['note']}" if check.get("note") else "")]), False
    left = texts(check.get("remaining_flaws"))
    matter = texts(check["remaining_material"]) if isinstance(check.get("remaining_material"), list) else left
    if check.get("repaired") and isinstance(check.get("points_left"), list) and (given or not check["points_left"]):
        points = [given[n] for n in check["points_left"] if n in given] if given else []
    return "flawed" if final == "verified" and (matter or not check.get("repaired")) else final, once(matter + left + points + aside), False


def _attack(res: dict, sid: str, r: int) -> dict:
    """The check of a version; where two checkers worked side by side, what the engine makes of both (its mergeCritics)."""
    a, b = (res.get(f"{who}:{sid}:r{r}") for who in ("critic", "critic2"))
    if not a or not b:
        return a or b or {}
    ids, both = {o.get("id") for o in a.get("objections") or []}, lambda k: (a.get(k) or []) + (b.get(k) or [])
    return {**a, "verdict": min(a, b, key=lambda c: RANK.get(c.get("verdict"), 1)).get("verdict"), "checks_run": both("checks_run"), "integrity_ok": not (_breach(a) or _breach(b)),
            "objections": (a.get("objections") or []) + [{**o, "id": f"{o['id']}-b"} if o.get("id") in ids else o for o in b.get("objections") or []],
            "exhaustion": {"untried_avenues": [x for c in (a, b) for x in (c.get("exhaustion") or {}).get("untried_avenues") or []]}}


def _breach(check: dict) -> bool:
    return check["integrity_ok"] is False if isinstance(check.get("integrity_ok"), bool) else bool(_said([check.get("integrity_violation")]))


def _ran(check: dict) -> bool:
    return any(x.get("executed") and x.get("kind") != "inspected" for x in check.get("checks_run") or [])


def _verdict(check: dict):
    """As the engine counts it: a breach is a major issue whatever else is said, and a check that ran nothing has tested nothing."""
    v = check.get("verdict")
    return "major_issues" if _breach(check) and v != "refuted" else "unverified" if v == "unrefuted" and not _ran(check) else v


def _held_up(check: dict, blocking: int) -> bool:
    """Whether the check of a version sent nothing back: what the engine asks for in its loop of rounds."""
    return _verdict(check) in ("major_issues", "minor_issues", "unrefuted") and not blocking and _ran(check) and not _breach(check)


def _best(rounds: list) -> dict:
    """The round the engine takes as the best one: whose version passed its check, else the one with the mildest verdict; of two alike the later."""
    claims = [x for x in rounds if x.get("solver_status") == "claim" and x.get("claim_file")]
    return max(claims, key=lambda x: (bool(x.get("held_up")), RANK.get(x.get("verdict"), 1), x["round"]), default={})


def _points_of(run_dir: Path, transcript, agent) -> dict:
    """The small points the check of a repair was shown, by number: they stand in its prompt only ({} when the host has deleted that)."""
    import crucible_launch as cl
    for d in cl.launches_of(run_dir, [transcript]) if agent else []:
        text = cl._first_prompt(d, agent)
        if "\n" in text:
            shown, out = re.search(r"Smaller points the repair was given as well.*?\n(.*?)\n\s*SUBMISSION \(origin", text, re.S), {}
            for line in shown.group(1).split("\n") if shown else []:      # a point may have several lines, and the host sets a prompt in
                line, head = line.strip(), f"{len(out) + 1}. "
                if line.startswith(head):
                    out[len(out) + 1] = line[len(head):]
                elif out:
                    out[len(out)] += "\n" + line
            return {n: x.strip() for n, x in out.items()}
    return {}


def build_checkpoint(run_dir: Path, transcript=None, write=True):
    """checkpoint.json: where every unit stands, from what the run's agents returned.
    Agents that were still running when the run stopped are lost; everything they built on is kept.
    Returns the file's path, or with write=False the text without touching the file."""
    res, started, td, when = _returned(run_dir, transcript)
    final = {}
    rj = run_dir / "result.json"
    plan, plan_path = _latest_plan(run_dir, td, res)
    if rj.exists() and not (plan_path and rj.stat().st_mtime < Path(plan_path).stat().st_mtime):  # an older result.json is an earlier session's
        try:
            final = {r["id"]: r for r in json.loads(rj.read_text()).get("results", [])}
        except Exception:
            final = {}
    scopes_all = _planned_units(plan, res)
    ids = [s["id"] for s in scopes_all]
    for lab in list(started):
        p = lab.split(":")
        if p[0] in SCOPE_ROLES and len(p) > 1 and p[1] not in ids:
            ids.append(p[1])   # gap, restructured and escalated scopes
    ids += [i for i in final if i not in ids]   # established results of this session
    by_plan = {s["id"]: s for s in scopes_all}
    worked = {lab.split(":")[1] for lab in started if lab.split(":")[0] in SCOPE_ROLES and ":" in lab}
    # what a unit submitted in a round: its solver's result, or the joined result of its parts or finders
    made = lambda sid, r: res.get(f"solver:{sid}:r{r}") or res.get(f"join:{sid}:r{r}")
    scopes = []
    for sid in ids:
        sd = run_dir / "scopes" / sid
        versions = sorted({int(m.group(1)) for l in res for m in [re.match(rf"^(?:solver|join):{re.escape(sid)}:r(\d+)$", l)] if m})
        rounds = [r for r in versions if _attack(res, sid, r)]
        rec = {"id": sid, "title": by_plan.get(sid, {}).get("title", sid), "difficulty": by_plan.get(sid, {}).get("difficulty"),
               "depends_on": by_plan.get(sid, {}).get("depends_on", []), "dir": str(sd), "rounds": [], "contract_path": None}
        if by_plan.get(sid, {}).get("parent"):
            rec["parent"] = by_plan[sid]["parent"]
        if any(u.get("parent") == sid for u in scopes_all):
            rec["parts"] = [u["id"] for u in scopes_all if u.get("parent") == sid]
        if f"contract:{sid}" in res or (sd / "contract.md").exists():
            rec["contract_path"] = str(sd / "contract.md")
        avenues, untried = {}, []
        for r in rounds:
            sv, cr = made(sid, r) or {}, _attack(res, sid, r)
            obs = cr.get("objections") or []
            n = sum(map(_blocking, obs))
            rec["rounds"].append({"round": r, "solver_status": sv.get("status"), "claim": (sv.get("claim") or "")[:600], "verdict": _verdict(cr),
                                  "blocking": n, "non_blocking": len(obs) - n, **({"held_up": True} if _held_up(cr, n) else {}),
                                  "claim_file": str(sd / f"round-{r:02d}" / "claim.md"), "critique_file": str(sd / f"round-{r:02d}" / "critique.md")})
            for a in sv.get("avenues") or []:
                avenues[a.get("avenue")] = a
            untried = (cr.get("exhaustion") or {}).get("untried_avenues") or []
        best = _best(rec["rounds"]).get("round")
        began = lambda *labels: next((when[l, True] for l in labels if (l, True) in when), None)
        # a review, a ruling or a repair is about the version that was there when it began: after a continuation those of an earlier one say nothing about the new one
        since = began(f"solver:{sid}:r{best}", f"join:{sid}:r{best}")
        counts = lambda l, ended=True: (l, ended) in when and (since is None or when[l, ended] > since)
        got = lambda role: res.get(f"{role}:{sid}") if counts(f"{role}:{sid}") else None
        # made, and the run stopped before its check came back: nobody has judged it, but it is there (until v6.3: "not started").
        # Where a version has passed its check, only one that was begun after that matters: not an attempt it was quicker than
        passed = began(f"critic:{sid}:r{best}", f"critic2:{sid}:r{best}") if _best(rec["rounds"]).get("held_up") else None
        made_only = [{"round": r, "solver_status": sv.get("status"), "claim": (sv.get("claim") or "")[:600], "claim_file": str(sd / f"round-{r:02d}" / "claim.md")}
                     for r in versions if r not in rounds and (passed is None or (began(f"solver:{sid}:r{r}", f"join:{sid}:r{r}") or 0) > passed) for sv in [made(sid, r) or {}] if str(sv.get("claim") or "").strip()]
        if made_only:
            rec["unchecked"] = made_only
        # the attack that stands is the best round's (after parallel attempts the last round is not the best one)
        last_c = _attack(res, sid, best or rounds[-1]) if rounds else {}
        ruled = {x.get("id"): x for x in ((got("referee") or {}).get("rulings") or []) if isinstance(x, dict)}
        cleared = lambda o: (ruled.get(o.get("id")) or {}).get("ruling") == "caveat" or ((ruled.get(o.get("id")) or {}).get("ruling") == "rejected" and (ruled.get(o.get("id")) or {}).get("check_executed"))
        rec["open_findings"] = [{"id": o.get("id"), "blocking": _blocking(o) and not cleared(o), "severity": o.get("severity"), "class": o.get("class"), "issue": o.get("issue"), "failing_check": o.get("failing_check")}
                                for o in last_c.get("objections") or []]
        if ruled:
            rec["referee"] = {"upheld": sum(1 for o in rec["open_findings"] if o["blocking"]), "ruled": len(ruled)}
        rec["untried_avenues"] = [a["avenue"] for a in avenues.values() if a.get("outcome") == "next"] + list(untried)
        if best:
            rec["best_round"], rec["best_claim_file"] = best, str(sd / f"round-{best:02d}" / "claim.md")
        if rounds:
            rec["latest_claim_file"] = str(sd / f"round-{rounds[-1]:02d}" / "claim.md")
        votes = [res[l] for l in sorted(res) if l.startswith(f"debunk:{sid}:") and res[l] and counts(l)]
        deb_started = [l for l in started if l.startswith(f"debunk:{sid}:") and (counts(l) or counts(l, False))]
        rec["review"] = [{"core_verdict": v.get("core_verdict"), "material_flaws": v.get("material_flaws", []), "fixable_flaws": (v.get("fixable_flaws") or [])[:8]} for v in votes]
        mended, chk = got("repair"), got("repair-check")
        if mended and (chk or {}).get("repaired"):
            rec["best_claim_file"] = str(sd / "debunk" / "repair" / "claim.md")
        if sid in final:
            rec["stage"], rec["final"] = "finished", final[sid].get("final")
            if final[sid].get("open") is not None:      # the engine's own list: a repair may have settled some of the last attack's findings
                full = {o["id"]: o for o in rec["open_findings"]}
                rec["open_findings"] = [{**{"id": o.get("id"), "severity": o.get("severity"), "class": o.get("class"), "issue": o.get("issue"), "failing_check": o.get("check")}, **full.get(o.get("id"), {}), "blocking": bool(o.get("blocking"))}
                                        for o in final[sid]["open"]]
                rec["caveats"] = final[sid].get("caveats") or []
        elif votes and (len(votes) == len(deb_started) or any(counts(f"{x}:{sid}", ended) for x in ("appeal", "repair") for ended in (True, False))):      # what follows the reviews has begun: one of them failed, and none is still to come
            rec["stage"] = "reviewed"
            given = _points_of(run_dir, transcript, started.get(f"repair-check:{sid}")) if chk else {}
            rec["final"], rec["caveats"], owed = _settled(votes, len(deb_started), got("appeal"), mended, chk, given)
            if owed or made_only:                  # or the part was taken up again, and its newer version is still to be checked
                rec["repair_open"] = True
            if given and chk.get("repaired") and isinstance(chk.get("points_left"), list):      # what the attacker saw was among these points: what is left of it stands under caveats now
                rec["open_findings"] = [o for o in rec["open_findings"] if o["blocking"]]
        elif deb_started:
            rec["stage"] = "in_review"
        elif best and rec["difficulty"] == "trivial" and not made_only and _held_up(last_c, sum(o["blocking"] for o in rec["open_findings"])):
            # a trivial part gets no reviewers: its check is all that was planned for it, and it passed
            rec["stage"], rec["final"] = "reviewed", "flawed" if any(o.get("severity") != "minor" for o in rec["open_findings"]) else "verified"
        elif rounds or made_only:
            rec["stage"] = "in_rounds"
            if rounds:
                rec["last_attack_blocking"] = rec["rounds"][-1]["blocking"]
        elif any(l.split(":")[0] in ("seat", "sort", "verify", "look", "lead", "join") and l.split(":")[1] == sid for l in res if ":" in l) or any(p in worked for p in rec.get("parts") or []):
            rec["stage"] = "gathering"
        elif rec["contract_path"]:
            rec["stage"] = "contract_only"
        else:
            rec["stage"] = "not_started"
        scopes.append(rec)
    # a continuation reuses the run dir: keep what earlier sessions recorded for scopes this journal does not cover
    old_path = run_dir / "checkpoint.json"
    if old_path.exists():
        try:
            old = {x["id"]: x for x in json.loads(old_path.read_text()).get("scopes", [])}
        except Exception:
            old = {}
        merged = []
        for rec in scopes:
            o = old.pop(rec["id"], None)
            if o and rec["id"] not in worked:  # no agent of this session worked on it: the earlier record stands, with this plan's
                # title / difficulty / depends_on and this session's final; an earlier "finished" of a re-planned scope is not one
                new = {k: rec[k] for k in ("title", "difficulty", "depends_on")} if rec["id"] in by_plan else {}
                new.update({k: rec[k] for k in ("stage", "final", "caveats") if k in rec} if rec["id"] in final else {})
                rec = {**o, **new}
                if rec.get("stage") == "finished" and rec["id"] not in final:
                    rec["earlier_final"], rec["stage"] = rec.pop("final", None), "in_rounds" if rec.get("rounds") else "contract_only" if rec.get("contract_path") else "not_started"
            elif o:
                have = {x["round"] for x in rec["rounds"]}
                rec["rounds"] = [x for x in o.get("rounds", []) if x["round"] not in have] + rec["rounds"]
                rec["contract_path"] = rec["contract_path"] or o.get("contract_path")
                for k in ("best_round", "best_claim_file", "latest_claim_file"):  # an earlier best claim stands while this session has none
                    if k not in rec and o.get(k):
                        rec[k] = o[k]
                top = _best(rec["rounds"])
                if have and top and "/debunk/repair/" not in str(rec.get("best_claim_file")):  # ranked over every session's rounds, as one session does
                    rec["best_round"], rec["best_claim_file"] = top["round"], top["claim_file"]
                if not have:  # its agents of this session finished no round (resumed scope stopped in flight): the earlier attack still stands
                    rec.update({k: o[k] for k in ("open_findings", "untried_avenues", "last_attack_blocking") if o.get(k) is not None})
                    if o.get("unchecked"):
                        rec.setdefault("unchecked", o["unchecked"])
                    if rec["stage"] in ("not_started", "contract_only") and (rec["rounds"] or rec.get("unchecked")):
                        rec["stage"] = "in_rounds"
            merged.append(rec)
        scopes = merged + list(old.values())
    lost = [l for l, a in started.items() if l not in res]
    ck = {"runDir": str(run_dir), "problem_file": str(run_dir / "problem.md"), "plan_file": plan_path, "transcriptDir": td,
          "built": time.strftime("%Y-%m-%dT%H:%M:%S"), "agents_finished": len(res), "agents_lost_in_flight": lost,
          "stages": {k: sum(1 for x in scopes if x["stage"] == k) for k in ("finished", "reviewed", "in_review", "in_rounds", "gathering", "contract_only", "not_started")},
          "scopes": scopes,
          "how_to_read": "stage: finished (the run ended normally; final = its status), reviewed (attacker and review panel done, or a trivial scope whose attacker found nothing that sends it back; caveats = what is still open on it: a flaw named only under review was mended; repair_open = the run stopped before those flaws were mended, or before a newer version, listed under unchecked, was judged), in_review (survived the attacker; review incomplete), "
                         "in_rounds (best attempt so far; open_findings are from the last attack; unchecked = finished versions whose attack had not ended: nobody has judged them; next to a version that passed its attack, only newer ones), gathering (its parts or finders have begun to report, nothing is joined yet: read the parts, or its files), "
                         "contract_only, not_started. A unit with parts is a team; a part names its parent. Blocking findings are what kept a scope from being accepted."}
    if not write:
        return json.dumps(ck)
    out = run_dir / "checkpoint.json"
    out.write_text(json.dumps(ck, indent=1))
    return out


def _problem_text(run_dir: Path) -> str:
    pf = run_dir / "problem.md"
    if not pf.exists():
        return ""
    t = pf.read_text(errors="replace")
    m = re.search(r"^# Problem[^\n]*\n(.*?)(?=^# )", t, re.S | re.M)
    return (m.group(1) if m else t).strip()


def continue_info(path: Path) -> int:
    """Which run a handoff belongs to, where it stands, and where the front desk puts what the user says now."""
    run_dir = path if path.is_dir() else path.parent  # <runDir>/crucible-handoff.md also after save set it aside
    if not (run_dir / "problem.md").exists():
        print(json.dumps({"error": f"no crucible run at {run_dir} (problem.md missing)"}))
        return 1
    run_dir = run_dir.resolve()
    d = json.loads(build_checkpoint(run_dir).read_text())      # always anew: a later launch may have gone on since the last one
    ho = run_dir / "crucible-handoff.md"
    n = 1 + max([int(re.sub(r"\D", "", p.stem) or 1) for p in run_dir.glob("context-continue*")] or [0])
    print(json.dumps({"runDir": str(run_dir), "problem": _problem_text(run_dir), "handoff": str(ho) if ho.exists() else None, "stages": d.get("stages"),
                      "parts": [f"{s.get('title') or s['id']}: {s.get('final') or s['stage']}" + ((" (there is a newer version that" if s.get("final") else " (a finished version") + " nobody has checked yet)" if s.get("unchecked") else " (its flaws were still to be mended)" if s.get("repair_open") else "")
                                for s in d.get("scopes", []) if not s.get("parent")],
                      "write_what_is_new_to": str(run_dir / f"context-continue{n if n > 1 else ''}.md")}, indent=1, ensure_ascii=False))
    return 0


def _closed_figures(run_dir: Path) -> dict:
    """What the one agent of a closing launch cannot know: the price shown at approval, how many agents all launches started,
    and where every part stood. Without it the run stands in the history with nothing to learn from."""
    import crucible_launch as cl
    ck, cost = json.loads((run_dir / "checkpoint.json").read_text()), (cl._read(cl.lay(run_dir) / "planned.json", {}) or {}).get("cost") or {}
    finals = {}
    for s in ck.get("scopes") or []:
        k = s.get("final") or s["stage"]
        finals[k] = finals.get(k, 0) + 1
    return {"finals": finals, "skipped": [s["id"] for s in ck.get("scopes") or [] if s["stage"] == "not_started"],
            "budget": {"agents": ck.get("agents_finished", 0) + len(ck.get("agents_lost_in_flight") or []), "estimate": (cost.get("estimate") or {}).get("agents"),
                       "ceiling": (cost.get("ceiling") or {}).get("agents"), "wrapped": True}}


def save(output_file: Path, run_dir: Path, transcript_arg=None, run_id_arg=None, session_arg=None, kind="run") -> int:
    run_dir = run_dir.resolve()
    result, transcript, wf_id = parse_output(output_file)
    whose = Path(str((result or {}).get("runDir") or run_dir)).expanduser().resolve()
    if whose != run_dir and whose.is_dir():
        print(f"nothing was saved: this is the result of another run. Run `save {output_file} {whose}`")
        return 1
    run_dir.mkdir(parents=True, exist_ok=True)
    if result is not None and result.get("planOnly"):      # a plan that waits for the user's word
        import crucible_launch as cl
        print(cl.keep_plan(run_dir, result))
        print(f"next: show the user the approach and its cost and ask (SKILL.md section 3). They agree: `launch {run_dir} --approved`. They want a change: put it into approved-plan.json and price it with `launch {run_dir} --check`")
        return 0
    if result is not None and result.get("paused"):
        return _set_paused(run_dir, result)
    if not transcript_arg:  # a path in the output text may be an agent quoting another session's transcript (or none that
        # exists): the newest journal that names this run dir is this session's; the quoted path only if there is none
        quoted = Path(transcript).expanduser() if transcript and (Path(transcript).expanduser() / "journal.jsonl").exists() else None
        if quoted and (run_dir / ".launches" / "options.json").exists():      # since v6 the agents' own record tells whose it is
            import crucible_launch as cl
            quoted = quoted if quoted in cl.launches_of(run_dir, [quoted]) else None
            transcript = str(quoted) if quoted else _locate_transcript(run_dir)[0]
        else:
            transcript = _locate_transcript(run_dir)[0] or (str(quoted) if quoted else None)
    else:
        transcript = transcript_arg
    wf_id = run_id_arg or (Path(transcript).name if transcript else wf_id)  # the transcript dir is named after its run
    if result is None:
        print(f"could not find the crucible result in {output_file}; write it to {run_dir}/result.json and run: crucible_run.py index {run_dir}")
        return 1
    if result.get("closed"):
        try:
            result.update(_closed_figures(run_dir))
        except Exception as e:      # bookkeeping must never block giving the user their answer
            print(f"the figures of the stopped run were not added: {e}")
    (run_dir / "result.json").write_text(json.dumps(result, indent=1))
    meta = {"transcriptDir": transcript, "workflowRunId": wf_id, "outputFile": str(output_file), "savedAt": time.strftime("%Y-%m-%dT%H:%M:%S")}
    old_meta = run_dir / "run-meta.json"
    if old_meta.exists():  # a close or continuation keeps the trail of the earlier workflow runs of this run dir
        try:
            om = json.loads(old_meta.read_text())
            meta["earlierRuns"] = om.get("earlierRuns", []) + [{k: om.get(k) for k in ("transcriptDir", "workflowRunId", "savedAt")}]
        except Exception:
            pass
    elif (run_dir / "checkpoint.json").exists():
        try:
            meta["earlierRuns"] = [{"transcriptDir": json.loads((run_dir / "checkpoint.json").read_text()).get("transcriptDir")}]
        except Exception:
            pass
    (run_dir / "run-meta.json").write_text(json.dumps(meta, indent=1))
    # the run is over: a helper session still alive has no owner left to hand anything to
    import crucible_helper as hp
    try:
        n = hp.reap(run_dir, "the run ended")
        hs = hp.summary(run_dir)
        if hs:
            print(f"helpers: {hs['count']} started ({', '.join(f'{k} {v}' for k, v in hs['by_status'].items())}), {hs['weighted_agents']} of {hs['allowance']} weighted agents used, "
                  f"deepest level {hs['max_depth']}, {hs['refused']} refused" + (f"; {n} still alive at the end, now stopped" if n else ""))
        ts = hp.trials(run_dir)
        if ts:
            print(f"trial sessions: {ts['count']}, {ts['minutes'] / 60:.1f} hours, as much as {ts['eq']:.1f} average agents of the run")
    except Exception as e:      # bookkeeping must never block giving the user their answer
        print(f"helpers not closed: {e}")
    metrics = build_metrics(run_dir, meta)
    if result.get("closed"):
        print(f"closed run: the checkpoint it was closed from is kept: {run_dir / 'checkpoint.json'}")
    else:
        try:
            print(f"checkpoint: {build_checkpoint(run_dir, transcript)}")
        except Exception as e:  # bookkeeping must never block giving the user their answer
            print(f"checkpoint not written: {e}")
    use = _week_use(run_dir, result, metrics)
    st_path = None
    if session_arg:
        _h = sorted(Path.home().glob(f".claude/projects/*/{session_arg}.jsonl"))
        st_path = str(_h[0]) if _h else None
    pid = write_proposal(run_dir, result, meta, st_path)
    if pid:
        print(f"self-review notes recorded: {PROPOSALS / (pid + '.md')}")
    if result.get("atlas") is not None:
        print(f"atlas: {build_atlas(run_dir)}")
    for f in write_outputs(run_dir, result):
        print(f"written from the result: {f}")
    rep_path = write_inline_report(run_dir, result)
    if rep_path:
        print(f"report written from the result (no synthesizer report found): {rep_path}")
    idx = build_index(run_dir)
    problem = ""
    pf = next((p for p in (run_dir / "request.md", run_dir / "problem.md") if p.exists()), None)
    if pf:
        problem = next((l.strip()[:200] for l in pf.read_text(errors="replace").splitlines() if l.strip() and not l.startswith("# ") and not re.fullmatch(r"\[[^\]]*\]:?", l.strip())), "")      # nor a note in brackets
    counts = dict(result.get("finals") or {})
    for r in result.get("results", []):
        counts[r["final"]] = counts.get(r["final"], 0) + 1
    m, eff, org = metrics or {}, (metrics or {}).get("efficiency") or {}, result.get("org") or {}
    tot = m.get("totals", {})
    row = {"runDir": str(run_dir), "kind": kind, "problem": problem, "savedAt": meta["savedAt"], "transcriptDir": transcript,
           "workflowRunId": wf_id, "sessionTranscript": st_path, "planOnly": False, "counts": counts, "proposal": pid, "meter": use,
           "org": {k: org.get(k) for k in ("units", "teams", "tiers", "blindSeats")} if org else None,
           "metrics": {"agents": tot.get("agents"), "output": tot.get("output"), "context": tot.get("context"),
                       "paid_usd": round(m.get("paid_calls", {}).get("cost_usd", 0), 4), "cache_hits": m.get("cache_hits", {}).get("count")} if metrics else None,
           "efficiency": {k: eff.get(k) for k in ("wall_s", "active_s", "mean_live", "peak_live", "low_live_share", "second_half_mean_live", "attempts", "budget", "loop_share_of_output", "parts_over_two_rounds", "slowest_part_span_share")} if eff.get("wall_s") else None,
           "routing": (result.get("routing") or {}).get("profile"), "engine": result.get("engineVersion")}
    with _registry_lock():      # one line per run folder
        _registry_write([json.dumps(r) for r in _registry_rows() if r.get("runDir") != str(run_dir)] + [json.dumps(row)])
    print(f"saved {run_dir}/result.json and {idx}")
    print("status counts: " + (", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or ("closed from checkpoint" if result.get("closed") else "none")))
    # the user gets answer.md (written for them); report.md is the internal record and is never presented
    if metrics:
        pc = metrics.get("paid_calls", {})
        if use:
            tried = use.get("trials") or 0
            print(f"share of a week drawn by this run: about {round(use['drawn'] + tried, 2)}%" + (f" ({use['drawn']}% by its agents, {tried}% by the sessions they started to try things out)" if tried else ""))
        if LEDGER:
            print(f"paid data calls in this run: {pc.get('calls', 0)}, ${pc.get('cost_usd', 0):.4f}, {pc.get('failed', 0)} failed")
    for q in result.get("askUser") or []:
        print("ask: " + " ".join(str(q).split()))
    ans, syn, r0 = run_dir / "answer.md", result.get("synthesis") or {}, the_one(result)
    left = _left_open(r0) if syn.get("inline") else []      # no synthesizer went through what is open: the front desk does
    if syn.get("inline") and r0.get("final") in NOT_SETTLED:
        print(f"not settled: {NOT_SETTLED[r0['final']]}")
    for x in left:
        print(f"left open: {x}")
    heed = " and heed the lines `left open`" if left else ""
    if syn.get("inline") and r0.get("withheld"):      # whoever wrote the reply was kept from this, so that it would not steer the result
        print("not told to whoever wrote the reply: " + " ".join(str(r0["withheld"]).split()))
        heed += ", after a sentence of your own on what it means for what its writer was not told"
    if ans.exists():
        print(f"next: read {ans} and give it to the user{heed} (SKILL.md section 4)")
    elif syn.get("inline") and r0.get("final") not in NOTHING_HOLDS and r0.get("claimPath") and Path(r0["claimPath"]).exists():
        print(f"next: no answer.md, this run had a single part: write the answer from its claim file {r0['claimPath']}{heed} (SKILL.md section 4). Nobody but its author has read that file: what you take from it must stand in the artifacts beside it too")
    elif syn.get("inline"):     # nothing holds, or the part failed before it had written anything
        print(f"next: there is no result that holds. Say first that it was not solved, then what was learned: from the lines above, {run_dir / 'report.md'} and {r0.get('dir')} (SKILL.md section 4)")
    else:  # the synthesizer or closer failed or returned nothing
        print(f"next: this session returned no answer (answer.md was not written): say so first, then answer from {run_dir / ('report.md' if result.get('results') else 'checkpoint.json')} and the claim files it lists (SKILL.md section 4)")
    return 0


# How a result ended, for whoever writes the answer of a run with a single part. (The synthesizer of a larger one has the same key.)
NOT_SETTLED = {"contested": "those who reviewed it did not agree that it holds, and that was not resolved",
               "flawed": "it holds at the core, but a flaw that matters is still in it",
               "unreviewed": "one agent checked it; the review by others did not take place",
               "unconverged": "findings that matter were still open when the work stopped: a best attempt, not a result",
               "exhausted": "every credible way was tried and failed: a dead end, with its evidence",
               "debunked": "it was refuted, and a second look confirmed the refutation",
               "failed": "it did not hold when it was checked, or nobody could finish it",
               "blocked": "it could not be done as it was asked or divided"}
NOTHING_HOLDS = ("debunked", "failed", "blocked")


def _left_open(r: dict) -> list:
    """What the checker and the reviewers of a part found and nobody mended, a line each. In a larger run the synthesizer
    is given it; a run with a single part has none."""
    line = lambda t: re.sub(r"\s+", " ", str(t)).strip()
    found = [line(o.get("issue")) + (f" [{line(o['where'])}]" if o.get("where") else "") for o in r.get("open") or [] if o.get("issue")]
    return [*[f"a reviewer's case against it: {line(a)}" for a in r.get("against") or [] if line(a)], *found, *[line(c) for c in r.get("caveats") or [] if line(c)]]


def _week_use(run_dir: Path, result: dict, metrics: dict):
    """What the run's agents drew of the week: expected by the engine, and drawn, from their tokens or as the office mod measured
    it. Later launches learn from it (crucible_launch.calibration). trials: what the sessions drew that they started to try something out."""
    m = result.get("meter") or {}
    if not m.get("expected"):
        return None
    try:
        import crucible_launch as cl
        import crucible_helper as hp
        w, agents = cl._weights(run_dir), (metrics or {}).get("agents") or []
        tokens = sum(_drew(a, w) for a in agents if a.get("launch") == agents[-1].get("launch"))      # the engine's figure is for the last launch, so the tokens must be too
        opts, rates = (cl._read(cl.lay(run_dir) / x, {}) or {} for x in ("options.json", "office.json"))
        base = float(rates.get("factor") or cl.base_factor())      # as that launch was priced: a promotion may have ended since
        # what the office mod summed up while they worked is the better figure; tokens need no mod
        whole = sum(_drew(a, w) for a in agents)
        cost = (cl._read(cl.lay(run_dir) / "planned.json", {}) or {}).get("cost") or {}      # the time shown at approval, for the next forecast
        time_ = {"minutes_shown": cost["minutes"], "pace_used": (cost.get("calibration") or {}).get("pace") or 1, "wrapped": bool((result.get("budget") or {}).get("wrapped"))} if cost.get("minutes") else {}
        return {**time_, "expected": m["expected"], "measured": round(m.get("measured") or tokens, 2), "drawn": round(whole, 2), "trials": round(hp.trials(run_dir).get("eq", 0) * cl.PER_AGENT * base, 2), "by": "office" if m.get("measured") else "tokens",
                "factor_used": opts.get("factor") or base, "factor_base": base, "week_used": m.get("weekUsed")}
    except Exception as e:      # bookkeeping must never block giving the user their answer
        print(f"share of the week not computed: {e}")
        return None


def rsi(repo: Path, init=False) -> int:
    """RSI.md: a product's own improvement policy and feedback log (references/RSI-template.md). The front desk reads it
    before a run on that product; nothing here changes the product."""
    f, fb = repo / "RSI.md", repo / "feedback"
    if init:
        if not repo.is_dir():
            print(json.dumps({"error": f"{repo} is not a directory"})); return 1
        made = []
        if not f.exists():
            f.write_text((REPO / "references" / "RSI-template.md").read_text().replace("<PRODUCT>", repo.resolve().name)); made.append(str(f))
        for d in ("open", "done", "declined"):
            (fb / d).mkdir(parents=True, exist_ok=True)
        if not (fb / "README.md").exists():
            (fb / "README.md").write_text((REPO / "references" / "RSI-feedback-readme.md").read_text()); made.append(str(fb / "README.md"))
        print(json.dumps({"created": made, "rsi": str(f), "feedback": str(fb)}, indent=1)); return 0
    items = []
    for x in sorted((fb / "open").glob("*.md")) if (fb / "open").is_dir() else []:
        t = x.read_text(errors="replace")
        items.append({"file": str(x), "title": next((l.lstrip("# ").strip() for l in t.splitlines() if l.strip()), x.stem), "chars": len(t)})
    print(json.dumps({"rsi": str(f) if f.exists() else None, "feedback_dir": str(fb) if fb.is_dir() else None, "open_feedback": items,
                      "hint": None if f.exists() else "no RSI.md here: `crucible_run.py rsi-init <repo>` creates one"}, indent=1))
    return 0


def efficiency_cmd(n: int) -> int:
    rows = [r for r in _registry_rows() if r.get("efficiency")][-n:]
    if not rows:
        print("no run with efficiency numbers yet (they are recorded from engine v5 on, at save)"); return 0
    print("saved             engine routing    wall  live(mean/peak) <=2-live  2nd-half-live  loop-out  >2-round parts  problem")
    for r in rows:
        e = r["efficiency"]
        print(f"{r.get('savedAt', '')[:16]}  {r.get('engine') or '?':6} {r.get('routing') or '?':9} {(e.get('active_s') or e['wall_s']) // 60:4}m  {e['mean_live']:5}/{e['peak_live']:<3}       {round(100 * e['low_live_share']):3}%  {e['second_half_mean_live']:13}  {round(100 * e['loop_share_of_output']):6}%  {e['parts_over_two_rounds']:14}  {r.get('problem', '')[:50]}")
    return 0


def list_runs(n: int) -> int:
    if not REGISTRY.exists():
        print("no runs recorded")
        return 0
    rows = [json.loads(l) for l in REGISTRY.read_text().splitlines() if l.strip()][-n:]
    for r in rows:
        print(f"{r['savedAt']}  {r.get('counts')}  {r['runDir']}\n    {r.get('problem', '')}")
    return 0


def tree_cmd(run_dir: Path) -> int:
    import crucible_launch as cl
    res = _read_json(run_dir / "result.json")
    units = ((res.get("plan") or {}).get("scopes")) or _planned_units(_latest_plan(run_dir)[0], {})
    finals = {r["id"]: r.get("final") for r in res.get("results") or []}
    print(cl.tree(units, finals, at=cl.started_in(run_dir)) or "no plan here yet")
    for e in (res.get("org") or {}).get("edits") or []:
        print(f"changed on the way ({e.get('at')}): {e.get('op')} {e.get('id')}{' from ' + ', '.join(e['from']) if e.get('from') else ''}: {e.get('why')}")
    return 0


def _read_json(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}


def main(argv):
    if argv and argv[0] in ("new", "launch", "plan", "status", "week"):
        import crucible_launch as cl
        return cl.main(argv)
    if len(argv) >= 2 and argv[0] == "tree":
        return tree_cmd(Path(argv[1]).expanduser())
    if len(argv) >= 3 and argv[0] == "save":
        opts = {argv[i]: argv[i + 1] for i in range(3, len(argv) - 1) if argv[i].startswith("--")}
        return save(Path(argv[1]).expanduser(), Path(argv[2]).expanduser(), opts.get("--transcript"), opts.get("--run-id"), opts.get("--session"), opts.get("--kind", "run"))
    if len(argv) >= 2 and argv[0] == "metrics":
        o = {argv[i]: argv[i + 1] for i in range(2, len(argv) - 1) if argv[i].startswith("--")}
        return metrics_cmd(Path(argv[1]).expanduser(), o.get("--transcript"))
    if argv and argv[0] == "proposals":
        return list_proposals(len(argv) > 1 and argv[1] == "all")
    if len(argv) >= 3 and argv[0] == "evolve-save":
        return evolve_save(Path(argv[1]).expanduser(), Path(argv[2]).expanduser())
    if len(argv) >= 3 and argv[0] == "stage":
        # a run is launched with `launch`; this is for the review workflow, whose script must be readable in the folder it works in
        rd, src = Path(argv[1]).expanduser(), REPO / "engine" / argv[2]
        if not src.exists() or argv[2] == "crucible-engine.js":
            print(json.dumps({"error": f"{argv[2]} is not staged this way: a run is launched with `launch <runDir> --plan`"})); return 1
        rd.mkdir(parents=True, exist_ok=True)
        (rd / argv[2]).write_text(src.read_text())
        print(json.dumps({"scriptPath": str(rd / argv[2])}))
        return 0
    if argv and argv[0] == "desk":
        return desk()
    if len(argv) >= 2 and argv[0] in ("rsi", "rsi-init"):
        return rsi(Path(argv[1]).expanduser(), init=argv[0] == "rsi-init")
    if argv and argv[0] == "efficiency":
        return efficiency_cmd(int(argv[1]) if len(argv) > 1 else 10)
    if argv and argv[0] in ("host", "code-mode"):   # what the front desk needs to know about the host session it runs in
        print(json.dumps(host_info(), indent=1))
        return 0
    if argv and argv[0] == "repo":
        print(REPO); return 0
    if argv and argv[0] == "install":
        return install(argv[argv.index("--host") + 1] if "--host" in argv and argv.index("--host") + 1 < len(argv) else "claude")
    if argv and argv[0] == "history":
        return history(int(argv[1]) if len(argv) > 1 else 20)
    if argv and argv[0] == "review-due":
        return review_due()
    if argv and argv[0] == "review-pack":
        import crucible_review as rv
        refs, fb, i = [], None, 1
        while i < len(argv):
            if argv[i] == "--feedback" and i + 1 < len(argv):
                fb = argv[i + 1]; i += 2
            elif argv[i] == "--runs":
                i += 1
            else:
                refs.append(argv[i]); i += 1
        return rv.review_pack(refs or None, fb)
    if len(argv) >= 2 and argv[0] == "probe-check":
        import crucible_review as rv
        o = {argv[i]: argv[i + 1] for i in range(2, len(argv) - 1) if argv[i].startswith("--")}
        prov = o.get("--provider", "claude")
        return rv.probe_check(Path(argv[1]).expanduser(), o.get("--routes", "opus@medium,opus@high" if prov == "claude" else "@high"), "--dry" in argv, prov)
    if len(argv) >= 2 and argv[0] == "digest":
        import crucible_review as rv
        d, err = rv.resolve_run(argv[1])
        if err:
            print(err); return 1
        print(rv.digest_md(rv.run_digest(d, next((r for r in _registry_rows() if r.get("runDir") == str(d)), None))))
        return 0
    if len(argv) >= 2 and argv[0] == "index":
        print(build_index(Path(argv[1]).expanduser()))
        return 0
    if len(argv) >= 2 and argv[0] == "checkpoint":
        o, rd = {argv[i]: argv[i + 1] for i in range(2, len(argv) - 1) if argv[i].startswith("--")}, Path(argv[1]).expanduser().resolve()
        import crucible_helper as hp
        n = hp.reap(rd, "the run was stopped")   # a stopped run leaves no helper session behind
        print(build_checkpoint(rd, o.get("--transcript")))
        if n:
            print(f"helper sessions stopped: {n}")
        return 0
    if len(argv) >= 2 and argv[0] == "continue-info":
        return continue_info(Path(argv[1]).expanduser())
    if argv and argv[0] == "list":
        return list_runs(int(argv[1]) if len(argv) > 1 else 20)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
