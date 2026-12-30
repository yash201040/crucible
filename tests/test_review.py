#!/usr/bin/env python3
"""Tests of the review pack (scripts/crucible_review.py) on made-up runs. No model is called and nothing outside a temp
folder is written.   python3 tests/test_review.py"""
import atexit, json, os, shutil, sys, tempfile, unittest
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="crucible-review-test-"))
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
os.environ["CRUCIBLE_REGISTRY"] = str(TMP / "state" / "registry.jsonl")
os.environ["CRUCIBLE_PROPOSALS"] = str(TMP / "state" / "proposals")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import crucible_run as cr          # noqa: E402
import crucible_review as rv       # noqa: E402

# Set on the modules and not only in the environment: when all test files share one process, another file has loaded them
# already, and these tests would write into the real list of runs. Put back afterwards, for the files that follow.
MINE = [(cr, "REGISTRY", TMP / "state" / "registry.jsonl"), (cr, "PROPOSALS", TMP / "state" / "proposals"), (rv, "REVIEWS", TMP / "state" / "reviews"),
        (rv, "engine_version", lambda: "v5.1"), (rv, "EXPECT", TMP / "expectations.json")]
THEIRS = [(m, k, getattr(m, k)) for m, k, _ in MINE]


def put(values):
    for m, k, v in values:
        setattr(m, k, v)


def setUpModule():
    put(MINE)


def tearDownModule():
    put(THEIRS)


put(MINE)          # for the made-up runs below


def obj(i, sev="major", cls=None, blocks=True):
    o = {"id": i, "severity": sev, "blocks_acceptance": blocks, "issue": "x", "evidence": "e", "failing_check": "f"}
    if cls:
        o["class"] = cls
    return o


def make_run(name, engine="v5.1", saved="2026-11-18T10:00:00", register=True, agents=4, session=True):
    rd = TMP / "runs" / name
    td = TMP / "projects" / "proj" / f"sess-{name}" / "subagents" / "workflows" / "wf_x"
    (rd / "board").mkdir(parents=True); td.mkdir(parents=True)
    labels = {"contract:p1": {"acceptance_tests": [{"id": "T1", "test": "run the suite", "threshold": "every mutant the checker writes must be killed"},
                                                    {"id": "T2", "test": "mutants", "threshold": "every mutant M1-M3 is killed"}], "negative_tests": ["a wrong sort fails"]},
              "solver:p1:r1": {"status": "claim", "claim": "c", "assertions": ["a"], "evidence": [{"kind": "executed"}], "contract_disputes": ["none"]},
              "critic:p1:r1": {"verdict": "major_issues", "objections": [obj("o1", cls="behaviour"), obj("o2", cls="test_strength"), obj("o3", "minor", "evidence")]},
              "solver:p1:r2": {"status": "progress", "claim": "", "assertions": [], "evidence": [], "contract_disputes": ["T2 asks for 171 passes; the untouched project gives 170"]},
              "critic:p1:r2": {"verdict": "major_issues", "objections": [obj("o4", cls="behaviour"), obj("o5", cls="out_of_part")]}}
    lines = []
    for n, (label, result) in enumerate(list(labels.items())[:max(agents, 1)] if agents < 5 else labels.items()):
        lines += [json.dumps({"type": "started", "agentId": f"a{n}", "label": label, "phase": "Solve"}), json.dumps({"type": "result", "agentId": f"a{n}", "result": result})]
        (td / f"agent-a{n}.jsonl").write_text("\n".join(json.dumps({"type": "assistant", "timestamp": f"2026-11-18T0{4 + n}:0{k}:00Z", "message": {"id": f"m{n}{k}", "model": "claude-sonnet", "content": [],
                                              "usage": {"input_tokens": 1000, "cache_read_input_tokens": 400000 if label.startswith("solver") else 10, "output_tokens": 500}}}) for k in range(2)) + "\n")
    (td / "journal.jsonl").write_text("\n".join(lines) + "\n")
    res = {"runDir": str(rd), "engineVersion": engine, "depth": "standard", "routing": {"profile": "balanced"}, "budget": {"agents": 40, "estimate": 20, "ceiling": 24, "wrapped": True}, "skipped": ["proof"],
           "plan": {"scopes": [{"id": "p1", "critical": False}, {"id": "proof", "critical": True}]},
           "results": [{"id": "p1", "difficulty": "hard", "final": "flawed", "pairOutcome": "open", "rounds": 2, "route": "sonnet@high",
                        "roundLog": [{"round": 1, "attempt": "main", "blocking": 1}, {"round": 2, "attempt": "main", "blocking": 1}],
                        "boundaryIssues": [{"kind": "missing_input", "other": ["proof"], "detail": "d"}, {"kind": "coupled", "other": ["proof"], "detail": "d2"}], "fanout": None}],
           "synthesis": {"solved": "partly", "confidence": "medium", "contradictions": [1], "human_review_items": [], "success_items": [{"id": "S1", "status": "met"}, {"id": "S2", "status": "open"}]}}
    (rd / "result.json").write_text(json.dumps(res))
    (rd / "run-meta.json").write_text(json.dumps({"transcriptDir": str(td), "savedAt": saved}))
    (rd / "problem.md").write_text(f"problem of {name}\n")
    (rd / "answer.md").write_text("a\n")
    (rd / "board" / "to-proof--from-p1--field.md").write_text("ask")
    (rd / "board" / "to-p1--from-proof--x.md").write_text("ask"); (rd / "board" / "reply--to-p1--from-proof--x.md").write_text("done")
    st = td.parents[2].with_suffix(".jsonl")
    if session:
        u = lambda ts, content, **k: json.dumps({"type": "user", "timestamp": ts, "message": {"role": "user", "content": content}, **k})
        st.write_text("\n".join([
            u("2026-11-18T03:00:00Z", "start the run"),                                    # before the save (local time is later than UTC here or equal)
            u("2026-11-19T08:00:00Z", "the tabs are confusing and I cannot import my tasks"),
            u("2026-11-19T08:01:00Z", [{"type": "tool_result", "content": "x"}]),
            u("2026-11-19T08:02:00Z", "<task-notification>\n<task-id>1</task-id>"),
            u("2026-11-19T08:03:00Z", "This session is being continued from a previous conversation that ran out of context.", isCompactSummary=True),
            u("2026-11-19T08:04:00Z", "hidden", isMeta=True),
            u("2026-11-19T08:05:00Z", "<command-message>search</command-message>\n<command-name>/search</command-name>\n<command-args>find who else built this</command-args>"),
            u("2026-11-19T08:06:00Z", "<command-name>/compact</command-name>\n<command-args></command-args>"),
            u("2026-11-19T08:07:00Z", [{"type": "text", "text": "it never ran end to end before you gave it to me"}]),
            u("2026-11-19T08:08:00Z", "<system-reminder>internal</system-reminder>"),
        ]) + "\n")
    row = {"runDir": str(rd), "kind": "run", "problem": f"problem of {name}", "savedAt": saved, "transcriptDir": str(td), "sessionTranscript": str(st) if session else None, "planOnly": False, "engine": engine, "counts": {"flawed": 1}}
    if register:
        cr.REGISTRY.parent.mkdir(parents=True, exist_ok=True)
        with cr.REGISTRY.open("a") as fh:
            fh.write(json.dumps(row) + "\n")
    return rd, row


OLD, _ = make_run("20261115-old-run-alpha", engine="v5.0", saved="2026-11-15T10:00:00")
NEW, NEWROW = make_run("20261118-new-run-beta", agents=5)
NEW2, _ = make_run("20261119-new-run-gamma", saved="2026-11-19T10:00:00", agents=5)
LOOSE, _ = make_run("20261119-loose-run-delta", register=False)
put(THEIRS)


class Select(unittest.TestCase):
    def test_default_is_every_run_on_the_current_version(self):
        primary, older, text, errors = rv.select()
        self.assertEqual({Path(r["runDir"]).name for r in primary}, {NEW.name, NEW2.name})
        self.assertEqual([Path(r["runDir"]).name for r in older], [OLD.name])
        self.assertIn("current engine version v5.1", text); self.assertFalse(errors)

    def test_no_run_on_the_current_version_falls_back_to_runs_since_the_last_review(self):
        rv.engine_version = lambda: "v9.9"
        try:
            primary, older, text, _ = rv.select()
            self.assertEqual(len(primary), 3); self.assertEqual(older, []); self.assertIn("no run on the current engine version v9.9 yet", text)
        finally:
            rv.engine_version = lambda: "v5.1"

    def test_named_runs_by_folder_by_file_inside_and_by_part_of_the_name(self):
        primary, _, text, errors = rv.select([str(OLD), str(NEW / "answer.md"), "loose-run", str(OLD)])
        self.assertEqual([Path(r["runDir"]).name for r in primary], [OLD.name, NEW.name]); self.assertEqual(len(errors), 1)   # a loose run is not in the registry: name it by path
        primary, _, _, errors = rv.select([str(LOOSE)])
        self.assertEqual(primary[0]["engine"], "v5.1"); self.assertTrue(primary[0]["unregistered"]); self.assertFalse(errors)
        primary, older, _, _ = rv.select([str(NEW)])     # a named run is the registry's own record, and is not listed twice
        self.assertEqual(primary[0].get("sessionTranscript"), NEWROW["sessionTranscript"]); self.assertNotIn(NEW.name, [Path(r["runDir"]).name for r in older])
        primary, _, _, errors = rv.select(["old-run-alpha"])
        self.assertEqual(Path(primary[0]["runDir"]), OLD)

    def test_a_name_that_fits_several_runs_or_none_is_an_error_not_a_guess(self):
        self.assertIn("several", rv.select(["new-run"])[3][0])
        self.assertIn("matches no recorded run", rv.select(["nothing-like-this"])[3][0])
        self.assertIn("no saved crucible run", rv.select([str(TMP)])[3][0])

    def test_versions_order_by_number(self):
        self.assertTrue(rv.ver("v5.1") < rv.ver("v5.1.1") < rv.ver("v5.2") < rv.ver("v5.10")); self.assertEqual(rv.ver(None), (0,))


class AfterRun(unittest.TestCase):
    def test_only_what_the_user_typed_after_the_save(self):
        msgs = rv.after_run_messages(NEWROW["sessionTranscript"], "2026-11-18T10:00:00")
        self.assertEqual([m["text"] for m in msgs], ["the tabs are confusing and I cannot import my tasks", "/search find who else built this", "it never ran end to end before you gave it to me"])

    def test_no_transcript_gives_nothing(self):
        self.assertEqual(rv.after_run_messages(None, ""), []); self.assertEqual(rv.after_run_messages(str(TMP / "nope.jsonl"), ""), [])

    def test_the_conversation_is_found_from_where_the_agent_transcripts_lie(self):
        self.assertEqual(rv.session_transcript({"runDir": str(LOOSE), "sessionTranscript": None}), str(TMP / "projects" / "proj" / f"sess-{LOOSE.name}.jsonl"))

    def test_a_long_tail_is_cut_and_said_so(self):
        msgs = rv.after_run_messages(NEWROW["sessionTranscript"], "2026-11-18T10:00:00", limit=1)
        self.assertEqual(len(msgs), 2); self.assertIn("more messages follow", msgs[1]["text"])


class Digest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = sorted(f.name for f in NEW.rglob("*"))
        cls.d = rv.run_digest(NEW, NEWROW)

    def test_the_run_folder_is_not_changed(self):
        self.assertEqual(sorted(f.name for f in NEW.rglob("*")), self.before)

    def test_findings_by_kind_and_the_two_kinds_that_never_block(self):
        f = self.d["findings"]
        self.assertEqual((f["total"], f["blocking"]), (5, 2)); self.assertEqual(f["by_class"], {"behaviour": 2, "test_strength": 1, "evidence": 1, "out_of_part": 1}); self.assertEqual(f["never_blocking_share"], 0.4)

    def test_open_clause_is_found_and_a_named_list_is_not(self):
        self.assertEqual(list(self.d["open_clauses"]), ["p1"]); self.assertEqual(len(self.d["open_clauses"]["p1"]), 1); self.assertIn("checker writes", self.d["open_clauses"]["p1"][0])

    def test_rounds_that_did_not_shrink_the_open_findings(self):
        self.assertEqual(self.d["loops"]["parts_with_rounds_not_shrinking"], ["p1"])

    def test_first_versions_of_moderate_parts_that_pass_are_counted(self):
        g = lambda n, verdict="minor_issues", status="claim": {"round": 1, "attempt": "main", "blocking": n, "verdict": verdict, "status": status}
        first = lambda *log, end="survived": rv.first_check({"pairOutcome": end, "roundLog": list(log)})
        # accepted as it was, also when only another part can finish it
        self.assertEqual([first(g(0)), first(g(0, "unrefuted")), first(g(0, "minor_issues", "progress"))], [0, 0, 0])
        # sent back: for findings, for a refutation without a usable one, because its own maker called it unfinished, or given up
        self.assertEqual([first(g(2, "major_issues"), g(0)), first(g(3, "unverified"), end="open"), first(g(0, "refuted"), g(0)), first(g(0, "minor_issues", "progress"), g(0)), first(g(0, "minor_issues", "exhausted"), end="exhausted")], [2, 3, 1, 1, 1])
        # says nothing about the maker: an empty hand-in, one too big and handed back, a checker that failed or ran nothing, no work at all, a part its split made impossible
        self.assertEqual([first(g(0, "unverified", "empty"), g(0)), first(g(0, "unverified", "handed_back"), g(0)), first(g(0, "unverified"), end="critic_failed"), first(end="failed"), rv.first_check({}), first(g(0, "unrefuted", "blocked"), end="blocked")], [None] * 6)
        p = lambda first, level="moderate", by="one agent": {"difficulty": level, "made_by": by, "first_check": first}
        share = lambda *ps: rv.metric({"parts": list(ps)}, "loops.moderate_first_ok_share")
        self.assertEqual(share(p(0), p(2), p(1), p(None), p(0, "hard"), p(0, by="team")), 0.33)
        self.assertIsNone(share(p(0, "easy"), p(None))); self.assertIsNone(rv.metric({}, "loops.moderate_first_ok_share"))

    def test_hand_ins_that_dispute_a_test_are_counted(self):
        self.assertEqual((self.d["loops"]["hand_ins_disputing_a_test"], self.d["loops"]["hand_ins"]), (1, 2)); self.assertEqual(rv.metric(self.d, "loops.disputed_test_share"), 0.5)
        self.assertIsNone(rv.metric({}, "loops.disputed_test_share")); self.assertIn("dispute a test of their acceptance list: 1 of 2", rv.digest_md(self.d))

    def test_empty_hand_back_budget_and_essential_part_not_started(self):
        self.assertEqual(self.d["empty_handbacks"], ["solver:p1:r2"]); self.assertEqual(self.d["budget"]["critical_not_started"], ["proof"]); self.assertEqual(self.d["budget"]["used_over_estimate"], 2.0)

    def test_between_parts(self):
        b = self.d["between_parts"]
        self.assertEqual((b["issues_raised"], b["by_pair"], b["requests"], b["requests_unanswered"]), (2, {"p1 -> proof": 2}, 2, ["to-proof--from-p1--field.md"]))

    def test_context_and_answer(self):
        self.assertEqual(self.d["context"]["solvers_over_300k"], 2); self.assertEqual(self.d["answer"]["success_items"], {"met": 1, "open": 1}); self.assertEqual(self.d["finals"], {"flawed": 1})

    def test_time_with_one_agent_and_trials_nobody_had_planned_are_measured(self):
        t = lambda **k: rv.metric({"trials": k}, "trials.unplanned_share")
        self.assertEqual([t(weighted_agents=4.0, expected_agents=3.0), t(weighted_agents=2.0, expected_agents=3.0), t(weighted_agents=2.0, expected_agents=None), t()], [0.25, 0.0, 1.0, None])
        self.assertIsNone(rv.metric({}, "trials.unplanned_share"))
        d = json.loads(json.dumps(self.d)); d["time"]["single_live_share"] = 0.44
        self.assertEqual(rv.metric(d, "time.single_live_share"), 0.44); self.assertIn("with exactly one 0.44", rv.digest_md(d)); self.assertIn("did not count them", rv.digest_md(d))
        d["trials"] = {"count": 8, "hours": 0.5, "usd": 1.2, "weighted_agents": 0.4, "expected_agents": 0.2, "over_expected": 2.0, "mean_live": 1.5, "places": 8, "waited_hours": 0.0}
        self.assertIn("8 session(s) that parts started to try something out", rv.digest_md(d)); self.assertIn("mean 1.5 of 8 places", rv.digest_md(d))

    def test_the_text_form_carries_the_figures(self):
        md = rv.digest_md(self.d)
        for piece in ("used / estimate 2.0", "essential parts never started: ['proof']", "{'p1': 1}", "| p1 | - | one agent | hard |", "not recorded (a run from before v6)"):
            self.assertIn(piece, md)

    def test_a_run_from_before_finding_kinds_says_so(self):
        d = json.loads(json.dumps(self.d)); d["findings"].update({"classified": 0, "by_class": {"unclassified": 5}})
        self.assertIn("predates finding kinds", rv.digest_md(d))


class Expectations(unittest.TestCase):
    def setUp(self):
        rv.EXPECT.write_text(json.dumps({"expectations": [
            {"id": "e-over", "since": "v5.1", "change": "c", "metric": "budget.used_over_estimate", "baseline": 1.63, "op": "<=", "target": 1.25, "status": "open"},
            {"id": "e-crit", "since": "v5.1", "change": "c", "metric": "budget.critical_not_started", "baseline": 2, "op": "==", "target": 0, "status": "open"},
            {"id": "e-later", "since": "v5.2", "change": "c", "metric": "finals.verified_share", "baseline": 0, "op": ">=", "target": 0.5, "status": "open"},
            {"id": "e-closed", "since": "v5.0", "change": "c", "metric": "finals.verified_share", "baseline": 0, "op": ">=", "target": 0.5, "status": "met"}]}))
        self.d = {"name": "r", "engine": "v5.1", "agents": 40, "budget": {"used_over_estimate": 1.1, "critical_not_started": ["proof"]}, "finals": {"verified": 1, "flawed": 1}}

    def test_measured_only_on_runs_of_that_version_or_later_and_of_some_size(self):
        rows = {e["id"]: e for e in rv.check_expectations([self.d, {**self.d, "name": "old", "engine": "v5.0"}, {**self.d, "name": "tiny", "agents": 5}])}
        self.assertEqual(set(rows), {"e-over", "e-crit", "e-later"})
        self.assertEqual([o["run"] for o in rows["e-over"]["observed"]], ["r"]); self.assertEqual(rows["e-over"]["verdict"], "met on every run")
        self.assertEqual(rows["e-crit"]["verdict"], "not met on 1 of 1 run(s)"); self.assertEqual(rows["e-later"]["verdict"], "no run to measure it on yet")
        self.assertIn("| e-crit | v5.1 |", rv.expectations_md(list(rows.values())))

    def test_a_review_records_new_expectations_for_applied_changes_only_and_sets_statuses(self):
        pack = TMP / "pack-x"; pack.mkdir(exist_ok=True)
        (pack / "expectations.json").write_text(json.dumps(rv.check_expectations([self.d])))
        res = {"version": "v5.1.1", "applied": [{"id": "fix-a"}], "expectations": [{"id": "e-over", "status": "met", "reason": "1.1 on one run"}, {"id": "nope", "status": "met"}, {"id": "e-crit", "status": "bogus"}],
               "newExpectations": [{"finding": "fix-a", "change": "c", "metric": "loops.open_clause_parts", "baseline": 6, "op": "==", "target": 0, "why": "w"},
                                   {"finding": "fix-b", "change": "c", "metric": "loops.open_clause_parts", "baseline": 6, "op": "==", "target": 0},
                                   {"finding": "fix-a", "change": "c", "metric": "made.up", "baseline": 1, "op": "<=", "target": 0}]}
        out = rv.record_expectations(res, pack)
        self.assertEqual(out, {"added": ["v5.1.1-fix-a"], "status": ["e-over: met"]})
        data = {e["id"]: e for e in json.loads(rv.EXPECT.read_text())["expectations"]}
        self.assertEqual(data["e-over"]["status"], "met"); self.assertEqual(data["e-over"]["checked"][0]["value"], 1.1); self.assertEqual(data["e-crit"]["status"], "open")
        self.assertEqual((data["v5.1.1-fix-a"]["since"], data["v5.1.1-fix-a"]["status"]), ("v5.1.1", "open"))
        self.assertEqual(rv.record_expectations(res, pack)["added"], [])    # twice is once

    def test_every_number_an_expectation_may_use_is_also_offered_to_the_selector(self):
        src = (cr.REPO / "engine" / "crucible-evolve.js").read_text()
        import re
        listed = set(re.findall(r"'([a-z_]+\.[a-z0-9_]+)'", src[src.index("const METRICS"):src.index("]", src.index("const METRICS"))]))
        self.assertEqual(listed, set(rv.METRICS))
        shipped = json.loads((cr.REPO / "references" / "expectations.json").read_text())["expectations"]
        self.assertTrue(shipped and all(e["metric"] in rv.METRICS and e["op"] in rv.OPS for e in shipped))


class Organisation(unittest.TestCase):
    """A run of v6: a team whose parts are joined, a part worked by blind seats, the office's register and the week."""
    @classmethod
    def setUpClass(cls):
        rd = TMP / "runs" / "20261225-team-run"; td = TMP / "projects" / "proj" / "sess-team" / "subagents" / "workflows" / "wf_t"
        (rd / "org").mkdir(parents=True); td.mkdir(parents=True)
        labels = [("planner", {}), ("lead:t", {}), ("solver:a:r1", {"claim": "c", "evidence": ["e"]}), ("critic:a:r1", {"verdict": "survives", "objections": []}),
                  ("seat:b:r1:1", {"rows": [1]}), ("seat:b:r1:2", {"rows": []}), ("verify:b:r1:1.1", {"verdicts": []}), ("join:b:r1", {"claim": "list", "evidence": ["e"]}), ("critic:b:r1", {"verdict": "major_issues", "objections": [obj("o1", cls="behaviour")]}),
                  ("join:b:r2", {"claim": "", "evidence": [], "assertions": []}), ("join:t:r1", {"claim": "all", "evidence": ["e"]}), ("fetch:d1", {})]
        lines = []
        for n, (label, result) in enumerate(labels):
            lines += [json.dumps({"type": "started", "agentId": f"a{n}", "label": label, "phase": "Pairs"}), json.dumps({"type": "result", "agentId": f"a{n}", "result": result})]
            (td / f"agent-a{n}.jsonl").write_text("\n".join(json.dumps({"type": "assistant", "timestamp": f"2026-12-25T04:{n:02d}:{k}0Z", "message": {"id": f"m{n}{k}", "model": "claude-opus-5-6", "content": [],
                                                  "usage": {"input_tokens": 1000, "cache_read_input_tokens": 350000 if label == "join:t:r1" else 10, "output_tokens": 11000}}}) for k in range(2)) + "\n")
        (td / "journal.jsonl").write_text("\n".join(lines) + "\n")
        P = lambda i, **k: {"id": i, "difficulty": "hard", "final": "verified", "pairOutcome": "survived", "rounds": 1, "roundLog": [{"round": 1, "attempt": "main", "blocking": 0}], "fanout": None, **k}
        (rd / "result.json").write_text(json.dumps({"runDir": str(rd), "engineVersion": "v6.0", "depth": "standard", "budget": {"agents": 12, "estimate": 12, "ceiling": 20}, "skipped": [],
            "plan": {"scopes": [{"id": x} for x in ("t", "a", "b")], "whySplit": "two bodies of knowledge"}, "meter": {"expected": 0.2, "measured": 0.3, "factor": 1.25, "share": 5, "weekUsed": 25},
            "org": {"units": 3, "teams": 1, "tiers": 2, "blindSeats": 2, "maxTiers": 3, "fixes": ["x"], "denied": [{"label": "critic:a:r1", "what": "Read"}],
                    "edits": [{"at": "t", "op": "merge", "id": "c", "why": "one piece of work", "from": ["d"]}, {"at": "top", "op": "add", "id": "e", "why": "missing"}]},
            "results": [P("t", team=True, made={"by": "team", "parts": [], "items": 4, "unaccounted": ["a.2"], "dropped": []}), P("a", parent="t", repairLeft={"repaired": True, "material": [], "all": [], "points": [5, 1]}), P("s", made={"by": "one agent after all"}, repairLeft={"repaired": False, "material": ["m"], "all": ["m"], "points": [3, 3]}),
                        P("b", parent="t", shape="find", made={"by": "seats", "shape": "find", "seats": 2, "back": 2, "rows": 7, "items": 5, "refuted": 2, "unaccounted": [], "dropped": ["R3"]})], "synthesis": {}}))
        (rd / "run-meta.json").write_text(json.dumps({"transcriptDir": str(td), "savedAt": "2026-12-25T11:00:00"}))
        reg = [{"did": "start", "seat": "solver:a:r1"}, {"did": "start", "seat": "critic:a:r1"}, {"did": "note", "from": "a", "to": "b"}, {"did": "end", "seat": "solver:a:r1", "how": "answer"},
               {"did": "refused", "seat": "critic:a:r1", "what": "Read: /r/scopes/b/x is closed to this seat: two parts. Go on without it"}, {"did": "refused", "seat": "critic:a:r1", "what": "Bash: git stash changes the whole working tree at /p, which others read"},
               {"did": "refused", "seat": "critic:a:r1", "what": "AskUserQuestion: nobody here speaks for the run"}]
        (rd / "org" / "register-wf_t-1.jsonl").write_text("\n".join(map(json.dumps, reg[:4])) + "\nnot json\n"); (rd / "org" / "register-wf_t-2.jsonl").write_text("\n".join(map(json.dumps, reg[4:])) + "\n")
        cls.d = rv.run_digest(rd, {}); cls.rd = rd

    def test_the_shape_and_what_changed_in_it(self):
        o = self.d["org"]
        self.assertEqual((o["units"], o["teams"], o["tiers"], o["blind_seats"], o["put_in_order"], o["edits"], o["one_agent_after_all"]), (3, 1, 2, 2, 1, {"merge": 1, "add": 1}, ["s"]))

    def test_items_lost_on_the_way_are_counted(self):
        o = self.d["org"]
        self.assertEqual((o["joins"], o["items_joined"], o["items_unaccounted"], o["items_dropped"], o["found_by_seats"], o["refuted_by_others"]), (2, 9, 1, 1, 7, 2))
        self.assertEqual(rv.metric(self.d, "org.items_unaccounted"), 1)

    def test_small_points_a_repair_mended_are_counted(self):
        self.assertEqual(self.d["repairs"], {"parts": 2, "points_given": 8, "points_left": 4})
        self.assertEqual(rv.metric(self.d, "repairs.points_mended_share"), 0.5)
        self.assertIsNone(rv.metric({}, "repairs.points_mended_share"))

    def test_joiners_and_seats_count_as_makers(self):
        parts = {p["part"]: p for p in rv.cr.build_metrics(self.rd, {"transcriptDir": self.d["transcript_dir"]}, write=False)["efficiency"]["parts"]}
        self.assertEqual((parts["b"]["rounds"], parts["b"]["first_round_ok"], parts["a"]["first_round_ok"], parts["b"]["loop_out_tokens"]), (2, False, True, 22000))
        self.assertEqual(parts["b"]["solver_model"], "opus"); self.assertEqual(self.d["empty_handbacks"], ["join:b:r2"]); self.assertEqual(self.d["context"]["solvers_over_300k"], 1)

    def test_the_week_drawn_expected_and_by_side(self):
        w = self.d["week"]
        self.assertEqual((w["expected"], w["measured"], w["drawn_over_expected"]), (0.2, 0.3, 1.5)); self.assertGreater(w["drawn"], 0)
        self.assertAlmostEqual(sum(w["by_side"].values()), 1, delta=0.03); self.assertEqual(set(w["by_side"]), {"making", "checking", "arranging", "fetching"})
        self.assertEqual(rv.metric(self.d, "week.arranging_share"), w["by_side"]["arranging"])

    def test_the_register_of_the_office(self):
        o = self.d["office"]
        self.assertEqual((o["seats"], o["ended"], o["refused"], o["notes_by_pair"]), (2, {"answer": 1}, 3, {"a -> b": 1}))
        self.assertEqual(o["refused_by"], {"a closed file": 1, "changes the whole working tree": 1, "a tool no seat may use": 1}); self.assertEqual(rv.metric(self.d, "office.refused_per_seat"), 1.5)

    def test_every_phrase_a_refusal_is_known_by_is_one_the_office_uses(self):
        words = (Path(rv.__file__).resolve().parent.parent / "hooks" / "register.js").read_text()
        self.assertEqual([w for _, w in rv.REFUSALS if w not in words], [])

    def test_the_text_form(self):
        md = rv.digest_md(self.d)
        for piece in ("3 units, of which 1 team(s), on 2 level(s) of at most 3", "1 unaccounted for", "drawn / expected 1.5", "| b | t | seats, find | hard |", "actions refused 3"):
            self.assertIn(piece, md)


class Probes(unittest.TestCase):
    def test_verdict_compares_case_by_case_where_both_sides_were_judged(self):
        R = lambda case, engine, right, ok=True, route="sonnet@high": {"case": case, "engine": engine, "route": route, "ok": ok, "score": {"right": right}}
        v = rv.probe_verdict([R("a", "old", True), R("a", "new", False), R("b", "old", False), R("b", "new", True), R("c", "old", True), R("c", "new", True),
                              R("d", "old", False), R("d", "new", False), R("e", "old", True), R("e", "new", True, ok=False), R("a", "old", True, route="opus@high"), R("a", "new", True, route="opus@high")], "new", "old")
        self.assertEqual(v["regressed"], [{"case": "a", "route": "sonnet@high"}]); self.assertEqual(v["improved"], [{"case": "b", "route": "sonnet@high"}])
        self.assertEqual(v["same_right"], 2); self.assertEqual(v["same_wrong"], [{"case": "d", "route": "sonnet@high"}]); self.assertEqual(v["not_judged"][0]["case"], "e")

    def test_the_pattern_for_an_open_set_is_the_engines_own(self):
        import re
        js = re.search(r"const OPEN_SET = /(.+)/i\n", (cr.REPO / "engine" / "crucible-engine.js").read_text()).group(1)
        self.assertEqual(js, rv.OPEN_SET.pattern)


class Pack(unittest.TestCase):
    def test_the_pack_for_the_named_run(self):
        import contextlib, io
        fb = TMP / "fb.md"; fb.write_text("the last run never assembled the parts\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(rv.review_pack([str(NEW)], str(fb)), 0)
        info = json.loads(buf.getvalue())
        pack = Path(info["pack"])
        self.assertEqual([p["name"] for p in info["primary"]], [NEW.name]); self.assertEqual(sorted(info["older"]), sorted([str(OLD), str(NEW2)]))
        for f in ("history.md", "pack.json", "expectations.md", "run-audit.md", "user-feedback.md", f"runs/{NEW.name}/digest.md", f"runs/{NEW.name}/digest.json", f"runs/{NEW.name}/after-run.md"):
            self.assertTrue((pack / f).exists(), f)
        self.assertIn("never assembled the parts", (pack / "user-feedback.md").read_text()); self.assertIn("the tabs are confusing", (pack / f"runs/{NEW.name}/after-run.md").read_text())
        self.assertIn("the 1 run(s) the user named", (pack / "history.md").read_text()); self.assertFalse(info["nothingToReview"])
        self.assertTrue(pack.is_relative_to(TMP / "state" / "reviews"))

    def test_only_the_most_recent_runs_are_marked_for_a_full_audit(self):
        import contextlib, io
        buf, keep = io.StringIO(), rv.AUDIT_MAX_RUNS
        rv.AUDIT_MAX_RUNS = 1
        try:
            with contextlib.redirect_stdout(buf):
                rv.review_pack([str(NEW2), str(NEW)])
        finally:
            rv.AUDIT_MAX_RUNS = keep
        info = json.loads(buf.getvalue())
        self.assertEqual([(p["name"], p["audit"]) for p in info["primary"]], [(NEW.name, False), (NEW2.name, True)])
        self.assertIn("not audited in full", (Path(info["pack"]) / "history.md").read_text())

    def test_a_wrong_name_stops_before_a_pack_is_built(self):
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(rv.review_pack(["nothing-like-this"]), 1)
        self.assertIn("matches no recorded run", json.loads(buf.getvalue())["error"])


class OwnerFile(unittest.TestCase):
    """expectation.md is the owner's: a review's commit that changes it is undone, the owner's own change is left alone."""
    def setUp(self):
        import subprocess
        self.repo = Path(tempfile.mkdtemp(prefix="crucible-owner-test-")); self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        self.git = lambda *a: subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], capture_output=True, text=True)
        self.git("init", "-q")
        (self.repo / "expectation.md").write_text("only the owner edits this\n"); (self.repo / "code.txt").write_text("a\n")
        self.git("add", "-A"); self.git("commit", "-qm", "start")
        self.base = self.git("rev-parse", "HEAD").stdout.strip()
        self.pack = self.repo / "pack"; self.pack.mkdir(); (self.pack / "pack.json").write_text(json.dumps({"repoHead": self.base}))
        (self.repo / ".git" / "info" / "exclude").write_text("pack/\n")
        self.old = (cr.REPO, os.environ.get("GIT_AUTHOR_NAME"))
        cr.REPO = self.repo
        for k, v in (("GIT_AUTHOR_NAME", "t"), ("GIT_AUTHOR_EMAIL", "t@example.invalid"), ("GIT_COMMITTER_NAME", "t"), ("GIT_COMMITTER_EMAIL", "t@example.invalid")):
            os.environ[k] = v

    def tearDown(self):
        cr.REPO = self.old[0]
        for k in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
            os.environ.pop(k, None)

    def commit(self, msg, text=None, code=None):
        if text is not None:
            (self.repo / "expectation.md").write_text(text)
        if code is not None:
            (self.repo / "code.txt").write_text(code)
        self.git("add", "-A"); self.git("commit", "-qm", msg)

    def test_a_review_that_left_the_file_alone_reports_nothing(self):
        self.commit("crucible evolve(periodic): a fix", code="b\n")
        self.assertEqual(rv.guard_owner_file(self.pack), {})

    def test_a_review_commit_that_changed_it_is_undone_for_that_file_only(self):
        self.commit("crucible evolve(periodic): a fix", text="an agent rewrote this\n", code="b\n")
        g = rv.guard_owner_file(self.pack)
        self.assertEqual(len(g["changed_by_review"]), 1)
        self.assertTrue(g["restored"])
        self.assertEqual((self.repo / "expectation.md").read_text(), "only the owner edits this\n")
        self.assertEqual((self.repo / "code.txt").read_text(), "b\n")
        self.assertEqual(self.git("status", "--porcelain").stdout.strip(), "")

    def test_the_owners_own_change_is_never_put_back(self):
        self.commit("my own edit", text="the owner changed a line\n")
        self.assertEqual(rv.guard_owner_file(self.pack), {})
        self.commit("crucible evolve(periodic): a fix", text="an agent rewrote this\n")
        g = rv.guard_owner_file(self.pack)
        self.assertFalse(g["restored"])
        self.assertEqual((self.repo / "expectation.md").read_text(), "an agent rewrote this\n")


class HostMeasures(unittest.TestCase):
    """What a run's records say about the host settings: model calls, cache rebuilds, the cap on agents at once."""
    def transcript(self, entries):
        f = TMP / f"agent-host-{len(list(TMP.glob('agent-host-*')))}.jsonl"
        f.write_text("\n".join(json.dumps(e) for e in entries) + "\n")
        return f

    def call(self, ts, mid, read=0, write=0, tools=(), **more):
        return {"type": "assistant", "timestamp": ts, **more,
                "message": {"id": mid, "model": more.pop("model", "claude-sonnet-5-5") if "model" in more else "claude-sonnet-5-5",
                            "usage": {"input_tokens": 10, "cache_read_input_tokens": read, "cache_creation_input_tokens": write, "output_tokens": 50,
                                      "cache_creation": {"ephemeral_1h_input_tokens": write if more.get("_1h") else 0}},
                            "content": [{"type": "tool_use", "name": n, "input": {}} for n in tools]}}

    def inner(self, ts, name):      # a tool call made from inside a script: no model behind it
        return {"type": "assistant", "timestamp": ts, "isVirtual": True,
                "message": {"id": f"virtual-{ts}-{name}", "model": "<synthetic>", "usage": {"input_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0},
                            "content": [{"type": "tool_use", "name": name, "input": {}}]}}

    def test_tool_calls_made_inside_a_script_are_not_model_calls(self):
        st = cr._agent_stats(self.transcript([
            self.call("2026-11-20T10:00:00Z", "m1", write=30000, tools=["REPL"]),
            self.inner("2026-11-20T10:00:01Z", "Read"), self.inner("2026-11-20T10:00:02Z", "Edit"), self.inner("2026-11-20T10:00:03Z", "Bash"),
            self.call("2026-11-20T10:00:10Z", "m2", read=30000, write=900, tools=["StructuredOutput"])]))
        self.assertEqual(st["turns"], 2)
        self.assertEqual(st["tool_calls"], 5)
        self.assertEqual(st["script_calls"], 1)
        self.assertEqual(st["cache_write"], 30900)

    def test_a_run_whose_agents_ran_scripts_had_code_mode_whatever_was_said_at_launch(self):
        for name, said, scripts, want in (("said-no", False, 2, True), ("said-nothing", None, 1, True), ("without", False, 0, False), ("unknown", None, 0, None)):
            d = TMP / f"code-mode-{name}"; d.mkdir()
            (d / "result.json").write_text(json.dumps({"codeMode": said}))
            row = {"agentId": "a", "label": "solver:s1:r1", "role": "solver", "model": "claude-sonnet-5-5", "first": "2026-12-25T10:00:00Z", "last": "2026-12-25T10:01:00Z",
                   "turns": 3, "tool_calls": 4, "script_calls": scripts, "output": 10}
            steps = cr.build_efficiency(d, [row], {}, write=False)["steps"]
            self.assertEqual((steps["code_mode"], steps["agents_using_scripts"]), (want, 1 if scripts else 0), name)

    def test_the_time_with_exactly_one_agent_at_work_is_told_apart_from_that_with_two(self):
        d = TMP / "alone"; d.mkdir()
        (d / "result.json").write_text("{}")
        row = lambda n, a, b: {"agentId": n, "label": f"solver:{n}:r1", "role": "solver", "model": "claude-sonnet-5-5", "first": f"2026-12-25T10:{a:02d}:00Z", "last": f"2026-12-25T10:{b:02d}:00Z", "turns": 3, "tool_calls": 4, "output": 10}
        e = cr.build_efficiency(d, [row("a", 0, 6), row("b", 3, 10), row("c", 4, 5)], {}, write=False)      # one for 7 minutes, two for 2, three for 1
        self.assertEqual((e["single_live_share"], e["low_live_share"], e["peak_live"]), (0.7, 0.9, 3))

    def test_a_cache_rebuild_is_a_call_after_a_long_silence_that_writes_its_context_again(self):
        st = cr._agent_stats(self.transcript([
            self.call("2026-11-20T10:00:00Z", "m1", write=40000, tools=["Bash"]),
            self.call("2026-11-20T10:12:00Z", "m2", write=41000, tools=["Bash"]),            # twelve minutes later: the cache had expired
            self.call("2026-11-20T10:12:20Z", "m3", read=41000, write=600, tools=["Bash"]),  # twenty seconds later: read
            self.call("2026-11-20T10:30:00Z", "m4", read=41600, write=700)]))                # long silence but the cache held: no rebuild
        self.assertEqual((st["rebuilds"], st["rebuild_tokens"]), (1, 41000))

    def test_an_agent_whose_memory_the_host_cut_short_is_counted(self):
        st = cr._agent_stats(self.transcript([
            self.call("2026-12-20T10:00:00Z", "m1", read=360000, write=7000), {"type": "system", "subtype": "compact_boundary", "timestamp": "2026-12-20T10:01:00Z"},
            self.call("2026-12-20T10:02:00Z", "m2", write=40000)]))
        self.assertEqual((st["compacted"], st["turns"], st["ctx_peak"]), (1, 2, 367010))

    def test_one_hour_writes_are_told_apart(self):
        st = cr._agent_stats(self.transcript([self.call("2026-11-20T10:00:00Z", "m1", write=30000, _1h=True)]))
        self.assertEqual(st["cache_write_1h"], 30000)

    def test_host_facts_come_from_the_session_and_advice_only_where_a_setting_is_missing(self):
        keep = {k: os.environ.get(k) for k in ("CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS", "CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL", "CLAUDE_CODE_ENTRYPOINT")}
        try:
            os.environ.update({"CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS": "12", "CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL": "1h", "CLAUDE_CODE_ENTRYPOINT": "cli"})
            h = cr.host_info()
            self.assertEqual((h["max_live"], h["max_live_set"], h["cache_ttl"], h["usage_limit_wait"], h["advice"]), (12, True, "1h", True, []))
            os.environ["CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL"] = "5m"; os.environ["CLAUDE_CODE_ENTRYPOINT"] = "some-app"
            h = cr.host_info()
            self.assertEqual((h["cache_ttl"], h["usage_limit_wait"], len(h["advice"])), ("5m", False, 1))
            self.assertIn("CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL=1h", h["advice"][0])
        finally:
            for k, v in keep.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def test_a_newer_installed_host_than_the_bundle_is_said_plainly(self):
        self.assertTrue(rv._ver_tuple("2.1.329") > rv._ver_tuple("2.1.328") and rv._ver_tuple("2.1.100") > rv._ver_tuple("2.1.99"))
        self.assertIn("has moved on", rv.host_md({"pinned": "2.1.328", "installed": "2.1.340", "moved": True}))
        self.assertNotIn("has moved on", rv.host_md({"pinned": "2.1.328", "installed": "2.1.328", "moved": False}))


class TheFileItself(unittest.TestCase):
    def test_it_says_who_edits_it_and_names_nothing_of_one_machine(self):
        f = Path(__file__).resolve().parent.parent / "expectation.md"
        s = f.read_text()
        self.assertTrue(s.split("\n")[2].startswith("Only I, the owner of this repository, edit this file."))
        self.assertNotIn("/Users/", s)
        for i in ["U1", "U10", "R1", "R12", "I1", "I6", "I7", "L1", "L4"]:
            self.assertIn(f"**{i}.", s)


if __name__ == "__main__":
    unittest.main(verbosity=1)
