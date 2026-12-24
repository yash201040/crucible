#!/usr/bin/env python3
"""A stand-in for scripts/crucible_agent.py in tests: answers as an agent of its seat would, from the reply format it is given
and the seat record at the end of its prompt. No model is called. Every call is logged to $STAND_IN_LOG.
$STAND_IN_FAIL: labels (comma-separated) that fail; $STAND_IN_STOP_AFTER: after this many calls the runner is stopped."""
import json, os, re, signal, sys, time
from pathlib import Path

a = sys.argv[1:]
o = {a[i]: a[i + 1] for i in range(1, len(a) - 1) if a[i].startswith("--")}
prompt = Path(o["--prompt-file"]).read_text()
i = prompt.rfind("CRUCIBLE-SEAT ")
card = json.JSONDecoder().raw_decode(prompt[i + 14:])[0] if i >= 0 else {}
label = card.get("seat", "?")
role = re.sub(r"^L\d+:", "", label).split(":")[0]
schema = json.loads(Path(o["--schema-file"]).read_text()) if o.get("--schema-file") else {}


def fill(s):
    if "enum" in s:
        return s["enum"][0]
    t = s.get("type")
    if t == "object":
        return {k: fill(v) for k, v in (s.get("properties") or {}).items() if k in (s.get("required") or [])}
    return {"string": "", "array": [], "boolean": False, "number": 0, "integer": 0}.get(t if isinstance(t, str) else (t or ["string"])[0], "")


def unit(id, **more):
    return {"id": id, "title": f"{id} title", "statement": f"{id} statement", "in_scope": "all of it", "out_of_scope": "the rest", "success_criterion": "it holds", "verification_oracles": ["run it"],
            "domain_checks": ["d"], "debunk_lenses": ["does it hold"], "starting_angle": "start", "depends_on": [], "priority": 2, "difficulty": "easy", "writes": [], "owns": [f"{id} surface"], **more}


def plan(scopes, **more):
    return {"problem_restatement": "p", "deliverable": "a checked answer", "complexity_tier": "M", "strategy": "exhaustive", "strategy_rationale": "r", "horizon": "single_pass", "success_definition": "all of it holds",
            "why_split": "two different kinds of work", "success_items": [{"id": "S1", "item": "it holds", "owner": scopes[0]["id"], "quote": "faults"}], "scopes": scopes, "integration_notes": "b puts it together", "shared_data": [],
            "assumptions": ["the files are current"], "risks": [], "rethink_after": [], **more}


def submission():
    return {"status": "claim", "claim": f"{label} claim", "assertions": [f"{label} fact"], "provenance": "worked it out", "evidence": [{"kind": "executed", "detail": "ran it", "where": "log"}], "acceptance": [],
            "objection_responses": [], "avenues": [{"avenue": "the direct way", "outcome": "worked", "why": "it did"}], "confidence": 0.8}


r = fill(schema)
if role == "planner":
    r.update(plan([unit("a", shape="find", difficulty="moderate", why="a missed fault costs most"), unit("t", team=True, expected_parts=2, difficulty="moderate", why="two crafts"), unit("b", depends_on=["a", "t"])]))
elif role == "lead":
    r.update(plan([unit("k1"), unit("k2", depends_on=["k1"])]))
elif role in ("plan-critic", "lead-critic"):
    r.update({"verdict": "approve", "issues": []})
elif role in ("solver", "join", "repair"):
    r.update(submission())
elif role in ("critic", "critic2"):
    r.update({"verdict": "unrefuted", "attack_surfaces": [], "objections": [], "checks_run": [{"check": "c", "executed": True, "kind": "ran", "result": "holds"}], "integrity_ok": True, "integrity_violation": ""})
elif role == "debunk":
    r.update({"core_verdict": "core_holds", "core_argument": "it held", "fixable_flaws": [], "material_flaws": [], "checks_run": [], "confidence": 0.8})
elif role == "completeness":
    r.update({"task_satisfied": True, "reasoning": "all there", "new_scopes": []})
elif role == "rethink":
    r.update({"plan_stands": True, "reading": "as expected", "drop": [], "parts": []})
elif role == "seat":
    r.update({"rows": [{"text": f"{label} found {n}", "where": f"file:{n}", "evidence": "line", "kind": "cited"} for n in range(2)], "summary": "s", "not_covered": []})
elif role == "sort":
    r.update({"same": [], "order": re.findall(r"^(F\d+): ", prompt, re.M)})
elif role in ("verify", "look"):
    r.update({"verdicts": [{"id": x, "verdict": "confirmed_by_running", "where": "file", "basis": "ran it", "corrected": ""} for x in re.findall(r"^(F\d+): ", prompt, re.M)]})
elif role in ("synthesizer", "final-synthesizer", "closer"):
    r.update({"headline": "It holds.", "answer": "It holds.", "user_answer": "It holds, and here is why.", "report": "the record", "confidence": "high", "contradictions": [], "human_review_items": [], "report_path": "", "handoff": "what is open"})

log = Path(os.environ["STAND_IN_LOG"])
with log.open("a") as fh:
    fh.write(json.dumps({"label": label, "call": card.get("call"), "launch": card.get("launch"), "model": o.get("--model"), "effort": o.get("--effort")}) + "\n")
if label in os.environ.get("STAND_IN_FAIL", "").split(","):
    out = {"ok": False, "kind": "limit", "error": "You have hit your weekly limit"}
else:
    out = {"ok": True, "result": {**r, "_ck": "x"} if schema else "text", "usage": {"in": 1000, "out": 500}, "model": o.get("--model")}
Path(o["--out"]).write_text(json.dumps(out))
stop = int(os.environ.get("STAND_IN_STOP_AFTER") or 0)
if stop and len(log.read_text().splitlines()) == stop:      # as if the user stopped the run now
    os.kill(os.getppid(), signal.SIGTERM)
    time.sleep(1)
