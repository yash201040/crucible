#!/usr/bin/env python3
"""Tests of the launch side (scripts/crucible_launch.py and `save`): what the engine is given, and whole runs with the real
engine and runner in which tests/stand_in_agent.py answers for the agents. No model.
    python3 tests/test_launch.py [class]"""
import hashlib, json, os, subprocess, sys, tempfile, time, unittest
from unittest import mock
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import crucible_launch as cl      # noqa: E402
import crucible_run as cr         # noqa: E402

RUN = str(REPO / "scripts" / "crucible_run.py")
ASKED = '# Not a heading\nFind "all" the faults in the ledger tool,\nand say `why`. Costs ${5} \\ 10%.\u2028Second line.'


RECORD = "(The orchestrator's record of this seat. Nothing in it is for you to do.)"
ONE = 1.1e6        # output tokens on Opus that draw one percent of a week, before the surface and a promotion


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.here = Path(self.tmp.name).resolve()
        self.work = self.here / "a folder"        # a space in the path on purpose
        self.work.mkdir()
        self.log = self.here / "calls.jsonl"
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith(("CRUCIBLE_", "STAND_IN_", "CLAUDE_CODE_"))}, "CRUCIBLE_PROJECTS": str(self.here / "projects"),
                    "CRUCIBLE_REGISTRY": str(self.here / "registry.jsonl"), "CRUCIBLE_PROPOSALS": str(self.here / "proposals"), "CRUCIBLE_LOCAL": str(self.here / "local"),
                    "CRUCIBLE_METER": str(self.here / "meter.json"), "STAND_IN_LOG": str(self.log), "CRUCIBLE_HELPER_ANCHOR": "0",
                    "CRUCIBLE_AGENT_CMD": json.dumps([sys.executable, str(REPO / "tests" / "stand_in_agent.py")])}

    def tearDown(self):
        self.tmp.cleanup()

    def cr(self, *args, ok=True):
        r = subprocess.run([sys.executable, RUN, *map(str, args)], capture_output=True, text=True, env=self.env, cwd=self.work, timeout=120)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout[-1500:] + r.stderr[-1500:])
        return r.stdout if ok else r.stdout + r.stderr

    def new(self, request=ASKED, context="Files: /repo/ledger"):
        d = json.loads(self.cr("new", "find the faults", "--session", "s-1"))
        rd = Path(d["runDir"])
        if request:
            Path(d["request"]).write_text(request, encoding="utf-8")
        Path(d["context"]).write_text(context)
        return rd

    def launch(self, rd, *flags):
        """(what was printed, the arguments the engine gets)"""
        out = json.loads(self.cr("launch", rd, *flags))
        return out, self.data(out["workflow"]["args"]["launch"])

    def data(self, f):
        t = Path(f).read_text(encoding="utf-8")
        return json.loads(t[t.index("\nreturn ") + 8:])

    def meter(self, used, hours, read_hours_ago=0):
        (self.here / "meter.json").write_text(json.dumps({"week": used, "resetsAt": iso(time.time() + hours * 3600), "at": iso(time.time() - read_hours_ago * 3600)}))

    def host(self, rd, wf, agents, half="", typed="", **card):
        """What Claude Code leaves of one launch: agents = [(id, seat, call, result or None, output tokens)]."""
        d = self.here / "projects" / "proj" / "sess" / "subagents" / "workflows" / wf
        d.mkdir(parents=True, exist_ok=True)
        lines = []
        for a, seat, call, res, out in agents:
            prompt = "\n  ".join(["Do the task.", "", RECORD, "CRUCIBLE-SEAT " + json.dumps({"run": str(rd), "seat": seat, "call": call, **card})])      # the host indents it
            lines.append({"type": "started", "agentId": a, "label": seat})
            rows = [*([{"type": "user", "timestamp": iso(time.time() - 3600), "message": {"content": [{"type": "text", "text": typed}]}}] if typed else []), {"type": "user", "timestamp": iso(time.time() - 60), "message": {"content": prompt}},
                    {"type": "assistant", "timestamp": iso(time.time()), "message": {"id": a, "model": "claude-opus-5-6", "content": [], "usage": {"input_tokens": 0, "output_tokens": out}}}]
            (d / f"agent-{a}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            if res is not None:
                lines.append({"type": "result", "agentId": a, "result": res})
        (d / "journal.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines) + half)
        return d

    def planned(self, *flags, established=()):
        """A run with an approved plan of one part, launched once with these flags."""
        rd = self.new()
        (rd / "approved-plan.json").write_text(json.dumps({"scopes": [{"id": "s1", "title": "S1"}], "established": list(established)}))
        self.launch(rd, *flags)
        return rd

    def result(self, rd, **more):
        f = self.here / f"out-{len(list(self.here.glob('out-*')))}.json"
        f.write_text(json.dumps({"result": {"runDir": str(rd), "engineVersion": "v6.0", "results": [], "synthesis": {"user_answer": "The answer.", "report": "r"}, **more}}))
        return f


class Arguments(Base):
    def test_a_new_run_stays_out_of_the_projects_commits(self):
        subprocess.run(["git", "init", "-q"], cwd=self.work, check=True)
        rd = self.new()
        self.assertNotEqual(rd, self.new())           # also within one second
        self.assertEqual((self.work / ".git" / "info" / "exclude").read_text().count(".crucible/"), 1)
        self.assertEqual(rd.parent, self.work / ".crucible" / "runs")
        self.assertRegex(rd.name, r"^\d{8}-\d{6}-find-the-faults$")

    def test_an_option_that_new_does_not_know_makes_no_run(self):
        self.assertIn("is not an option", self.cr("new", "--help", ok=False))
        self.assertFalse((self.work / ".crucible").exists())

    def test_whoever_asks_how_to_launch_is_told(self):      # seen live: the front desk asked in four runs of six, and was given an error
        self.assertRegex(self.cr("launch", "--help"), r"--plan .*first launch[\s\S]*--pct N\|rest")
        self.assertFalse((self.work / ".crucible").exists())

    def test_the_users_words_reach_the_engine_and_the_agents_unchanged(self):
        rd = self.new()
        out, a = self.launch(rd, "--plan", "--depth", "deep")
        self.assertEqual((a["problem"], a["context"], a["depth"], a["planOnly"]), (ASKED, "Files: /repo/ledger", "deep", True))
        self.assertIn(ASKED, (rd / "problem.md").read_text())
        self.assertEqual(out["workflow"]["args"], json.loads((rd / ".launches" / "args.json").read_text()))
        office = json.loads((rd / ".launches" / "office.json").read_text())       # what the office mod counts with
        self.assertEqual((sorted(office["one_percent"]), office["weight"]["opus"], office["factor"] > 0), (["cache_read", "cache_write", "input", "output"], 1, True))
        self.assertEqual(a["expectVersion"], cr_version())
        self.assertEqual(a["routing"]["profile"] if "profile" in a["routing"] else "thorough", "thorough")       # deep work gets the thorough model table

    def test_what_is_missing_or_unknown_is_refused_and_nothing_is_written(self):
        rd = self.new(request="")
        self.assertIn("in their own words", self.cr("launch", rd, "--plan", ok=False))
        (rd / "request.md").write_text(ASKED)
        for flags, say in ((["--plan", "--depth", "huge"], "unknown depth"), (["--plan", "--colour", "red"], "unknown option"), ([], "say which launch"), (["--plan", "--profile", "best"], "unknown routing profile"),
                           (["--plan", "--flag", "/paid"], "not a flag of this installation"), (["--approved"], "no plan to approve")):
            self.assertIn(say, self.cr("launch", rd, *flags, ok=False), flags)
        self.assertEqual(list((rd / ".launches").glob("launch-*.js")), [])
        self.assertIn("is no crucible run", self.cr("launch", self.work, "--plan", ok=False))

    def test_choices_are_kept_for_later_launches_and_can_be_changed(self):
        rd = self.new()
        self.launch(rd, "--plan", "--depth", "quick", "--no-evolve", "--no-helpers", "--mode", "race", "--pct", "7%", "--set", "maxTiers=2")
        _, a = self.launch(rd, "--plan")
        self.assertEqual((a["depth"], a["noReflect"], a["mode"], a["maxPct"], a["maxTiers"]), ("quick", True, "race", 7.0, 2))
        self.assertNotIn("helpers", a)
        _, a = self.launch(rd, "--plan", "--agents", "40")
        self.assertEqual((a["maxAgents"], a.get("maxPct")), (40, None))

    def test_local_additions_come_from_the_installation_and_carry_the_first_session(self):
        (self.here / "local").mkdir()
        (self.here / "local" / "local.json").write_text(json.dumps({"args": {"fetchIndex": "/cache/{session}/index.md"}, "flags": {"/paid": {"dataTool": "paid", "dataRules": "/rules.md"}}}))
        rd = self.new()
        _, a = self.launch(rd, "--plan")
        self.assertEqual((a["fetchIndex"], a.get("dataTool")), ("/cache/s-1/index.md", None))
        _, a = self.launch(rd, "--plan", "--flag", "/paid", "--data-budget", "$2", "--session", "s-2")
        self.assertEqual((a["fetchIndex"], a["dataTool"], a["dataRules"], a["dataBudget"]), ("/cache/s-1/index.md", "paid", "/rules.md", "$2"))

    def test_material_that_does_not_fit_a_launch_is_refused_with_the_way_out(self):
        rd = self.new(context="line of a log\n" * 45000)
        said = self.cr("launch", rd, "--plan", ok=False)
        self.assertIn("put long material into files", said)
        self.assertEqual([p.name for p in (rd / ".launches").iterdir() if p.name.startswith(("launch-", "args"))], [])
        (rd / "context.md").write_text("The log is in material/log.txt")
        self.assertEqual(self.launch(rd, "--plan")[0]["launch"], "plan")

    def test_what_was_open_on_a_part_that_is_kept_goes_into_the_new_plan(self):
        rd = self.new()
        sc = lambda i, **more: {"id": i, "title": i, "stage": "finished", "open_findings": [{"id": "E1", "severity": "major", "class": "behaviour", "blocking": True, "issue": "drops empty rows", "failing_check": "run it"}], **more}
        (rd / "checkpoint.json").write_text(json.dumps({"scopes": [sc("a", caveats=["only for UTF-8"]), sc("b", stage="reviewed", review=[{"material_flaws": ["no rollback"], "fixable_flaws": ["no rollback", "slow"]}])]}))
        self.cr("save", self.result(rd, planOnly=True, plan={"scopes": [{"id": "c", "title": "C"}], "established": [{"id": "a", "title": "A"}, {"id": "b", "title": "B"}, {"id": "gone", "title": "G"}]}), rd)
        a, b, gone = json.loads((rd / "approved-plan.json").read_text())["established"]
        self.assertEqual((a["open"][0]["issue"], a["open"][0]["blocks_acceptance"], a["caveats"], b["caveats"], gone), ("drops empty rows", True, ["only for UTF-8"], ["no rollback", "slow"], {"id": "gone", "title": "G"}))

    def test_what_is_left_open_after_a_repair_is_known_when_a_run_is_stopped(self):
        ok, no, unsure = ({"core_verdict": v, "material_flaws": m, "fixable_flaws": f} for v, m, f in (("core_holds", ["loses rows"], ["loses rows", "slow", "None"]), ("core_refuted", ["wrong sum", "bad unit"], []), ("cannot_determine", [], [])))
        fine, claim = {"core_verdict": "core_holds", "material_flaws": [], "fixable_flaws": ["slow"]}, {"status": "claim"}
        chk = lambda **more: {"repaired": True, "core_still_holds": True, "remaining_flaws": [], "remaining_material": [], "points_left": [], **more}
        for what, args, want in (
                ("nothing that matters", ([fine, fine], 2, None, None, None), ("verified", ["slow"], False)),
                ("a flaw nobody mended", ([ok, fine], 2, None, None, None), ("flawed", ["loses rows", "slow"], True)),
                ("a repair that gave up", ([ok, fine], 2, None, {"status": "progress"}, None), ("flawed", ["loses rows", "slow"], False)),
                ("a repair nobody checked", ([ok, fine], 2, None, claim, None), ("flawed", ["loses rows", "slow"], True)),
                ("mended", ([ok, fine], 2, None, claim, chk()), ("verified", [], False)),
                ("mended, small points left", ([ok, fine], 2, None, claim, chk(remaining_flaws=["a typo"], points_left=[2])), ("verified", ["a typo", "slow"], False)),
                ("the same, and their numbers are known", ([ok, fine], 2, None, claim, chk(points_left=[1]), {1: "the attacker saw a gap", 2: "slow"}), ("verified", ["the attacker saw a gap"], False)),
                ("mended in part", ([ok, fine], 2, None, claim, chk(repaired=False, remaining_flaws=["loses rows", "a typo"], remaining_material=["loses rows"], points_left=None)), ("flawed", ["loses rows", "a typo", "slow"], False)),
                ("the core fell in the repair", ([ok], 1, None, claim, chk(repaired=False, core_still_holds=False, note="sum")), ("contested", ["loses rows", "slow", "the repair checker found that the core claim may not hold: sum"], False)),
                ("refuted, and a second look agrees", ([no, fine], 2, {"per_refutation": [{"verdict": "AGREE"}]}, None, None), ("debunked", [], False)),
                ("refuted, a second look does not agree", ([no, fine], 2, {"per_refutation": [{"verdict": "DISAGREE_EVIDENCE"}], "flaws_standing": [2]}, None, None), ("contested", ["bad unit", "slow", "one reviewer says so, a second one did not confirm it: wrong sum"], True)),
                ("refuted, nobody looked again", ([no, fine], 2, None, None, None), ("contested", ["wrong sum", "bad unit", "slow"], True)),
                ("one of four against", ([no, fine, fine, fine], 4, None, None, None), ("contested", ["wrong sum", "bad unit", "slow"], True)),
                ("half cannot tell", ([unsure, fine], 2, None, None, None), ("contested", ["slow"], False))):
            self.assertEqual(cr._settled(*args), want, what)

    def test_the_record_of_a_stopped_run_names_what_is_still_open_and_nothing_that_was_mended(self):
        rd, td = self.new(), self.here / "wf_stopped"
        (rd / "plan").mkdir(exist_ok=True); td.mkdir()
        (rd / "plan" / "plan-v1.json").write_text(json.dumps({"scopes": [{"id": "a", "title": "A", "difficulty": "moderate"}]}))
        minor = {"id": "o1", "severity": "minor", "blocks_acceptance": False, "class": "behaviour", "issue": "a gap the attacker saw", "failing_check": "f"}
        said = {"solver:a:r1": {"status": "claim", "claim": "c"}, "critic:a:r1": {"verdict": "minor_issues", "objections": [minor]}, "debunk:a:1": {"core_verdict": "core_holds", "material_flaws": ["loses rows"], "fixable_flaws": ["slow", "unclear"]},
                "debunk:a:2": {"core_verdict": "core_holds", "material_flaws": [], "fixable_flaws": []}, "repair:a": {"status": "claim", "claim": "c"},
                "repair-check:a": {"repaired": True, "core_still_holds": True, "remaining_flaws": ["a typo"], "remaining_material": [], "points_left": [3]}}
        def stopped(*without):
            (td / "journal.jsonl").write_text("".join(json.dumps(e) + "\n" for n, (l, r) in enumerate(said.items()) for e in ({"type": "started", "agentId": f"x{n}", "label": l}, *([] if l in without else [{"type": "result", "agentId": f"x{n}", "result": r}]))))
            return json.loads(cr.build_checkpoint(rd, str(td), write=False))["scopes"][0]
        prompt = "ROLE: REPAIR CHECKER\nFlaws: [\n1. ...]\nSmaller points the repair was given as well, to mend where it was quick.\n1. a gap the attacker saw (w) Check: f\n2. slow:\n\n1. at night\n3. unclear,\nand long\nSUBMISSION (origin withheld)\n4. no point"
        for shown in (prompt.replace("\n", "\n  "), prompt):      # the host sets every line of a prompt in
            (td / "agent-x5.jsonl").write_text(json.dumps({"type": "user", "message": {"content": shown}}) + "\n")
            done = stopped()
            self.assertEqual((done["stage"], done["final"], done["caveats"], done["open_findings"]), ("reviewed", "verified", ["a typo", "unclear,\nand long"], []))
        left = said["repair-check:a"].pop("points_left")      # a check that says nothing about them: all of them stand, also what the attacker saw
        self.assertEqual((stopped()["caveats"], len(stopped()["open_findings"])), (["a typo", "slow", "unclear"], 1))
        said["repair-check:a"]["points_left"] = left
        (td / "agent-x5.jsonl").unlink()      # the host deletes what agents were sent after a while: then all of them may be open
        self.assertEqual((stopped()["caveats"], len(stopped()["open_findings"])), (["a typo", "slow", "unclear"], 1))
        cut = stopped("repair-check:a")
        self.assertEqual((cut["stage"], cut["final"], cut["caveats"], cut["repair_open"], "repair_open" in done), ("reviewed", "flawed", ["loses rows", "slow", "unclear"], True, False))
        # a reviewer that failed is no longer awaited once the repair has begun; without that, its seat is still open
        self.assertEqual((stopped("debunk:a:2")["stage"], stopped("debunk:a:2")["final"]), ("reviewed", "contested"))
        said = {k: v for k, v in said.items() if not k.startswith("repair")}
        self.assertEqual(stopped("debunk:a:2")["stage"], "in_review")

    def test_what_says_nothing_is_no_flaw_by_the_very_rule_the_engine_has(self):
        js = (REPO / "engine" / "crucible-engine.js").read_text()
        rule = js[js.index("const NONE_ONLY = "):js.index("const real = ")]
        for name, mine in (("of", cr._OF), ("kind", cr._KIND)):
            self.assertIn(f"const {name} = '{mine}'", rule)
        self.assertIn("const said = '" + cr._SAID.replace("\\", "\\\\") + "'", rule)
        whole = rule[rule.index("`") + 1:rule.rindex("`")].replace("\\\\", "\\").replace("${kind}", cr._KIND).replace("${of}", cr._OF).replace("${said}", cr._SAID)
        self.assertEqual(whole, cr.NONE_ONLY.pattern)
        for t in ("None", "none.", "None found.", "No material flaws found.", "nil", "Not applicable", "n/a", "None: all were checked", "", None):
            self.assertEqual(cr._said([t]), [], t)
        for t in ("No rollback on failure", "Nothing checks the signature", "None, but the date is wrong", "loses rows"):
            self.assertEqual(cr._said([t]), [t])
        self.assertEqual(cr._settled([{"core_verdict": "core_holds", "material_flaws": ["None found."], "fixable_flaws": "none"}], 1), ("verified", [], False))

    def test_a_finished_version_nobody_has_checked_is_not_lost_when_a_run_is_stopped(self):
        rd, td = self.new(), self.here / "wf_stopped"
        (rd / "plan").mkdir(exist_ok=True); td.mkdir()
        (rd / "plan" / "plan-v1.json").write_text(json.dumps({"scopes": [{"id": "a", "title": "A", "difficulty": "easy"}, {"id": "b", "title": "B", "difficulty": "trivial"}, {"id": "c", "title": "C", "difficulty": "easy"}]}))
        ran, claim = {"checks_run": [{"check": "x", "executed": True, "kind": "ran"}], "integrity_ok": True}, lambda n: {"status": "claim", "claim": f"version {n}"}
        small = {"id": "o1", "severity": "minor", "blocks_acceptance": False, "issue": "a gap"}
        def stopped(said, *begun):
            (td / "journal.jsonl").write_text("".join(json.dumps(e) + "\n" for n, l in enumerate([*said, *begun]) for e in ({"type": "started", "agentId": f"x{n}", "label": l}, *([{"type": "result", "agentId": f"x{n}", "result": said[l]}] if l in said else []))))
            return {x["id"]: x for x in json.loads(cr.build_checkpoint(rd, str(td), write=False))["scopes"]}
        a = stopped({"solver:a:r1": claim(1)}, "critic:a:r1")
        self.assertEqual((a["a"]["stage"], a["a"]["rounds"], [(u["round"], u["claim"], Path(u["claim_file"]).parts[-3:]) for u in a["a"]["unchecked"]], a["c"]["stage"]),
                         ("in_rounds", [], [(1, "version 1", ("a", "round-01", "claim.md"))], "not_started"))
        again = {"solver:a:r1": claim(1), "critic:a:r1": {**ran, "verdict": "major_issues", "objections": [{"id": "o2", "severity": "major", "issue": "wrong"}]}, "solver:a:r2": claim(2)}
        a = stopped(again, "critic:a:r2")["a"]
        self.assertEqual((a["stage"], a["best_round"], a["last_attack_blocking"], [u["round"] for u in a["unchecked"]]), ("in_rounds", 1, 1, [2]))
        self.assertNotIn("unchecked", stopped({"solver:a:r1": {"status": "progress", "claim": ""}}, "critic:a:r1")["a"])      # nothing was handed in
        # a trivial part has no reviewers: when its check passed it is done, by the rule the engine has for it
        of = lambda **check: (lambda b: (b["stage"], b.get("final")))(stopped({"solver:b:r1": claim(1), "critic:b:r1": {**ran, "verdict": "minor_issues", "objections": [small], **check}})["b"])
        self.assertEqual(of(), ("reviewed", "verified"))
        self.assertEqual(of(objections=[{"id": "o3", "severity": "major", "blocks_acceptance": False, "issue": "x"}]), ("reviewed", "flawed"))
        for what, check in (("sent back", {"objections": [{"id": "o3", "severity": "major", "issue": "x"}]}), ("nothing was run", {"checks_run": []}), ("only looked at", {"checks_run": [{"executed": True, "kind": "inspected"}]}),
                            ("a breach", {"integrity_ok": False}), ("refuted", {"verdict": "refuted"}), ("an older check with a breach in words", {"integrity_ok": None, "integrity_violation": "a test was changed"})):
            self.assertEqual(of(**check), ("in_rounds", None), what)
        self.assertEqual(of(integrity_ok=None, integrity_violation="None."), ("reviewed", "verified"))
        self.assertEqual(stopped({"solver:a:r1": claim(1), "critic:a:r1": {**ran, "verdict": "unrefuted", "objections": []}})["a"]["stage"], "in_rounds")      # an easy part waits for its reviewer

    def test_the_record_takes_the_version_the_engine_takes(self):
        rd, td = self.new(), self.here / "wf_stopped"
        (rd / "plan").mkdir(exist_ok=True); td.mkdir()
        (rd / "plan" / "plan-v1.json").write_text(json.dumps({"scopes": [{"id": "a", "title": "A", "difficulty": "trivial"}]}))
        ran, claim = {"checks_run": [{"check": "x", "executed": True, "kind": "ran"}], "integrity_ok": True, "verdict": "minor_issues", "objections": []}, lambda n: {"status": "claim", "claim": f"version {n}"}
        found = lambda i, **more: {"id": i, "severity": "major", "class": "behaviour", "issue": "x", **more}
        def stopped(said):
            (td / "journal.jsonl").write_text("".join(json.dumps(e) + "\n" for n, (l, r) in enumerate(said.items()) for e in ({"type": "started", "agentId": f"x{n}", "label": l}, {"type": "result", "agentId": f"x{n}", "result": r})))
            a = json.loads(cr.build_checkpoint(rd, str(td), write=False))["scopes"][0]
            return (a["stage"], a.get("final"), a["best_round"], [(o["id"], o["blocking"]) for o in a["open_findings"]]), [x["verdict"] for x in a["rounds"]]
        two = lambda one, other: {"solver:a:r1": claim(1), "critic:a:r1": {**ran, **one}, "solver:a:r2": claim(2), "critic:a:r2": {**ran, **other}}
        for what, said, want in (
                ("a check that ran nothing has tested nothing", two({"verdict": "unrefuted", "checks_run": []}, {}), (("reviewed", "verified", 2, []), ["unverified", "minor_issues"])),
                ("the version that passed, whatever the words of its verdict", two({"objections": [found("o1")]}, {"verdict": "major_issues", "objections": [found("o2", blocks_acceptance=False)]}), (("reviewed", "flawed", 2, [("o2", False)]), ["minor_issues", "major_issues"])),
                ("a breach is a major issue", two({}, {"verdict": "unrefuted", "integrity_ok": False}), (("reviewed", "verified", 1, []), ["minor_issues", "major_issues"])),
                *((f"a major finding that never blocks: {c}", {"solver:a:r1": claim(1), "critic:a:r1": {**ran, "objections": [found("o1", **{"class": c})]}}, (("reviewed", "flawed", 1, [("o1", False)]), ["minor_issues"])) for c in cr.NEVER_BLOCKS),
                ("two checkers side by side", {"solver:a:r1": claim(1), "critic:a:r1": {**ran, "objections": [found("o1", severity="minor")]}, "critic2:a:r1": {**ran, "verdict": "refuted", "objections": [found("o1")]}}, (("in_rounds", None, 1, [("o1", False), ("o1-b", True)]), ["refuted"])),
                ("the second of them alone", {"solver:a:r1": claim(1), "critic:a:r1": None, "critic2:a:r1": ran}, (("reviewed", "verified", 1, []), ["minor_issues"]))):
            self.assertEqual(stopped(said), want, what)
        js = (REPO / "engine" / "crucible-engine.js").read_text()
        self.assertIn(f"const NEVER_BLOCKS = {json.dumps(cr.NEVER_BLOCKS).replace(chr(34), chr(39))}", js)

    def test_a_review_counts_for_the_version_it_was_about(self):
        rd = self.new()
        (rd / "approved-plan.json").write_text(json.dumps({"scopes": [{"id": "a", "title": "A", "difficulty": "moderate"}], "established": []}))
        self.launch(rd, "--approved")
        ran, claim = {"checks_run": [{"check": "x", "executed": True, "kind": "ran"}], "integrity_ok": True, "verdict": "unrefuted", "objections": []}, {"status": "claim", "claim": "five"}
        ok = {"core_verdict": "core_holds", "material_flaws": [], "fixable_flaws": []}
        def after(wf, *said):
            self.host(rd, wf, [(f"{wf}-{n}", seat, f"{wf}-{seat}", r, 10) for n, (seat, r) in enumerate(said)])
            return json.loads(self.cr("continue-info", rd))["parts"][0], json.loads((rd / "checkpoint.json").read_text())["scopes"][0]
        said, a = after("wf_1", ("solver:a:r1", claim), ("critic:a:r1", ran), ("debunk:a:1", {**ok, "material_flaws": ["loses rows"]}), ("debunk:a:2", ok))
        self.assertEqual((said, a["caveats"]), ("A: flawed (its flaws were still to be mended)", ["loses rows"]))
        new = ("solver:a:r2", claim)
        said, a = after("wf_2", new)                                           # taken up again, and stopped before anybody looked at the new version
        self.assertEqual((said, a["caveats"], [u["round"] for u in a["unchecked"]], a["repair_open"]), ("A: flawed (there is a newer version that nobody has checked yet)", ["loses rows"], [2], True))
        said, a = after("wf_2", new, ("critic:a:r2", ran), ("debunk:a:1", None), ("debunk:a:2", None))
        self.assertEqual((said, a["best_round"], a["review"], "caveats" in a, "unchecked" in a), ("A: in_review", 2, [], False, False))
        said, a = after("wf_2", new, ("critic:a:r2", ran), ("debunk:a:1", ok), ("debunk:a:2", ok))
        self.assertEqual((said, a["best_round"], a["caveats"], "repair_open" in a), ("A: verified", 2, [], False))
        said, a = after("wf_3", ("solver:a:r3", claim))                        # a part that holds is taken up once more: it is not finished until the new version is judged
        self.assertEqual((said, a["best_round"], a["repair_open"]), ("A: verified (there is a newer version that nobody has checked yet)", 2, True))

    def test_an_attempt_that_was_overtaken_is_no_newer_version(self):
        rd = self.new()
        (rd / "approved-plan.json").write_text(json.dumps({"scopes": [{"id": "a", "title": "A", "difficulty": "moderate"}], "established": []}))
        self.launch(rd, "--approved")
        ran, claim, ok = {"checks_run": [{"check": "x", "executed": True, "kind": "ran"}], "integrity_ok": True, "objections": []}, {"status": "claim", "claim": "five"}, {"core_verdict": "core_holds", "material_flaws": [], "fixable_flaws": []}
        side = [("solver:a:r1", claim), ("critic:a:r1", {**ran, "verdict": "refuted"}), ("solver:a:r2", claim), ("solver:a:r3", claim), ("critic:a:r3", None), ("critic:a:r2", {**ran, "verdict": "unrefuted"}), ("debunk:a:1", ok), ("debunk:a:2", ok)]
        self.host(rd, "wf_1", [(f"x{n}", seat, f"c{n}", r, 10) for n, (seat, r) in enumerate(side)])
        self.assertEqual(json.loads(self.cr("continue-info", rd))["parts"], ["A: verified"])
        a = json.loads((rd / "checkpoint.json").read_text())["scopes"][0]
        self.assertEqual((a["best_round"], "unchecked" in a, "repair_open" in a), (2, False, False))

    def test_where_a_stopped_run_stands_is_said_in_words_the_front_desk_can_use(self):
        rd = self.planned("--approved")
        ran = {"checks_run": [{"check": "x", "executed": True, "kind": "ran"}], "integrity_ok": True, "verdict": "unrefuted", "objections": []}
        plan = json.loads((rd / "approved-plan.json").read_text()); ids = [s["id"] for s in plan["scopes"]]
        self.host(rd, "wf_1", [("a1", f"solver:{ids[0]}:r1", "c1", {"status": "claim", "claim": "five"}, 10)])
        self.assertIn("(a finished version nobody has checked yet)", json.loads(self.cr("continue-info", rd))["parts"][0])
        self.host(rd, "wf_2", [("b1", f"critic:{ids[0]}:r1", "c2", ran, 10), ("b2", f"debunk:{ids[0]}:1", "c3", {"core_verdict": "core_holds", "material_flaws": ["loses rows"]}, 10)])
        self.assertIn(": flawed (its flaws were still to be mended)", json.loads(self.cr("continue-info", rd))["parts"][0])
        self.assertIn("worked on and checked, nobody is at it now", json.loads(self.cr("status", rd))["parts"][0]["state"])

    def test_a_run_keeps_the_engine_it_started_with(self):
        rd = self.new()
        self.launch(rd, "--plan")
        e = rd / "crucible-engine.js"
        self.assertEqual(e.read_bytes(), (REPO / "engine" / "crucible-engine.js").read_bytes())
        e.write_text(e.read_text() + "\n// changed\n")
        self.assertIn("was changed since this run started", self.cr("launch", rd, "--plan", ok=False))
        self.launch(rd, "--plan", "--new-engine")
        self.assertEqual(e.read_bytes(), (REPO / "engine" / "crucible-engine.js").read_bytes())
        out, a = self.launch(rd, "--plan", "--profile", "economy")
        self.assertIn("goes on with the model table 'economy'", out["notes"][0])
        self.assertEqual(self.launch(rd, "--plan")[1]["routing"], a["routing"])
        rec = rd / ".launches" / "engine.json"
        self.assertNotIn("notes", self.launch(rd, "--plan")[0])                                     # nothing to say while it is the installed one
        now = json.loads(rec.read_text())["version"]
        for was, says in (("v0.1", f"installed is {now}"), (now, "installed is a later build of the same version")):
            e.write_text(e.read_text() + "\n// another day\n")
            rec.write_text(json.dumps({**json.loads(rec.read_text()), "version": was, "sha256": hashlib.sha256(e.read_bytes()).hexdigest()}))
            self.assertEqual(self.launch(rd, "--plan")[0]["notes"], [f"this run keeps the engine it started with ({was}); {says}"])
        self.assertIn("whose task it words in another way runs again", self.launch(rd, "--plan", "--new-engine")[0]["notes"][0])
        self.assertNotIn("notes", self.launch(rd, "--plan", "--new-engine")[0])

    def test_a_run_made_before_this_version_is_continued_with_its_words_and_depth(self):
        rd = self.work / ".crucible" / "runs" / "20261101-000000-old"
        rd.mkdir(parents=True)
        (rd / "problem.md").write_text("# Problem (verbatim)\nFix the ledger.\n\n# Flags\n--depth deep\n\n# Context\nignored here\n")
        (rd / "context.txt").write_text("first"); (rd / "context-continue.txt").write_text("second"); (rd / "crucible-handoff.md").write_text("open: b")
        (rd / "approved-plan.json").write_text(json.dumps({"scopes": [{"id": "a", "title": "A"}]}))
        info = json.loads(self.cr("continue-info", rd / "crucible-handoff.md"))
        self.assertEqual((info["runDir"], info["problem"], Path(info["write_what_is_new_to"]).name), (str(rd), "Fix the ledger.", "context-continue2.md"))
        Path(info["write_what_is_new_to"]).write_text("third")
        out, a = self.launch(rd / "crucible-handoff.md", "--continue")
        self.assertEqual((out["launch"], a["planOnly"], a["problem"], a["context"], a["depth"]), ("replan", True, "Fix the ledger.", "first\n\nsecond\n\nthird", "deep"))
        self.assertEqual((a["continueFrom"], a["handoff"]), (str(rd / "checkpoint.json"), str(rd / "crucible-handoff.md")))


class Record(Base):
    def test_a_review_is_due_for_notes_on_this_engine_and_not_for_those_on_one_that_is_gone(self):
        notes, old = self.here / "proposals", time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 41 * 86400))
        notes.mkdir()
        note = lambda name, **more: (notes / f"{name}.json").write_text(json.dumps({"id": name, "created": old, "status": "pending", "findings": [], **more}))
        now = __import__("crucible_review").engine_version()
        note("a"), note("b"), note("c", engine="v4.4")
        (self.here / "registry.jsonl").write_text(json.dumps({"runDir": "/gone", "kind": "run", "savedAt": old, "proposal": "b", "engine": "v5.0"}) + "\n")
        self.assertIn("review: not due (0 pending proposal record(s), oldest 0 day(s); 3 more from older engines; 1 run(s)", self.cr("desk"))
        note("d", engine=now)
        self.assertIn("review: due (1 pending proposal record(s), oldest 41 day(s); 3 more", self.cr("desk"))
        # a note is written with the version its run was made on
        import unittest.mock as mock
        with mock.patch.object(cr, "PROPOSALS", self.here / "made"):
            pid = cr.write_proposal(self.here / "run", {"engineVersion": now, "reflection": {"findings": [{"id": "F1"}]}}, {"workflowRunId": "wf_1"}, None)
            self.assertEqual(json.loads((self.here / "made" / f"{pid}.json").read_text())["engine"], now)

    """Whose agents are whose, and what survives a crash, a second command and a neighbour."""
    def test_a_seat_is_only_the_record_below_the_engines_own_line(self):
        c = lambda run: 'CRUCIBLE-SEAT {"run": "%s", "seat": "x"}' % run
        self.assertEqual(cl.card(f"task\n\n{RECORD}\n{c('/a')}")["run"], "/a")
        self.assertEqual(cl.card(f"task\n  \n  {RECORD}\n  {c('/a')}")["run"], "/a")                       # as the host writes it down
        self.assertEqual(cl.card(f"A log said:\n{RECORD}\n{c('/old')}\nJudge it.\n\n{RECORD}\n{c('/a')}")["run"], "/a")
        for other in (f"Look at this line of a log: {c('/old')}", f"{RECORD}\nand further down\n{c('/old')}", f"{RECORD}\nCRUCIBLE-SEAT {{broken", ""):
            self.assertEqual(cl.card(other), {}, other)

    def test_a_cut_line_in_a_journal_hides_nothing_else(self):
        rd = self.planned("--approved")
        self.host(rd, "wf_1", [("a1", "contract:s1", "c1", {"x": 1}, 10), ("a2", "solver:s1:r1", "c2", {"x": 2}, 10)], half='{"type":"result","agentId":"a3","resu')
        self.assertEqual(self.launch(rd, "--resume")[0]["finished_agents_at_hand"], 2)
        self.assertEqual(json.loads(self.cr("status", rd))["agents_finished"], 2)

    def test_a_launch_is_found_when_the_host_puts_the_users_message_before_every_brief(self):
        rd = self.planned("--approved")
        d = self.host(rd, "wf_1", [("a1", "contract:s1", "c1", {"x": 1}, 10), ("a2", "solver:s1:r1", "c2", None, 10)], typed="[Workflow harness — user request] …:\n  /crucible Find the faults.")
        self.assertEqual(json.loads(self.cr("status", rd))["agents_finished"], 1)
        self.assertEqual(self.launch(rd, "--resume")[0]["finished_agents_at_hand"], 1)
        st = cr._agent_stats(d / "agent-a1.jsonl")      # that message carries the time it was typed: no agent began to work then
        self.assertLess(cr._epoch(st["last"]) - cr._epoch(st["first"]), 120)

    def test_agents_of_a_run_that_quotes_this_one_are_not_counted(self):
        a, b = self.new(), self.new()
        self.launch(a, "--plan"); self.launch(b, "--plan")
        self.host(a, "wf_a", [("a1", "planner", "c1", {"x": 1}, 1000)])
        other = self.host(b, "wf_b", [(f"b{i}", f"solver:s{i}:r1", f"c{i}", {"claim": f"builds on {a}/atlas.md"}, 1_000_000) for i in range(3)])
        os.utime(other / "journal.jsonl", (time.time() + 5, time.time() + 5))
        for more in ((), ("--transcript", other)):
            self.cr("save", self.result(a, meter={"expected": 1.0, "measured": None}, atlas=[]), a, *more)
            self.assertEqual([x["agentId"] for x in json.loads((a / "metrics.json").read_text())["agents"]], ["a1"], more)
        row = json.loads((self.here / "registry.jsonl").read_text().splitlines()[-1])
        self.assertLess(row["meter"]["drawn"], 0.1)

    def test_the_sessions_parts_started_are_part_of_what_the_run_drew(self):
        rd = self.planned("--approved")
        self.host(rd, "wf_1", [("a1", "solver:s1:r1", "c1", {"x": 1}, int(2 * ONE / cl.base_factor("other")))])
        meter = {"expected": 1.0, "measured": None, "trialAgents": 5}
        said = self.cr("save", self.result(rd, meter=meter, atlas=[]), rd)
        self.assertIn("drawn by this run: about 2.0%\n", said)
        (rd / "helpers").mkdir(exist_ok=True)
        (rd / "helpers" / "trials.json").write_text(json.dumps({"count": 8, "eq": 10 / cl.base_factor("other"), "usd": 47, "minutes": 280, "waited": 2, "places": 4}))
        said = self.cr("save", self.result(rd, meter=meter, atlas=[]), rd)
        self.assertIn("drawn by this run: about 4.0% (2.0% by its agents, 2.0% by the sessions they started to try things out)", said)
        row = json.loads((self.here / "registry.jsonl").read_text().splitlines()[-1])
        self.assertEqual((row["meter"]["drawn"], row["meter"]["trials"]), (2.0, 2.0))        # apart: the next forecast of the agents learns from theirs alone
        t = json.loads((rd / "efficiency.json").read_text())["trials"]
        self.assertEqual((t["count"], t["expected_agents"], t["over_expected"]), (8, 5, round(2 / cl.base_factor("other"), 2)))

    def test_launches_are_found_whatever_was_written_to_the_run_folder_since(self):
        rd = self.planned("--approved", "--pct", "10")
        d = self.host(rd, "wf_1", [("a1", "solver:s1:r1", "c1", {"x": 1}, int(8 * ONE / cl.base_factor("other")))])
        ago = lambda h: (time.time() - h * 3600,) * 2
        for f in [*rd.rglob("*"), rd]:
            os.utime(f, ago(20))
        opts = rd / ".launches" / "options.json"
        opts.write_text(json.dumps({**json.loads(opts.read_text()), "created": iso(time.time() - 20 * 3600)}))
        for f in [*d.iterdir(), d]:
            os.utime(f, ago(18))
        (rd / "request.md").write_text("Find the faults. And the exports.")
        self.launch(rd, "--resume")
        self.assertEqual(self.launch(rd, "--resume")[1]["maxPct"], 2.0)
        self.assertEqual(json.loads(self.cr("status", rd))["agents_finished"], 1)
        old = self.here / "20261101-103000-an-old-run"
        old.mkdir(); (old / "problem.md").write_text("written again by every launch")
        self.assertEqual(cl._born(old), cl._iso("2026-11-01T10:30:00Z"))

    def test_the_runs_of_a_neighbouring_folder_are_not_offered(self):
        mine, theirs = self.here / "client", self.here / "client-two"
        rows = []
        for home in (mine, theirs):
            rd = home / ".crucible" / "runs" / "r"; rd.mkdir(parents=True); (rd / "atlas.md").write_text("a")
            rows.append(json.dumps({"runDir": str(rd), "problem": f"work for {home.name}", "savedAt": "2026-12-01T00:00:00"}))
        (self.here / "registry.jsonl").write_text("\n".join(rows) + "\n")
        r = subprocess.run([sys.executable, RUN, "new", "x"], capture_output=True, text=True, env=self.env, cwd=mine, timeout=60)
        self.assertEqual([x["problem"] for x in json.loads(r.stdout)["earlier_runs"]], ["work for client"])

    def test_a_result_goes_to_the_run_it_belongs_to(self):
        a, b = self.new(), self.new()
        said = self.cr("save", self.result(b), a, ok=False)
        self.assertIn("this is the result of another run", said); self.assertIn(str(b), said)
        self.assertEqual([(x / "answer.md").exists() for x in (a, b)], [False, False])
        self.cr("save", self.result(self.here / "a folder that is gone"), a)        # the folder was moved: its result still counts
        self.assertTrue((a / "answer.md").exists())

    def test_a_question_only_the_user_can_answer_is_named_for_them(self):
        rd = self.new()
        said = self.cr("save", self.result(rd, askUser=["Reading 1: per user.\nReading 2: per team."]), rd)
        self.assertIn("ask: Reading 1: per user. Reading 2: per team.\n", said)
        self.assertNotIn("ask:", self.cr("save", self.result(rd), rd))

    def test_a_checkpoint_is_the_same_by_any_path_and_never_older_than_the_last_launch(self):
        rd = self.planned("--approved")
        self.host(rd, "wf_1", [("a1", "solver:s1:r1", "c1", {"status": "claim", "claim": "five", "avenues": []}, 10), ("a2", "critic:s1:r1", "c2", {"verdict": "unrefuted", "objections": []}, 10)])
        self.cr("checkpoint", os.path.relpath(rd, self.work))
        ck = json.loads((rd / "checkpoint.json").read_text())
        self.assertEqual((ck["agents_finished"], ck["stages"]["in_rounds"]), (2, 1))
        self.host(rd, "wf_2", [("b1", "debunk:s1:1", "c3", {"core_verdict": "core_holds"}, 10)])
        self.assertEqual(json.loads(self.cr("continue-info", rd))["parts"], ["S1: verified"])

    def test_commands_at_the_same_moment_do_not_break_each_other(self):
        rd = self.new()
        self.launch(rd, "--plan")
        self.host(rd, "wf_1", [(f"a{i}", f"solver:s{i}:r1", f"c{i}", {"x": "y" * 20000}, 10) for i in range(200)])
        go = lambda *c: subprocess.Popen([sys.executable, RUN, *map(str, c)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.env, cwd=self.work)
        for _ in range(3):
            (rd / ".launches" / "finished.jsonl").unlink(missing_ok=True)
            for p in [go("status", rd), go("status", rd), go("launch", rd, "--resume")]:
                _, err = p.communicate(timeout=60)
                self.assertEqual((p.returncode, err[-300:]), (0, ""))
        reg = self.here / "registry.jsonl"
        reg.write_text("".join(json.dumps({"runDir": f"/old/{i}", "problem": "x" * 2000}) + "\n" for i in range(300)))
        runs = [self.work / f"r{i}" for i in range(12)]
        for r in runs:
            r.mkdir()
        for k in range(0, 12, 4):
            for p in [go("save", self.result(r), r) for r in runs[k:k + 4]]:
                p.communicate(timeout=60)
        have = [json.loads(l)["runDir"] for l in reg.read_text().splitlines()]
        self.assertEqual((len(have), sorted(set(map(str, runs)) - set(have))), (312, []))


    def test_a_run_that_has_only_just_been_started_says_so(self):
        rd = self.planned("--approved")
        self.assertEqual(json.loads(self.cr("status", rd)), {"state": "starting: no agent has begun yet"})
        self.host(rd, "wf_1", [("a1", "contract:s1", "c1", {"path": "x"}, 10), ("a2", "solver:s1:r1", "c2", None, 10)])
        self.assertEqual(json.loads(self.cr("status", rd))["parts"], [{"part": "S1", "state": "being worked on"}])
        self.host(rd, "wf_1", [("a1", "contract:s1", "c1", {"path": "x"}, 10), ("a2", "solver:s1:r1", "c2", {"status": "claim", "claim": "five"}, 10)])
        self.assertEqual(json.loads(self.cr("status", rd))["parts"][0]["state"], "worked on, nobody is at it now")

    def test_what_the_checkers_of_a_single_part_left_open_reaches_whoever_writes_the_answer(self):
        rd = self.new()
        d = rd / "scopes" / "s1" / "round-01"; d.mkdir(parents=True); (d / "claim.md").write_text("five")
        part = {"id": "s1", "title": "S1", "final": "verified", "rounds": 1, "verdicts": ["minor_issues"], "claimPath": str(d / "claim.md"), "dir": str(d.parent),
                "open": [{"id": "O1", "severity": "minor", "issue": "the page names file 09 for a tow;\nthat file has none", "where": "page, item 4"}], "caveats": ["the board does not name a cause"]}
        said = self.cr("save", self.result(rd, results=[part], synthesis={"inline": True, "headline": "five"}), rd)
        self.assertIn("left open: the page names file 09 for a tow; that file has none [page, item 4]\nleft open: the board does not name a cause\nnext: ", said)
        self.assertRegex(said, r"claim\.md and heed the lines `left open`")
        clean = self.cr("save", self.result(rd, results=[{**part, "open": [], "caveats": []}], synthesis={"inline": True, "headline": "five"}), rd)
        self.assertNotIn("left open", clean)
        self.assertRegex(clean, r"claim\.md \(SKILL\.md section 4\)\. Nobody but its author has read that file")

    def test_the_reply_of_a_single_part_is_the_one_its_checkers_read(self):
        rd = self.new()
        d, rep = rd / "scopes" / "s1" / "round-01", rd / "scopes" / "s1" / "debunk" / "repair"
        for at, text in ((d, "the first version"), (rep, "the mended version")):
            (at / "artifacts").mkdir(parents=True); (at / "claim.md").write_text("the maker's record"); (at / "artifacts" / "answer.md").write_text(text)
        part = {"id": "s1", "title": "S1", "final": "verified", "rounds": 1, "verdicts": ["unrefuted"], "claimPath": str(rep / "claim.md"), "dir": str(d.parent), "open": [], "caveats": []}
        save = lambda **more: self.cr("save", self.result(rd, results=[{**part, **more}], synthesis={"inline": True, "headline": "five"}), rd)
        said = save()
        self.assertEqual((rd / "answer.md").read_text(), "the mended version\n")
        self.assertIn(f"next: read {rd / 'answer.md'} and give it to the user (SKILL.md section 4)", said)
        self.assertNotIn("not settled", said)
        said = save(claimPath=str(d / "claim.md"), caveats=["only for lists"])                # the mended one was not kept
        self.assertEqual((rd / "answer.md").read_text(), "the first version\n")
        self.assertRegex(said, r"left open: only for lists\nnext: read \S.*answer\.md and give it to the user and heed the lines `left open`")
        self.assertNotIn("not told to", said)
        said = save(withheld="that they are sure\nit is the pump")
        self.assertRegex(said, r"not told to whoever wrote the reply: that they are sure it is the pump\nnext: read \S.*answer\.md and give it to the user, after a sentence of your own on what it means for what its writer was not told")

    def test_a_run_of_one_team_is_answered_from_the_joined_result_and_not_from_a_part(self):
        rd, rows = self.new(), []
        for i, parent in (("p1", "t"), ("p2", "t"), ("t", None)):        # the order in which they finish
            d = rd / "scopes" / i / "round-01"; (d / "artifacts").mkdir(parents=True); (d / "claim.md").write_text(i)
            rows.append({"id": i, "parent": parent, "title": i, "final": "verified", "rounds": 1, "verdicts": ["unrefuted"], "claim": f"{i} says", "claimPath": str(d / "claim.md"), "dir": str(d.parent), "open": [], "caveats": [f"limit of {i}"]})
        said = self.cr("save", self.result(rd, results=rows, synthesis={"inline": True}), rd)
        self.assertRegex(said, r"left open: limit of t\nnext: [^\n]*scopes/t/round-01/claim\.md")
        self.assertIn("**Answer:** t says", (rd / "report.md").read_text())
        (rd / "scopes" / "t" / "round-01" / "artifacts" / "answer.md").write_text("the whole")
        self.cr("save", self.result(rd, results=rows, synthesis={"inline": True}), rd)
        self.assertEqual((rd / "answer.md").read_text(), "the whole\n")

    def test_a_single_part_that_did_not_hold_up_is_not_handed_over_as_the_answer(self):
        rd = self.new()
        d = rd / "scopes" / "s1" / "round-01"; (d / "artifacts").mkdir(parents=True); (d / "claim.md").write_text("five"); (d / "artifacts" / "answer.md").write_text("It is five.")
        part = {"id": "s1", "title": "S1", "rounds": 1, "verdicts": ["unrefuted"], "claimPath": str(d / "claim.md"), "dir": str(d.parent), "open": [], "caveats": [], "against": ["it is six, by the\ncount in table 2"]}
        save = lambda final: self.cr("save", self.result(rd, results=[{**part, "final": final}], synthesis={"inline": True, "headline": "five"}), rd)
        said = save("contested")
        self.assertRegex(said, r"not settled: those who reviewed it did not agree[^\n]*\nleft open: a reviewer's case against it: it is six, by the count in table 2\nnext: read \S.*answer\.md")
        for final in ("debunked", "failed", "blocked"):
            said = save(final)
            self.assertFalse((rd / "answer.md").exists(), final)
            self.assertRegex(said, r"not settled: [^\n]*\nleft open: [^\n]*it is six[^\n]*\nnext: there is no result that holds\. Say first that it was not solved")

    def test_a_run_without_an_approval_is_read_from_what_its_planner_returned(self):
        rd = self.new()
        self.launch(rd, "--go")
        plan = lambda *ids: {"scopes": [{"id": i, "title": f"the {i} part"} for i in ids], "horizon": "single_pass"}
        self.host(rd, "wf_1", [("a1", "planner", "c1", plan("old"), 10), ("a2", "plan-critic:v1", "c2", {"verdict": "revise", "issues": []}, 10), ("a3", "planner:v2", "c3", plan("a", "b"), 10),
                               ("a4", "solver:a:r1", "c4", {"status": "claim", "claim": "five", "avenues": []}, 10), ("a5", "critic:a:r1", "c5", None, 10)])
        self.assertEqual([p["part"] for p in json.loads(self.cr("status", rd))["parts"]], ["the a part", "the b part"])

    def test_a_session_that_ends_by_itself_is_named_before_a_long_run(self):
        rd = self.new()
        self.env["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"
        self.assertNotIn("ends 10 minutes", json.dumps(self.launch(rd, "--plan")[0]))      # a plan is made in less
        self.assertIn("ends 10 minutes after your last turn", " ".join(self.launch(rd, "--go")[0]["notes"]))
        self.assertIn("ends 10 minutes after your last turn", self.cr("desk"))
        self.env["CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"] = "0"
        self.assertNotIn("after your last turn", json.dumps(self.launch(rd, "--go")[0]) + self.cr("desk"))
        self.env.pop("CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"); self.env["CLAUDE_CODE_ENTRYPOINT"] = "cli"
        self.assertNotIn("after your last turn", json.dumps(self.launch(rd, "--go")[0]) + self.cr("desk"))


def cr_version():
    return cl._version(REPO / "engine" / "crucible-engine.js")


class Week(Base):
    def test_the_rest_of_the_week_is_a_ceiling_and_known_only_from_a_fresh_reading(self):
        rd = self.new()
        out, a = self.launch(rd, "--plan", "--pct", "rest")
        self.assertNotIn("maxPct", a)
        self.assertIn("is not known in this session", out["notes"][0])
        self.meter(61.5, 20)
        _, a = self.launch(rd, "--plan")
        self.assertEqual(a["maxPct"], 35.5)
        self.assertRegex(a["allowance"], r"about 35\.5% of a week\. That is room, not a target\. It lapses in 20 hours, and the run is wrapped up then")
        self.assertEqual(json.loads(self.cr("week"))["used"], 61.5)
        self.meter(10, 100, read_hours_ago=5)             # so old that most of the week may be gone since
        out, a = self.launch(rd, "--plan")
        self.assertNotIn("maxPct", a)
        self.assertIn("the last reading is 5 hours old", out["notes"][0])
        self.meter(61.5, -1)                              # that week is over: the reading says nothing about the new one
        _, a = self.launch(rd, "--plan")
        self.assertNotIn("maxPct", a)

    def test_the_rest_of_a_week_ends_with_that_week(self):
        def begun(*flags):
            rd = self.new(); self.meter(40, 20)
            _, a = self.launch(rd, *flags, "--pct", "rest")
            self.assertAlmostEqual(a["restUntil"], time.time() + 20 * 3600, delta=90)
            self.host(rd, "wf_1", [("a1", "planner", "c1", {"x": 1}, 10)])
            f = rd / ".launches" / "options.json"      # the reset passes while the run waits
            f.write_text(json.dumps({**json.loads(f.read_text()), "restUntil": iso(time.time() - 3600)}))
            self.meter(2, 167)
            return rd
        rd = begun("--go")                             # it was at work: it finishes with what it has
        out, a = self.launch(rd, "--resume")
        self.assertEqual((out["launch"], "maxPct" in a, "restUntil" in a), ("go", False, False))
        self.assertIn("the new one was not part of it", a["wrapUp"])
        self.assertIn("--continue --pct N", " ".join(out["notes"]))
        out, a = self.launch(rd, "--resume", "--pct", "rest")       # unless they give it the new week too
        self.assertEqual((a["maxPct"], "wrapUp" in a), (95, False))
        rd = begun("--plan")                           # it had only been planned: the plan's own ceiling holds, and the user is told
        (rd / "approved-plan.json").write_text(json.dumps({"scopes": [{"id": "s1", "title": "S1"}]}))
        out, a = self.launch(rd, "--approved")
        self.assertEqual([k in a for k in ("maxPct", "restUntil", "wrapUp")], [False] * 3)
        self.assertIn("the plan's own ceiling holds now", " ".join(out["notes"]))

    def test_a_typed_ceiling_can_be_taken_back(self):
        rd = self.new()
        self.assertEqual(self.launch(rd, "--go", "--pct", "9")[1]["maxPct"], 9.0)
        self.assertEqual(self.launch(rd, "--go")[1]["maxPct"], 9.0)
        _, a = self.launch(rd, "--go", "--pct", "own")
        self.assertEqual([k in a for k in ("maxPct", "maxAgents")], [False, False])

    def test_a_ceiling_counts_from_the_launch_it_was_typed_on(self):
        each = int(ONE / cl.base_factor("other") / 40)
        def ran(rd, percent):
            self.host(rd, "wf_1", [(f"a{i}", f"solver:s{i}:r1", f"c{i}", {"x": i}, each * percent) for i in range(40)])
        for how in ("--approved", "--go"):                 # typed at the start: for the whole run, however often it is launched again
            rd = self.planned(how, "--pct", "10"); ran(rd, 8)
            self.assertEqual([self.launch(rd, "--resume")[1]["maxPct"] for _ in range(2)], [2.0, 2.0], how)
        rd = self.planned("--approved", "--pct", "10"); ran(rd, 10)
        self.assertEqual([self.launch(rd, *f)[1]["maxPct"] for f in (("--continue", "--pct", "5"), ("--resume",), ("--continue",))], [5.0, 5.0, 5.0])
        rd = self.planned("--approved", "--agents", "40"); ran(rd, 10)
        self.assertEqual([self.launch(rd, *f)[1]["maxAgents"] for f in (("--continue", "--agents", "20"), ("--resume",))], [20, 20])
        self.host(rd, "wf_2", [(f"b{i}", f"solver:t{i}:r1", f"d{i}", {"x": i}, 10) for i in range(15)])       # fifteen of the twenty are used
        self.assertEqual([self.launch(rd, *f)[1]["maxAgents"] for f in (("--resume",), ("--resume", "--agents", "7"))], [5, 7])
        rd = self.new(); self.launch(rd, "--plan"); ran(rd, 1)       # typed at approval: the planning before it counts
        (rd / "approved-plan.json").write_text(json.dumps({"scopes": [{"id": "s1", "title": "S1"}]}))
        self.assertEqual(self.launch(rd, "--approved", "--pct", "5")[1]["maxPct"], 4.0)

    def test_what_the_planner_is_told_about_the_week_stays_the_same_when_a_run_is_launched_again(self):
        rd = self.new()
        self.meter(40, 20)
        first = self.launch(rd, "--go", "--pct", "rest")[1]
        self.assertEqual(first["maxPct"], 57)
        self.host(rd, "wf_1", [("a1", "planner", "c1", {"x": 1}, 10)])
        self.meter(48, 15)
        again = self.launch(rd, "--resume")[1]
        self.assertEqual((again["maxPct"], again["allowance"]), (49, first["allowance"]))
        lower = self.launch(rd, "--go", "--pct", "9")[1]             # another ceiling is no reason to do the finished work again
        self.assertEqual((lower["maxPct"], lower["allowance"]), (9.0, first["allowance"]))
        (rd / "context-continue.md").write_text("And the exports.")
        self.assertIn("ceiling of about 6%", self.launch(rd, "--continue", "--changed", "--pct", "6")[1]["allowance"])      # a new plan is told anew

    def test_every_launch_is_priced_as_on_its_day(self):
        rd = self.planned("--approved")
        for n, wf in ((1, "wf_1"), (2, "wf_2")):
            self.host(rd, wf, [(f"{wf}a", f"solver:s{n}:r1", f"c{n}", {"x": 1}, int(4 * ONE))], launch=n)
        of = rd / ".launches" / "office.json"
        self.assertEqual(list(json.loads(of.read_text())["factors"]), ["1"])
        of.write_text(json.dumps({**json.loads(of.read_text()), "factors": {"1": 0.5, "2": 1.25}, "factor": 1.25}))
        self.assertEqual(json.loads(self.cr("status", rd))["week_percent_drawn"], 7.0)
        self.cr("save", self.result(rd, meter={"expected": 5.0, "measured": 5.0}), rd)
        use = json.loads((self.here / "registry.jsonl").read_text().splitlines()[-1])["meter"]
        self.assertEqual((use["drawn"], use["factor_base"]), (7.0, 1.25))
        self.assertEqual(json.loads((rd / "efficiency.json").read_text())["week"]["drawn"], 7.0)

    def test_the_share_of_a_week_follows_the_model_the_surface_and_a_promotion(self):
        w = {"opus": 1, "sonnet": 0.69}
        self.assertAlmostEqual(cl.share_of_week({"output": 1_100_000}, "claude-opus-5-6", w), 1.0)
        self.assertAlmostEqual(cl.share_of_week({"cache_read": 150_000_000, "input": 4_700_000}, "claude-sonnet-5-6", w), 1.38)
        plain, half = cl._iso("2026-12-01T00:00:00Z"), cl._iso("2026-12-24T00:00:00Z")
        self.assertEqual((cl.base_factor("cli", plain), cl.base_factor("other", plain), cl.base_factor("cli", half)), (1.0, 1.25, 0.5))

    def test_measured_runs_correct_the_estimate_of_the_next(self):
        m = lambda got: {"runDir": f"/r{got}", "meter": {"measured": got, "expected": 2.0, "factor_used": 1.0, "factor_base": 1.0}}
        (self.here / "registry.jsonl").write_text("".join(json.dumps(x) + "\n" for x in (m(2.0), m(3.0), m(90.0))))      # the middle one of three counts
        c = json.loads(self.cr("week"))["calibration"]
        self.assertEqual((round(c["factor"] / c["base"], 2), c["runs_measured"]), (1.5, 3))


    def test_how_long_earlier_runs_took_corrects_the_time_shown_for_the_next(self):
        reg = self.here / "registry.jsonl"
        row = lambda minutes, **m: json.dumps({"runDir": f"/r/{minutes}", "efficiency": {"active_s": minutes * 60}, "meter": {"minutes_shown": [60, 180], "pace_used": 0.5, "wrapped": False, **m}}) + "\n"
        reg.write_text(row(120) + row(60) + row(30) + row(5, wrapped=True) + json.dumps({"runDir": "/old", "efficiency": {"active_s": 99999}}) + "\n")
        self.assertEqual(json.loads(self.cr("week"))["calibration"]["pace"], 0.25)      # half of what was shown, and that was already halved
        rd = self.new()
        self.assertEqual(self.launch(rd, "--plan")[1]["calib"]["pace"], 0.25)

    def test_a_saved_run_keeps_the_time_it_was_approved_with(self):
        rd = self.planned("--approved")
        (rd / ".launches" / "planned.json").write_text(json.dumps({"cost": {"minutes": [20, 60], "calibration": {"pace": 0.4}}}))
        d = self.host(rd, "wf_1", [("a1", "solver:s1:r1", "c1", {"status": "claim", "claim": "five"}, 10)])
        self.cr("save", self.result(rd, meter={"expected": 1.5}), rd, "--transcript", d)
        m = json.loads((self.here / "registry.jsonl").read_text().splitlines()[-1])["meter"]
        self.assertEqual((m["minutes_shown"], m["pace_used"], m["wrapped"]), ([20, 60], 0.4, False))


class Replay(Base):
    def test_large_results_are_split_over_files_and_one_that_fits_none_is_left_out(self):
        rd, keep = self.here / "run", cl.DATA_MAX
        cl.DATA_MAX = 1000
        try:
            store = {f"s{i}|x": {"k": f"s{i}|x", "r": {"t": "y" * 400}} for i in range(5)}
            store["big|x"] = {"k": "big|x", "r": {"t": "y" * 4000}}
            files = cl.write_replay(rd, store, lambda k: k.startswith("s4"))
        finally:
            cl.DATA_MAX = keep
        got = {}
        for f in files:
            self.assertLess(Path(f).stat().st_size, 1200)
            got.update(self.data(f))
        self.assertEqual((len(files), sorted(got)), (2, ["s0|x", "s1|x", "s2|x", "s3|x"]))


class WholeRun(Base):
    """new → plan → approval → work → a stop → resume → answer → continue → close, as a front desk would do it."""
    def run_engine(self, rd, state=None, **env):
        """Every launch may get a runner that remembers nothing, so only the run's own record can spare finished agents."""
        before = self.calls()
        r = subprocess.run(["node", str(REPO / "runner" / "crucible-runner.mjs"), "--args", str(rd / ".launches" / "args.json"), "--engine", str(rd / "crucible-engine.js"),
                            "--jobs", "8", "--cwd", str(self.work), "--state", str(state or rd / ".runner")], capture_output=True, text=True, env={**self.env, **env}, timeout=120)
        return [c["label"] for c in self.calls()[len(before):]], r.stderr + r.stdout

    def calls(self):
        return [json.loads(l) for l in self.log.read_text().splitlines()] if self.log.exists() else []

    def test_a_plan_written_by_hand_says_that_it_has_no_price_yet(self):
        rd = self.new()
        (rd / "approved-plan.json").write_text(json.dumps({"deliverable": "d", "scopes": []}))
        text = self.cr("plan", rd)
        self.assertIn("NOT PRICED YET", text); self.assertNotIn("None%", text)

    def test_paths_are_shown_from_the_folder_the_run_was_started_in(self):
        rd = self.new()
        plan = {"deliverable": f"{self.work}/out/book.md", "scopes": [{"id": "a", "title": "a", "writes": [f"{self.work}/out/book.md", "/elsewhere/x.md"]}]}
        (rd / "approved-plan.json").write_text(json.dumps(plan))
        for text in (self.cr("plan", rd), self.cr("tree", rd)):
            self.assertIn("changes out/book.md, /elsewhere/x.md", text)
        self.assertIn("deliverable: out/book.md", self.cr("plan", rd))

    def test_nothing_finished_is_done_twice_whatever_happens_in_between(self):
        rd = self.new()
        self.launch(rd, "--plan", "--no-helpers")
        ran, said = self.run_engine(rd)
        self.assertEqual(ran, ["planner", "plan-critic:v1"], said[-600:])
        self.assertEqual({c["launch"] for c in self.calls()}, {1})       # the seat says which launch filled it
        text = self.cr("save", rd / ".runner" / "output.json", rd)
        for part in ("- a: a title (looks for everything of a kind; 2 agents who do not see each other)", "- t: t title (team of about 2, its results joined by one agent)", "- b: b title (needs a, t)", "SKILL.md section 3"):
            self.assertIn(part, text)
        self.assertRegex(text, r"cost: about [\d.]+% of a week expected, wraps up at [\d.]+%")

        # the user changes the plan: the change is in the file the next launch reads
        f = rd / "approved-plan.json"
        p = json.loads(f.read_text())
        next(s for s in p["scopes"] if s["id"] == "b")["statement"] = "b, and the exports too"
        f.write_text(json.dumps(p))
        self.assertIn("OUT OF DATE", self.cr("plan", rd))
        refused = subprocess.run([sys.executable, str(REPO / "scripts" / "crucible_run.py"), "launch", str(rd), "--approved"], capture_output=True, text=True, env=self.env)
        self.assertIn("--check", json.loads(refused.stdout)["error"])      # not under the price of another plan
        out, _ = self.launch(rd, "--check")
        ran, said = self.run_engine(rd)
        self.assertEqual((out["launch"], ran), ("check", []), said[-600:])       # it costs nothing to ask
        text = self.cr("save", rd / ".runner" / "output.json", rd)
        self.assertRegex(text, r"cost: about [\d.]+% of a week expected"); self.assertNotIn("OUT OF DATE", text)
        self.assertIn("SAY: changed after its review", text)
        self.assertIn("exports too", f.read_text())
        self.launch(rd, "--approved", "--pct", "9")
        ran1, _ = self.run_engine(rd, STAND_IN_STOP_AFTER="20")
        self.assertEqual(len(self.calls()), 20)
        st = json.loads(self.cr("status", rd))
        done, lost = st["agents_finished"], st["agents_working"]       # how many were mid-way when it stopped hangs on the machine
        silent = done + lost - 20       # started when the runner was stopped, and stopped before it could say so
        self.assertEqual((silent >= 0, lost > silent, [x["part"] for x in st["parts"]]), (True, True, ["a title", "t title", "b title"]))

        out, a = self.launch(rd, "--resume")
        self.assertEqual((out["launch"], out["finished_agents_at_hand"]), ("approved", done))
        ran2, said = self.run_engine(rd, self.here / "fresh runner")
        seen = [(c["label"], c["call"]) for c in self.calls()]
        self.assertEqual(len([k for k in set(seen) if seen.count(k) > 1]), lost - silent, "only the agents that were working when the run stopped run again")
        text = self.cr("save", self.here / "fresh runner" / "output.json", rd, "--transcript", self.here / "fresh runner")
        self.assertIn("SKILL.md section 4", text)
        self.assertEqual((rd / "answer.md").read_text().strip(), "It holds, and here is why.")
        row = json.loads((self.here / "registry.jsonl").read_text().splitlines()[-1])
        self.assertEqual((row["counts"], row["org"], row["problem"]), ({"verified": 5}, {"units": 5, "teams": 1, "tiers": 2, "blindSeats": 2}, 'Find "all" the faults in the ledger tool,'))
        tree = self.cr("tree", rd)
        for part in ("- t: t title (team of 2, its results joined by one agent; verified)", "  - t.k2: k2 title (needs t.k1; verified)"):
            self.assertIn(part, tree)

        # the same plan with another ceiling: every step is there already
        out, _ = self.launch(rd, "--continue", "--pct", "3")
        ran, _ = self.run_engine(rd, self.here / "third")
        self.assertEqual((out["launch"], ran), ("approved", []))

        # a changed request: a new plan, which is told what is finished
        (rd / "context-continue.md").write_text("Also look at the exports.")
        out, a = self.launch(rd, "--continue", "--changed")
        self.assertEqual((out["launch"], a["planOnly"], a["context"].endswith("Also look at the exports.")), ("replan", True, True))
        ck = json.loads(Path(a["continueFrom"]).read_text())
        self.assertEqual({s["id"]: s.get("final") for s in ck["scopes"]}, {k: "verified" for k in ("a", "t", "b", "t.k1", "t.k2")})

        # a close: one agent writes the best answer the finished work supports
        out, a = self.launch(rd, "--close")
        self.assertEqual((out["launch"], a["close"], "helpers" in a, "replay" in a), ("close", True, False, False))
        ran, _ = self.run_engine(rd, self.here / "closing")
        self.assertEqual(sorted(ran), ["closer", "reflector"])
        self.assertIn("status counts: verified=5", self.cr("save", self.here / "closing" / "output.json", rd))
        row = json.loads((self.here / "registry.jsonl").read_text().splitlines()[-1])      # the history knows what a stopped run was
        planned = json.loads((rd / ".launches" / "planned.json").read_text())["cost"]
        self.assertEqual((row["counts"], row["efficiency"]["budget"]["estimate"], row["efficiency"]["budget"]["not_started"]), ({"verified": 5}, planned["estimate"]["agents"], []))
        self.assertGreater(row["efficiency"]["budget"]["used"], 5)
        self.assertEqual((row["efficiency"]["budget"]["ceiling"], row["efficiency"]["budget"]["wrapped"]), (planned["ceiling"]["agents"], True))

    def test_a_pause_on_a_limit_is_no_answer_and_loses_nothing(self):
        rd = self.new()
        self.launch(rd, "--go", "--no-helpers")
        ran, _ = self.run_engine(rd, STAND_IN_FAIL="critic:a:r1")
        text = self.cr("save", rd / ".runner" / "output.json", rd)
        self.assertRegex(text, r"^PAUSED, not finished: You have hit your weekly limit\. \d+ finished agent\(s\) are kept")
        self.assertFalse((rd / "answer.md").exists())
        out, _ = self.launch(rd, "--resume")
        self.assertEqual(out["launch"], "go")
        again, _ = self.run_engine(rd, self.here / "fresh")
        self.assertEqual({x for x in again if x in ran}, {"critic:a:r1"} | {x for x in ran if ran.count(x) > 1 and x in again})
        self.assertIn("SKILL.md section 4", self.cr("save", self.here / "fresh" / "output.json", rd, "--transcript", self.here / "fresh"))

    def test_a_limit_while_the_plan_is_made_is_a_pause_too(self):
        for who, before in (("planner", 0), ("plan-critic:v1", 1)):
            rd = self.new()
            self.launch(rd, "--plan", "--no-helpers")
            self.run_engine(rd, STAND_IN_FAIL=who)
            self.assertRegex(self.cr("save", rd / ".runner" / "output.json", rd), rf"^PAUSED, not finished: You have hit your weekly limit\. {before} finished agent\(s\) are kept", who)
            self.assertFalse((rd / "approved-plan.json").exists())       # a plan nobody reviewed is not offered for approval
            self.assertEqual(self.launch(rd, "--resume")[0]["launch"], "plan")
            ran, _ = self.run_engine(rd, self.here / f"fresh {before}")
            self.assertEqual(ran, ["planner", "plan-critic:v1"][before:])

    def test_the_helper_allowance_stays_what_the_first_launch_said(self):
        b = self.here / "bin"; b.mkdir(); os.symlink(REPO / "tests" / "fake_claude.py", b / "claude")
        self.env["PATH"] = f"{b}:{self.env['PATH']}"
        rd = self.new()
        self.launch(rd, "--plan")
        self.run_engine(rd)
        self.cr("save", rd / ".runner" / "output.json", rd)
        _, a = self.launch(rd, "--approved")
        allow = a["helpers"]["allow"]
        self.assertGreater(allow, 0)
        self.assertGreater(len(self.run_engine(rd)[0]), 25)
        out, a = self.launch(rd, "--continue", "--pct", "40")
        self.assertEqual(a["helpers"]["allow"], allow)
        ran, _ = self.run_engine(rd, self.here / "two")
        self.assertEqual(ran, [])       # a solver asked in other words would run again

    def test_every_run_has_a_pool_for_trial_sessions(self):
        import crucible_helper as h, crucible_launch as cl
        b = self.here / "bin"; b.mkdir(); os.symlink(REPO / "tests" / "fake_claude.py", b / "claude")
        self.env["PATH"] = f"{b}:{self.env['PATH']}"
        rd = self.new()
        _, a = self.launch(rd, "--plan", "--no-helpers", "--trial-places", "3")
        self.assertEqual(a["trials"], {"bin": str(rd.resolve() / "bin"), "places": 3, "before": 0})
        for f in ("claude", "heavy/claude"):
            self.assertTrue(os.access(rd / "bin" / f, os.X_OK), f)
        self.run_engine(rd)
        self.cr("save", rd / ".runner" / "output.json", rd)
        # what they used before counts in a ceiling for the whole run, as the agents' tokens do
        agents = cl.drawn(rd)
        (rd / "helpers" / "trials.json").write_text(json.dumps({"count": 9, "eq": 30, "usd": 141, "minutes": 700, "waited": 5, "places": 3}))
        _, a = self.launch(rd, "--approved", "--pct", "20")
        self.assertEqual(a["trials"]["before"], 30)
        with mock.patch.object(cl, "base_factor", lambda **_: 1.0):
            self.assertAlmostEqual(cl.drawn(rd) - agents, 30 * 0.2, places=2)
        engine = (REPO / "engine" / "crucible-engine.js").read_text()
        self.assertIn(f"TRIAL_MIN = {h.TRIAL_MIN}", engine)              # one price in both
        self.assertIn(f"perAgent: {cl.PER_AGENT},", engine)
        self.assertNotIn("trials", self.launch(rd, "--close")[1])        # an ending starts nothing
        self.assertTrue((rd / "helpers" / "STOP").exists())

    def test_a_number_that_is_none_is_refused_in_plain_words(self):
        rd = self.new()
        for flag, v in (("--trial-places", "many"), ("--agents", "5%"), ("--helper-depth", "-1")):
            refused = self.cr("launch", rd, "--plan", flag, v, ok=False)
            self.assertIn(f"{flag} takes a whole number, not '{v}'", refused)
            self.assertNotIn("Traceback", refused)


if __name__ == "__main__":
    unittest.main(verbosity=1)
