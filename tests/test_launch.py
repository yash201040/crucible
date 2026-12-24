#!/usr/bin/env python3
"""Tests of the launch side (scripts/crucible_launch.py and `save`): what the engine is given, and whole runs with the real
engine and runner in which tests/stand_in_agent.py answers for the agents. No model.
    python3 tests/test_launch.py [class]"""
import json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import crucible_launch as cl      # noqa: E402
import crucible_run as cr         # noqa: E402

RUN = str(REPO / "scripts" / "crucible_run.py")
ASKED = '# Not a heading\nFind "all" the faults in the ledger tool,\nand say `why`. Costs ${5} \\ 10%.\u2028Second line.'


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

    def meter(self, used, hours):
        (self.here / "meter.json").write_text(json.dumps({"week": used, "resetsAt": iso(time.time() + hours * 3600), "at": iso(time.time())}))


class Arguments(Base):
    def test_a_new_run_stays_out_of_the_projects_commits(self):
        subprocess.run(["git", "init", "-q"], cwd=self.work, check=True)
        rd = self.new()
        self.assertNotEqual(rd, self.new())           # also within one second
        self.assertEqual((self.work / ".git" / "info" / "exclude").read_text().count(".crucible/"), 1)
        self.assertEqual(rd.parent, self.work / ".crucible" / "runs")
        self.assertRegex(rd.name, r"^\d{8}-\d{6}-find-the-faults$")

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
        rec.write_text(json.dumps({**json.loads(rec.read_text()), "version": "v0.1"}))
        out, a = self.launch(rd, "--plan")
        self.assertIn("this run keeps the engine it started with (v0.1)", out["notes"][0])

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
        self.assertRegex(a["allowance"], r"about 35\.5% of a week, which lapses in 20 hours\. That is room, not a target\.")
        self.assertEqual(json.loads(self.cr("week"))["used"], 61.5)
        self.meter(61.5, -1)                              # that week is over: the reading says nothing about the new one
        _, a = self.launch(rd, "--plan")
        self.assertNotIn("maxPct", a)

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
        self.launch(rd, "--approved", "--pct", "9")
        ran1, _ = self.run_engine(rd, STAND_IN_STOP_AFTER="20")
        self.assertEqual(len(self.calls()), 20)
        st = json.loads(self.cr("status", rd))
        done, lost = st["agents_finished"], st["agents_working"]       # how many were mid-way when it stopped hangs on the machine
        self.assertEqual((done + lost, lost > 0, [x["part"] for x in st["parts"]]), (20, True, ["a title", "t title", "b title"]))

        out, a = self.launch(rd, "--resume")
        self.assertEqual((out["launch"], out["finished_agents_reused"]), ("approved", done))
        ran2, said = self.run_engine(rd, self.here / "fresh runner")
        seen = [(c["label"], c["call"]) for c in self.calls()]
        self.assertEqual(len([k for k in set(seen) if seen.count(k) > 1]), lost, "only the agents that were working when the run stopped run again")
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
        self.assertIn("closed from checkpoint", self.cr("save", self.here / "closing" / "output.json", rd))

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


if __name__ == "__main__":
    unittest.main(verbosity=1)
