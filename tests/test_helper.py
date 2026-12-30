#!/usr/bin/env python3
"""Tests of helper sessions (scripts/crucible_helper.py): counted, capped, recorded and always closed. No model: the
`claude` command is replaced by tests/fake_claude.py.
    python3 tests/test_helper.py"""
import json, os, shlex, shutil, signal, subprocess, sys, tempfile, time, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import crucible_helper as h       # noqa: E402

HELPER = str(REPO / "scripts" / "crucible_helper.py")
FAKE = str(REPO / "tests" / "fake_claude.py")
LONG = "This task is long enough to be accepted as a real handoff to a helper. "


def alive(pid):
    try:
        os.kill(int(pid), 0); return True
    except Exception:
        return False


class Base(unittest.TestCase):
    cfg = {}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = Path(self.tmp.name).resolve() / "run"
        (self.run_dir / "helpers").mkdir(parents=True)
        os.chmod(FAKE, 0o755)
        (self.run_dir / "helpers" / "config.json").write_text(json.dumps({"claude": FAKE, "allow": 5, "depth_max": 2, **self.cfg}))
        here = Path(self.tmp.name)
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith("CRUCIBLE_")}, "CRUCIBLE_HELPER_ANCHOR": "0", "CRUCIBLE_HELPER_PROJECTS": str(here / "projects"),
                    "CRUCIBLE_PROJECTS": str(here / "projects"), "CRUCIBLE_REGISTRY": str(here / "registry.jsonl"), "CRUCIBLE_LOCAL": str(here / "local"), "CRUCIBLE_METER": str(here / "meter.json")}

    def tearDown(self):
        h.reap(self.run_dir, "test over")
        self.tmp.cleanup()

    def task(self, text, name="t.md"):
        p = Path(self.tmp.name) / name
        p.write_text(LONG + text)
        return str(p)

    def call(self, *args, env=None, timeout=60):
        return subprocess.run([sys.executable, HELPER, *args], capture_output=True, text=True, env=env or self.env, timeout=timeout)

    def start(self, text, owner="solver:s1:r1", *extra, env=None):
        r = self.call("start", "--run", str(self.run_dir), "--owner", owner, "--task-file", self.task(text), *extra, env=env)
        return (r.stdout.split()[1] if r.returncode == 0 else None), r

    def rec(self, hid):
        return h.record(self.run_dir, hid)

    def until(self, cond, seconds=20):
        end = time.time() + seconds
        while time.time() < end:
            if cond():
                return True
            time.sleep(0.1)
        return False


class Handoff(Base):
    def test_a_helper_runs_and_its_handoff_comes_back_with_its_cost(self):
        r = self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:ok"), "--model", "haiku", "--effort", "low")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("helper h001: done (haiku@low", r.stdout)
        self.assertIn("1. Answer: done.", r.stdout)
        self.assertIn("unverified material", r.stdout)
        rec = self.rec("h001")
        self.assertEqual((rec["status"], rec["owner"], rec["depth"], rec["parent"], rec["collected"]), ("done", "solver:s1:r1", 1, None, True))
        self.assertAlmostEqual(rec["cost_usd"], 0.47)
        self.assertAlmostEqual(rec["eq"], 0.1, places=3)                      # 0.47 USD against 4.7 for an average agent
        self.assertEqual(rec["usage"]["claude-haiku-5-5"]["read"], 200000)
        d = self.run_dir / "helpers" / "h001"
        self.assertTrue(all((d / f).exists() for f in ("task.md", "prompt.md", "result.md", "record.json")))
        self.assertIn("FAKE:ok", (d / "task.md").read_text())

    def test_the_session_is_started_headless_without_the_tools_that_start_agents(self):
        self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:ok"))
        got = json.loads((self.run_dir / "helpers" / "h001" / "fake-argv.json").read_text())
        a = got["argv"]
        self.assertEqual(a[a.index("--disallowedTools") + 1], "Agent,Workflow")
        self.assertIn("-p", a)
        self.assertEqual(a[a.index("--effort") + 1], "medium")
        self.assertNotIn("CLAUDECODE", got["env"])
        self.assertEqual(got["env"]["CRUCIBLE_HELPER_ID"], "h001")
        self.assertNotIn("--permission-mode", a)

    def test_a_helper_has_code_mode_when_the_user_has_it_on(self):
        name = "CLAUDE_CODE_EXPERIMENTAL_CODE_MODE"
        for hid, value in (("h001", "1"), ("h002", "0"), ("h003", None)):
            env = {k: v for k, v in self.env.items() if k != name}
            self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:ok"), env={**env, name: value} if value else env)
            a = json.loads((self.run_dir / "helpers" / hid / "fake-argv.json").read_text())["argv"]
            self.assertEqual([json.loads(a[i + 1]) for i, x in enumerate(a) if x == "--settings"], [{"env": {name: "1"}}] if value == "1" else [])

    def test_a_started_helper_is_collected_later_and_unread_ones_are_counted(self):
        a, _ = self.start("FAKE:ok")
        b, _ = self.start("FAKE:ok")
        self.assertTrue(self.until(lambda: all(self.rec(x)["status"] == "done" for x in (a, b))))      # the first may end after the second
        self.assertEqual(h.summary(self.run_dir)["unread"], 2)
        r = self.call("wait", a, "--run", str(self.run_dir))
        self.assertIn(f"helper {a}: done", r.stdout)
        self.assertEqual(h.summary(self.run_dir)["unread"], 1)
        r = self.call("close", "--run", str(self.run_dir), "--owner", "solver:s1:r1")
        self.assertIn(f"You never read the handoff of {b}", r.stdout)

    def test_waiting_gives_up_politely_while_the_helper_goes_on(self):
        a, _ = self.start("FAKE:sleep=4")
        r = self.call("wait", a, "--run", str(self.run_dir), "--wait-minutes", "0.01")
        self.assertIn("still", r.stdout)
        r = self.call("wait", a, "--run", str(self.run_dir), "--wait-minutes", "1")
        self.assertIn(f"helper {a}: done", r.stdout)


class Refusals(Base):
    cfg = {"per_owner": 2}

    def refused(self, r, code):
        self.assertEqual(r.returncode, 3, r.stdout)
        self.assertIn(f"helper refused ({code})", r.stdout)
        self.assertIn("Do this work yourself", r.stdout)

    def test_only_the_solving_side_may_own_a_helper(self):
        for owner in ("critic:s1:r1", "debunk:s1:0", "referee:s1", ""):
            self.refused(self.start("FAKE:ok", owner)[1], "role")
        self.assertEqual(h.summary(self.run_dir)["refused_by"], {"role": 4})

    def test_a_thin_task_a_wrong_model_and_effort_max_are_refused(self):
        p = Path(self.tmp.name) / "thin.md"; p.write_text("look around")
        self.refused(self.call("start", "--run", str(self.run_dir), "--owner", "solver:a:r1", "--task-file", str(p)), "task")
        self.refused(self.start("FAKE:ok", "solver:a:r1", "--model", "fable")[1], "model")
        self.refused(self.start("FAKE:ok", "solver:a:r1", "--effort", "max")[1], "effort")
        self.refused(self.start("FAKE:ok", "solver:a:r1", "--effort", "xhigh")[1], "effort")

    def test_one_owner_gets_only_so_many(self):
        self.assertTrue(self.start("FAKE:ok")[0]); self.assertTrue(self.start("FAKE:ok")[0])
        self.refused(self.start("FAKE:ok")[1], "count")
        self.assertTrue(self.start("FAKE:ok", "solver:s2:r1")[0])              # another agent has its own count

    def test_the_allowance_of_the_run_holds(self):
        (self.run_dir / "helpers" / "config.json").write_text(json.dumps({"claude": FAKE, "allow": 0.25, "per_owner": 9}))
        a, _ = self.start("FAKE:usd=0.94")                                      # 0.2 of an average agent
        self.assertTrue(self.until(lambda: self.rec(a)["status"] == "done"))
        self.refused(self.start("FAKE:ok")[1], "allowance")                     # 0.2 used + 0.1 held would pass 0.25
        s = h.summary(self.run_dir)
        self.assertEqual((s["weighted_agents"], s["allowance"], s["allowance_used"]), (0.2, 0.25, 0.8))

    def test_what_is_held_for_helpers_still_working_counts(self):
        (self.run_dir / "helpers" / "config.json").write_text(json.dumps({"claude": FAKE, "allow": 0.25, "per_owner": 9}))
        self.assertTrue(self.start("FAKE:sleep=5")[0]); self.assertTrue(self.start("FAKE:sleep=5")[0])
        self.refused(self.start("FAKE:ok")[1], "allowance")

    def test_the_figures_of_the_engine_set_the_limits_and_the_allowance_only_grows(self):
        os.remove(self.run_dir / "helpers" / "config.json")
        env = {**self.env, "PATH": f"{Path(self.tmp.name)}:{self.env['PATH']}"}
        os.symlink(FAKE, Path(self.tmp.name) / "claude")
        self.assertTrue(self.start("FAKE:ok", "solver:s1:r1", "--allow", "3.5", "--depth-max", "3", env=env)[0])
        self.assertTrue(self.start("FAKE:ok", "solver:s1:r1", "--allow", "1", "--depth-max", "3", env=env)[0])
        c = json.loads((self.run_dir / "helpers" / "config.json").read_text())
        self.assertEqual((c["allow"], c["depth_max"]), (3.5, 3))


class Nesting(Base):
    def test_a_helper_starts_a_helper_and_both_are_recorded_under_the_same_owner(self):
        r = self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:nest=FAKE:ok"))
        self.assertIn("NESTED:", r.stdout)
        self.assertIn("helper h002: done", r.stdout)
        a, b = self.rec("h001"), self.rec("h002")
        self.assertEqual((a["depth"], b["depth"], b["parent"], b["owner"]), (1, 2, "h001", "solver:s1:r1"))
        self.assertLessEqual(b["deadline"], a["deadline"])                      # it cannot outlive the one that started it
        s = h.summary(self.run_dir)
        self.assertEqual((s["count"], s["max_depth"], s["by_depth"]), (2, 2, {"1": 1, "2": 1}))
        self.assertAlmostEqual(s["weighted_agents"], 0.2)

    def test_the_last_level_is_told_to_work_alone_and_is_refused_if_it_tries(self):
        r = self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:nest=FAKE:nest=FAKE:ok"))
        self.assertIn("helper h002: done", r.stdout)
        self.assertIn("I was told to do all of the work myself", (self.run_dir / "helpers" / "h002" / "result.md").read_text())
        self.assertIn("Do all of the work yourself.", (self.run_dir / "helpers" / "h002" / "prompt.md").read_text())
        self.assertIn("End only processes you started yourself, by their number", (self.run_dir / "helpers" / "h002" / "prompt.md").read_text())      # the office does not see a helper
        env = {**self.env, "CRUCIBLE_HELPER_ID": "h002", "CRUCIBLE_HELPER_RUN": str(self.run_dir), "CRUCIBLE_HELPER_DEPTH": "2", "CRUCIBLE_HELPER_OWNER": "solver:s1:r1"}
        r = self.call("run", "--task-file", self.task("FAKE:ok"), env=env)
        self.assertEqual(r.returncode, 3); self.assertIn("helper refused (depth)", r.stdout)

    def test_the_depth_is_the_runs_to_set(self):
        (self.run_dir / "helpers" / "config.json").write_text(json.dumps({"claude": FAKE, "allow": 5, "depth_max": 4}))
        r = self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:nest=FAKE:nest=FAKE:nest=FAKE:ok"))
        self.assertEqual(h.summary(self.run_dir)["by_depth"], {"1": 1, "2": 1, "3": 1, "4": 1}, r.stdout)


class WorkingAtOnce(Base):
    cfg = {"slots": 2, "per_owner": 9}

    def test_no_more_than_the_slots_of_a_level_work_at_once(self):
        ids = [self.start("FAKE:sleep=2")[0] for _ in range(5)]
        peak, end = 0, time.time() + 30
        while time.time() < end and any(self.rec(i)["status"] in h.LIVE for i in ids):
            peak = max(peak, sum(1 for i in ids if self.rec(i)["status"] == "running"))
            time.sleep(0.05)
        self.assertEqual(peak, 2)
        self.assertTrue(all(self.rec(i)["status"] == "done" for i in ids))


class Closing(Base):
    cfg = {"per_owner": 9}

    def test_a_helper_past_its_time_is_ended_and_its_notes_are_handed_over(self):
        a, _ = self.start("FAKE:notes", "solver:s1:r1", "--minutes", "0.05")
        r = self.call("wait", a, "--run", str(self.run_dir), "--wait-minutes", "1")
        self.assertIn(f"helper {a}: timed_out", r.stdout)
        self.assertIn("notes.md", r.stdout); self.assertIn("Do not start the same task again", r.stdout)
        self.assertIsNone(self.rec(a)["pid"])

    def test_closing_ends_the_session_and_everything_it_started(self):
        a, _ = self.start("FAKE:child")
        pidfile = self.run_dir / "helpers" / a / "child.pid"
        self.assertTrue(self.until(pidfile.exists))
        child, session = int(pidfile.read_text()), self.rec(a)["pid"]
        self.assertTrue(alive(child) and alive(session))
        r = self.call("close", "--run", str(self.run_dir), "--owner", "solver:s1:r1")
        self.assertIn("1 still running, now stopped", r.stdout)
        self.assertEqual(self.rec(a)["status"], "stopped")
        self.assertTrue(self.until(lambda: not alive(child) and not alive(session), 10))

    def test_a_stopped_run_ends_every_helper_and_starts_no_more_until_it_is_opened_again(self):
        ids = [self.start("FAKE:sleep=60", f"solver:s{i}:r1")[0] for i in range(3)]
        self.assertTrue(self.until(lambda: all(self.rec(i)["status"] == "running" for i in ids)))
        pids = [self.rec(i)["pid"] for i in ids]
        self.assertEqual(json.loads(self.call("reap", str(self.run_dir), "--why", "the user stopped the run").stdout)["stopped"], 3)
        self.assertTrue(all(self.rec(i)["status"] == "stopped" for i in ids))
        self.assertTrue(self.until(lambda: not any(alive(p) for p in pids), 10))
        self.assertEqual(h.summary(self.run_dir)["still_alive"], 0)
        _, r = self.start("FAKE:ok"); self.assertIn("helper refused (stopped)", r.stdout)
        self.assertIn("cmd", json.loads(self.call("open", str(self.run_dir)).stdout))
        self.assertTrue(self.start("FAKE:ok")[0])

    def test_when_the_session_that_asked_is_gone_the_helper_is_ended(self):
        owner = subprocess.Popen(["sleep", "600"])
        a, _ = self.start("FAKE:sleep=60", env={**self.env, "CRUCIBLE_HELPER_ANCHOR": str(owner.pid)})
        self.assertTrue(self.until(lambda: self.rec(a)["status"] == "running"))
        owner.kill(); owner.wait()
        self.assertTrue(self.until(lambda: self.rec(a)["status"] == "orphaned"))

    def test_stopping_a_helper_stops_the_one_it_started(self):
        a, _ = self.start("FAKE:nest=FAKE:sleep=60")
        self.assertTrue(self.until(lambda: (self.rec("h002") or {}).get("status") == "running"))
        self.call("close", "--run", str(self.run_dir), "--owner", "solver:s1:r1")
        self.assertEqual((self.rec("h001")["status"], self.rec("h002")["status"]), ("stopped", "stopped"))

    def test_a_helper_whose_supervisor_died_is_found_and_ended(self):
        a, _ = self.start("FAKE:sleep=60")
        self.assertTrue(self.until(lambda: self.rec(a)["status"] == "running"))
        rec = self.rec(a)
        os.kill(rec["sup_pid"], signal.SIGKILL)
        self.assertTrue(self.until(lambda: not alive(rec["sup_pid"])))
        time.sleep(3.2)
        json.loads(self.call("status", str(self.run_dir)).stdout)
        self.assertEqual(self.rec(a)["status"], "orphaned")
        self.assertTrue(self.until(lambda: not alive(rec["pid"]), 10))


    def test_a_number_that_belongs_to_another_program_by_now_is_left_alone(self):
        other, dead = subprocess.Popen(["sleep", "60"], start_new_session=True), subprocess.Popen(["true"]); dead.wait()
        try:
            for i, sup in ((1, dead.pid), (2, other.pid)):       # after a crash and a restart: its supervisor is gone, or that number too is another program's
                d = self.run_dir / "helpers" / f"h00{i}"; d.mkdir()
                (d / "record.json").write_text(json.dumps({"id": f"h00{i}", "owner": "solver:s1:r1", "status": "running", "created": time.time() - 9e4, "session": "0000-1111", "sup_pid": sup, "pid": other.pid, "model": "sonnet", "effort": "low"}))
            self.call("status", str(self.run_dir))
            self.assertEqual([self.rec(f"h00{i}")["status"] for i in (1, 2)], ["orphaned", "orphaned"])
            self.assertIsNone(other.poll())
        finally:
            other.kill(); other.wait()


class Failures(Base):
    cfg = {"per_owner": 9}

    def test_a_failed_session_is_reported_and_charged_what_it_used(self):
        r = self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:fail"))
        self.assertIn("helper h001: failed", r.stdout); self.assertIn("something broke", r.stdout)
        r = self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:turns"))
        self.assertIn("helper h002: out_of_turns", r.stdout)
        self.assertAlmostEqual(self.rec("h002")["eq"], 0.1, places=3)

    def test_an_answer_before_the_last_turn_is_handed_over_too(self):
        r = self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:followup"))
        self.assertIn("1. Answer: the long answer.\n\nThe test run has ended, nothing changes.", r.stdout)

    def test_after_a_usage_limit_no_helper_starts_for_a_while(self):
        r = self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:limit"))
        self.assertIn("helper h001: limit", r.stdout)
        _, r = self.start("FAKE:ok"); self.assertIn("helper refused (limit)", r.stdout)

    def test_a_killed_session_is_charged_from_its_transcript(self):
        a, _ = self.start("FAKE:sleep=60", "solver:s1:r1", "--model", "sonnet")
        self.assertTrue(self.until(lambda: self.rec(a)["status"] == "running"))
        t = Path(self.tmp.name) / "projects" / "some-folder"; t.mkdir(parents=True)
        line = {"type": "assistant", "message": {"id": "m1", "model": "claude-sonnet-5-5", "usage": {"input_tokens": 0, "output_tokens": 20000, "cache_read_input_tokens": 4000000, "cache_creation_input_tokens": 400000}}}
        (t / f"{self.rec(a)['session']}.jsonl").write_text(json.dumps(line) + "\n" + json.dumps(line) + "\n")   # the same message twice counts once
        self.call("close", "--run", str(self.run_dir), "--owner", "solver:s1:r1")
        rec = self.rec(a)
        self.assertEqual(rec["status"], "stopped")
        self.assertAlmostEqual(rec["cost_usd"], 0.02 * 10 + 4 * 0.10 + 0.4 * 2.5, places=3)
        self.assertTrue(rec["transcript"].endswith(".jsonl"))


class InTheRun(Base):
    """The run's own bookkeeping (scripts/crucible_run.py) opens, closes and counts helpers."""
    cfg = {"per_owner": 9}

    def run_py(self, *args, env=None):
        return subprocess.run([sys.executable, str(REPO / "scripts" / "crucible_run.py"), *args], capture_output=True, text=True, env=env or self.env, timeout=120)

    def launched(self, *flags, env):
        """The engine arguments of a launch with these flags."""
        (self.run_dir / "request.md").write_text("Find the faults.")
        r = self.run_py("launch", str(self.run_dir), "--plan", *flags, env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = Path(json.loads(r.stdout)["workflow"]["args"]["launch"]).read_text()
        return json.loads(text[text.index("\nreturn ") + 8:])

    def test_a_launch_passes_the_launcher_and_lifts_an_earlier_stop(self):
        bindir = Path(self.tmp.name) / "bin"; bindir.mkdir(); os.symlink(FAKE, bindir / "claude")
        env = {**self.env, "PATH": f"{bindir}:{self.env['PATH']}"}
        os.remove(self.run_dir / "helpers" / "config.json")
        h.reap(self.run_dir, "an earlier stop")
        self.assertTrue((self.run_dir / "helpers" / "STOP").exists())
        out = self.launched(env=env)
        self.assertTrue(shlex.split(out["helpers"]["cmd"])[-1].endswith("crucible_helper.py"))
        self.assertNotIn("depthMax", out["helpers"])
        self.assertFalse((self.run_dir / "helpers" / "STOP").exists())
        self.assertEqual(self.launched("--helper-depth", "4", env=env)["helpers"]["depthMax"], 4)
        self.assertNotIn("helpers", self.launched("--no-helpers", env=env))
        self.assertNotIn("helpers", json.loads(self.run_py("stage", str(self.run_dir), "crucible-evolve.js", env=env).stdout))

    def test_a_machine_without_the_command_gets_no_helpers(self):
        os.remove(self.run_dir / "helpers" / "config.json")
        env = {**self.env, "PATH": "/usr/bin:/bin"}
        self.assertNotIn("helpers", self.launched(env=env))

    def test_the_checkpoint_of_a_stopped_run_ends_its_helpers(self):
        a, _ = self.start("FAKE:sleep=60")
        self.assertTrue(self.until(lambda: self.rec(a)["status"] == "running"))
        pid = self.rec(a)["pid"]
        r = self.run_py("checkpoint", str(self.run_dir))
        self.assertIn("helper sessions stopped: 1", r.stdout, r.stdout + r.stderr)
        self.assertEqual(self.rec(a)["status"], "stopped")
        self.assertTrue(self.until(lambda: not alive(pid), 10))

    def test_the_efficiency_log_and_the_digest_count_them(self):
        import crucible_run as cr, crucible_review as rv
        self.call("run", "--run", str(self.run_dir), "--owner", "solver:s1:r1", "--task-file", self.task("FAKE:nest=FAKE:ok"))
        self.start("FAKE:ok", "critic:s1:r1")
        hs = h.summary(self.run_dir)
        self.assertEqual((hs["count"], hs["max_depth"], hs["refused"], hs["unread"], hs["still_alive"], hs["done_share"]), (2, 2, 1, 0, 0, 1.0))
        d = {"name": "x", "run": "r", "helpers": {**hs, "share_of_agents": 0.02}}
        md = rv.digest_md(d)
        self.assertIn("## Helpers", md); self.assertIn("2 helper session(s) under 1 solver(s), deepest level 2", md)
        self.assertIn("none started", rv.digest_md({"name": "x", "run": "r"}))
        self.assertEqual((rv.METRICS["helpers.done_share"](d), rv.METRICS["helpers.unread"](d), rv.METRICS["helpers.still_alive"](d)), (1.0, 0, 0))
        self.assertIsNone(rv.METRICS["helpers.done_share"]({}))
        self.assertIn("crucible_helper", cr.build_efficiency.__code__.co_names + cr.save.__code__.co_names)


CLAUDE = """#!/usr/bin/env python3
import json, os, signal, subprocess, sys, time
from datetime import datetime, timezone
a = sys.argv[1:]
if "-p" not in a:
    print("version 9"); sys.exit(0)
if "--file" in a:
    print(open(a[a.index("--file") + 1]).read()); sys.exit(0)
word = sys.stdin.read().split()
log = open(os.environ["FAKE_LOG"], "a", buffering=1)
sid = a[a.index("--session-id") + 1] if "--session-id" in a else next((a[a.index(x) + 1] for x in ("--resume", "-r") if x in a), None)
log.write(f"start {time.time()}\\n")
def off(n, f):
    log.write(f"told {n}\\n"); log.write(f"end {time.time()}\\n"); sys.exit(7)
signal.signal(signal.SIGTERM, off)
if "nest" in word:
    subprocess.run(["claude", "-p"], input="nap 0.1", text=True, check=True)
time.sleep(float(word[word.index("nap") + 1]) if "nap" in word else 0)
if sid and "silent" not in word:
    d = os.path.join(os.environ["CRUCIBLE_HELPER_PROJECTS"], "x"); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, sid + ".jsonl"), "a") as f:
        f.write(json.dumps({"type": "assistant", "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                            "message": {"id": f"m{time.time()}", "model": "claude-opus-5-6", "usage": {"input_tokens": 0, "output_tokens": 235000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}) + "\\n")
log.write(f"end {time.time()}\\n")
print("said:", " ".join(word), "|", " ".join(x for x in a if x != sid)); print("a warning", file=sys.stderr)
sys.exit(3 if "fail" in word else 0)
"""


class Trials(Base):
    """Sessions a part starts to try out what it makes: the caller's own, with a place on the machine and a record."""

    def setUp(self):
        super().setUp()
        here = Path(self.tmp.name).resolve()
        (here / "real").mkdir()
        (here / "real" / "claude").write_text(CLAUDE)
        (here / "real" / "claude").chmod(0o755)
        self.log = here / "log.txt"
        (here / "tools").mkdir()
        (here / "tools" / "python3").symlink_to(sys.executable)
        plain = os.pathsep.join([str(here / "tools"), "/usr/bin", "/bin"])
        self.assertIsNone(shutil.which("claude", path=plain))      # nothing here may ever reach the real program behind the fake one
        self.env.update({"PATH": f"{here / 'real'}{os.pathsep}{plain}", "CRUCIBLE_PLACES": str(here / "places"), "FAKE_LOG": str(self.log)})

    def pool(self, n=None):
        code = f"import sys, json; sys.path.insert(0, {str(REPO / 'scripts')!r}); import crucible_helper as h; print(json.dumps(h.open_pool({str(self.run_dir)!r}, {n!r})))"
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.told = json.loads(r.stdout)
        return self.told

    def path(self, heavy=False):
        return f"{self.told['bin']}{'/heavy' if heavy else ''}{os.pathsep}{self.env['PATH']}"

    def trial(self, text, *args, heavy=False, env=None):
        p = subprocess.Popen(["claude", "-p", *args], start_new_session=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env={**self.env, "PATH": self.path(heavy), **(env or {})})
        p.stdin.write(text); p.stdin.close()
        self.addCleanup(lambda: (p.stdout.close(), p.stderr.close()))
        return p

    def recorded(self, n):
        """The record of a session comes a moment after its end: what is known once there are n of them, and each one's own line."""
        self.assertTrue(self.until(lambda: h.trials(self.run_dir).get("count") == n), h.trials(self.run_dir))
        return h.trials(self.run_dir), [json.loads(l) for l in (self.run_dir / "helpers" / "trials.jsonl").read_text().splitlines()]

    def at_work(self, n=1):
        self.assertTrue(self.until(lambda: self.log.exists() and self.log.read_text().count("start") == n))
        time.sleep(0.3)

    def most_at_once(self):
        t = [(float(l.split()[1]), 1 if l.startswith("start") else -1) for l in self.log.read_text().splitlines() if not l.startswith("told")]
        n = top = 0
        for _, d in sorted(t):
            n += d; top = max(top, n)
        return top

    def test_it_is_the_same_command_with_a_record(self):
        self.pool()
        self.assertEqual(self.told["before"], 0)
        p = self.trial("hello there fail", "--model", "opus")
        self.assertEqual((p.stdout.read(), p.stderr.read(), p.wait()), ("said: hello there fail | --session-id -p --model opus\n", "a warning\n", 3))
        t, (one,) = self.recorded(1)
        self.assertAlmostEqual(t["usd"], 4.7, places=2)          # 235,000 output tokens of Opus at 20 USD a million
        self.assertAlmostEqual(t["eq"], 1.07, places=2)          # and 0.21% of a week, where an average agent of a run takes 0.2%
        self.assertEqual((one["models"], one["cwd"], "stopped" in one, "estimated" in one), (["claude-opus-5-6"], os.getcwd(), False, False))
        self.assertEqual(self.pool()["before"], t["eq"])         # the next launch knows what was used before it

    def test_what_is_no_trial_goes_straight_through(self):
        self.pool()
        r = subprocess.run(["claude", "--version"], capture_output=True, text=True, env={**self.env, "PATH": self.path()})
        self.assertEqual((r.stdout, r.returncode, h.trials(self.run_dir)), ("version 9\n", 0, {}))

    def test_the_caller_has_the_session_itself(self):
        self.pool()
        r = subprocess.run(["bash", "-c", "claude -p --file <(echo from a pipe)"], stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**self.env, "PATH": self.path()})
        self.assertEqual((r.stdout.strip(), r.stderr, r.returncode), ("from a pipe", "", 0))
        (Path(self.tmp.name) / "real" / "claude").write_text("#!/bin/sh\nkill -PIPE $$\necho still here\n")      # a signal python ignores for itself
        r = subprocess.run(["claude", "-p"], stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**self.env, "PATH": self.path()})
        self.assertEqual((r.stdout, r.returncode), ("", -signal.SIGPIPE))
        self.recorded(2)

    def test_a_session_that_goes_on_is_charged_for_what_is_new(self):
        self.pool()
        old = Path(self.env["CRUCIBLE_HELPER_PROJECTS"]) / "x"
        old.mkdir(parents=True)
        for i, flag in enumerate(("--resume", "-r")):
            (old / f"abc{i}.jsonl").write_text(json.dumps({"type": "assistant", "timestamp": "2026-01-01T00:00:00.000Z", "message": {"id": "old", "model": "claude-opus-5-6", "usage": {"output_tokens": 9000000}}}) + "\n")
            self.assertEqual(self.trial("more", flag, f"abc{i}").wait(), 0)
            self.assertAlmostEqual(self.recorded(i + 1)[0]["usd"], 4.7 * (i + 1), places=2)
        self.assertEqual(self.trial("silent", "--no-session-persistence").wait(), 0)      # nothing to read: a start and its minutes
        one = self.recorded(3)[1][2]
        self.assertTrue(one["estimated"])
        self.assertAlmostEqual(one["eq"], h.TRIAL_START + one["minutes"] * h.TRIAL_MIN, places=3)

    def test_its_price_has_the_agents_it_started_and_the_dearer_hour_of_cache(self):
        d = Path(self.env["CRUCIBLE_HELPER_PROJECTS"]) / "x" / "s1" / "subagents" / "workflows" / "wf_1"
        d.mkdir(parents=True)
        line = lambda i, u: json.dumps({"type": "assistant", "timestamp": "2026-12-30T00:00:00.000Z", "message": {"id": i, "model": "claude-opus-5-6", "usage": u}}) + "\n"
        (d.parent.parent.parent.parent / "s1.jsonl").write_text(line("a", {"output_tokens": 1000}))
        (d.parent.parent / "agent-1.jsonl").write_text(line("b", {"output_tokens": 20000}))
        (d / "agent-2.jsonl").write_text(line("c", {"output_tokens": 300000, "cache_creation_input_tokens": 500000, "cache_creation": {"ephemeral_1h_input_tokens": 400000}}))
        old, os.environ["CRUCIBLE_HELPER_PROJECTS"] = os.environ.get("CRUCIBLE_HELPER_PROJECTS"), self.env["CRUCIBLE_HELPER_PROJECTS"]
        try:
            u = h._usage_from_transcript("s1")
        finally:
            os.environ.pop("CRUCIBLE_HELPER_PROJECTS") if old is None else os.environ.update(CRUCIBLE_HELPER_PROJECTS=old)
        self.assertEqual((u["claude-opus-5-6"]["out"], u["claude-opus-5-6"]["write_1h"]), (321000, 400000))
        new, out, write, _ = h.DEFAULTS["prices"]["opus"]
        self.assertAlmostEqual(h._usd(u, h.DEFAULTS["prices"]), (321000 * out + 100000 * write + 400000 * 2 * new) / 1e6)

    def test_all_parts_share_the_places_and_nobody_is_refused(self):
        self.assertEqual(self.pool(2)["places"], 2)
        ps = [self.trial("nap 0.7") for _ in range(5)]
        self.assertEqual([p.wait(timeout=60) for p in ps], [0] * 5)
        self.assertEqual(self.most_at_once(), 2)
        self.assertGreater(max(x["waited"] for x in self.recorded(5)[1]), 0)

    def test_one_that_builds_or_tests_takes_the_room_of_four_or_all_there_is(self):
        self.pool(8)
        ps = [self.trial("nap 0.6", heavy=True) for _ in range(4)]
        self.assertEqual([p.wait(timeout=60) for p in ps], [0] * 4)
        self.assertEqual(self.most_at_once(), 2)
        self.pool(2)
        self.assertEqual(self.trial("nap 0.1", heavy=True).wait(timeout=30), 0)
        self.assertTrue(self.recorded(5)[1][4]["heavy"])

    def test_a_session_started_by_a_trial_does_not_wait_for_it(self):
        self.pool(1)
        self.assertEqual(self.trial("nest").wait(timeout=30), 0)
        self.recorded(2)

    def test_a_run_started_from_a_trial_has_a_pool_of_its_own(self):
        self.env["PATH"] = f"{self.pool()['bin']}{os.pathsep}{self.env['PATH']}"
        self.run_dir = self.run_dir.parent / "inner"
        self.pool()
        self.assertEqual(self.trial("hi").wait(timeout=30), 0)
        self.recorded(1)
        self.assertEqual(h.trials(self.run_dir.parent / "run"), {})
        for how in ("exec ", ""):                                # one that leads back to the stand-in, and nothing else is there
            (Path(self.tmp.name) / "real" / "claude").write_text(f"#!/bin/sh\n{how}{self.told['bin']}/claude \"$@\"\n")
            r = self.trial("hi")
            self.assertEqual((r.wait(timeout=20), r.stderr.read().count("calls the stand-in of the run again")), (127, 1), how)

    def test_a_script_of_that_name_in_front_of_the_program_is_part_of_one_session(self):
        wrap = Path(self.tmp.name).resolve() / "wrap"
        wrap.mkdir()
        self.env["PATH"] = f"{wrap}{os.pathsep}{self.env['PATH']}"
        for i, (how, flags) in enumerate((('"$d/claude" "$@"; exit $?', []), ('exec "$d/claude" "$@"', []), ('"$d/claude" --verbose "$@"; exit $?', ["--no-session-persistence"])), 1):      # it runs the next one in PATH, or becomes it
            (wrap / "claude").write_text(f'#!/bin/bash\nIFS=:; for d in $PATH; do [ "$d" != {wrap} ] && [ -x "$d/claude" ] && {{ unset IFS; {how}; }}; done\n')
            (wrap / "claude").chmod(0o755)
            self.pool(1)
            p = self.trial("hi nest" if i == 1 else "hi", *flags)      # nest: and the session itself starts another one
            self.assertEqual((p.wait(timeout=30), p.stdout.read().split("said: hi")[1:] != []), (0, True))
            self.recorded(i + 1)
        time.sleep(0.6)
        self.assertEqual(h.trials(self.run_dir)["count"], 4)

    def test_a_trial_with_an_environment_of_its_own_finds_the_program(self):
        self.pool()
        env = {"PATH": f"{self.told['bin']}{os.pathsep}/usr/bin{os.pathsep}/bin", **{k: self.env[k] for k in ("CRUCIBLE_PLACES", "CRUCIBLE_HELPER_PROJECTS", "FAKE_LOG")}}
        r = subprocess.run(["claude", "-p"], input="hi", capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual((r.stdout[:8], r.returncode), ("said: hi", 0), r.stderr)
        self.assertEqual(self.recorded(1)[0]["usd"], 4.7)

    def test_a_session_is_known_by_its_flags_and_a_command_is_none(self):
        self.pool()
        (Path(self.tmp.name) / "real" / "claude").write_text("#!/bin/sh\necho \"$*\"\n")
        said = lambda *a: subprocess.run(["claude", *a], stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**self.env, "PATH": self.path()}, timeout=30).stdout.strip()
        for a in (["mcp", "add", "x", "npx", "-p", "pkg"], ["mcp", "add", "x", "--", "npx", "-p", "pkg"], ["-c"], ["explain", "--", "-p"], ["-rp"]):
            self.assertEqual(said(*a), " ".join(a))
        self.assertEqual(h.trials(self.run_dir), {})
        for a in (["-cp", "go on"], ["-pr", "abc", "go on"], ["-p", "-c", "go on"]):      # these go on with an earlier session: they get no number of their own
            self.assertEqual(said(*a), " ".join(a))
        self.assertRegex(said("--print", "x"), r"^--session-id [\w-]{36} --print x$")
        self.assertEqual([one["session"] for one in self.recorded(4)[1]][:3], [None, "abc", None])

    def test_a_stop_reaches_what_a_session_has_started(self):
        kid, patience = Path(self.tmp.name) / "kid", h.PATIENCE
        for i, deaf in enumerate(("", "trap '' TERM; "), 1):      # a script in front of the program does not pass the word on; the second one has to be ended by force
            kid.write_text("")
            p = subprocess.Popen(["sh", "-c", f"{deaf}sleep 60 & echo $! > '{kid}'; wait; sleep 60"], start_new_session=True)
            self.assertTrue(self.until(lambda: kid.read_text().strip()))
            h.PATIENCE = 0.5
            try:
                beside = os.fork()
                if not beside:
                    try:
                        h._beside(self.run_dir, p.pid, lambda: True, [open(kid)], None, h.now(), {"waited": 0, "heavy": False, "cwd": ""})
                    finally:
                        os._exit(0)
            finally:
                h.PATIENCE = patience
            self.assertEqual(p.wait(timeout=20), -signal.SIGKILL if deaf else -signal.SIGTERM)
            self.assertTrue(self.until(lambda: not alive(kid.read_text())), deaf)
            os.waitpid(beside, 0)
            self.assertTrue(self.recorded(i)[1][-1]["stopped"])

    def test_a_stop_ends_what_runs_and_what_waits_and_the_next_launch_lifts_it(self):
        self.pool(1)
        ps = [self.trial("nap 60"), self.trial("nap 60")]
        self.at_work()
        h.reap(self.run_dir, "the run was stopped")
        self.assertEqual((h.trials(self.run_dir)["count"], self.recorded(1)[1][0]["stopped"]), (1, True))      # written down before the stop is over
        self.assertEqual(sorted(p.wait(timeout=20) for p in ps), [3, 7])
        self.assertIn(f"told {int(signal.SIGTERM)}", self.log.read_text())
        self.assertIn("ended or was stopped", "".join(p.stderr.read() for p in ps))
        self.pool(1)
        self.assertEqual(self.trial("hi").wait(timeout=20), 0)

    def test_however_its_caller_ends_it_the_session_ends_and_its_place_is_free(self):
        self.pool(1)
        for i, (sig, code) in enumerate(((signal.SIGTERM, 7), (signal.SIGHUP, -signal.SIGHUP), (signal.SIGKILL, -signal.SIGKILL)), 1):
            p = self.trial("nap 60")
            self.at_work(i)
            os.killpg(p.pid, sig)      # and with it all that its caller started; a time limit ends it like the last of these
            self.assertEqual(p.wait(timeout=20), code)
            self.recorded(i)
        self.assertEqual(self.trial("hi").wait(timeout=20), 0)

    def test_the_wait_for_a_calmer_machine_is_one_for_all_starts(self):
        load, wait, old = [99.0], h.BUSY_WAIT, os.environ.get("CRUCIBLE_PLACES")
        real, h.os.getloadavg, h.BUSY_WAIT, os.environ["CRUCIBLE_PLACES"] = os.getloadavg, lambda: (load[0], 0, 0), 0.6, self.env["CRUCIBLE_PLACES"]
        try:
            self.assertFalse(h._calm())
            self.assertTrue(self.until(h._calm, 3))       # after so long it goes on although the machine is as busy as before
            self.assertTrue(h._calm())                    # and the next one does not wait anew
            load[0] = 0.1
            self.assertTrue(h._calm())
            load[0] = 99.0
            self.assertFalse(h._calm())                   # a new time of too much work: a new wait
            time.sleep(0.8)
            self.assertFalse(h._calm())                   # nobody has looked for a while: what was then is over
        finally:
            h.os.getloadavg, h.BUSY_WAIT = real, wait
            os.environ.pop("CRUCIBLE_PLACES") if old is None else os.environ.update(CRUCIBLE_PLACES=old)

    def test_what_is_wrong_with_the_pool_never_keeps_a_session_from_starting(self):
        self.pool()
        closed, odd = Path(self.tmp.name) / "closed", Path(self.tmp.name) / "odd"
        closed.mkdir(); closed.chmod(0o500); odd.mkdir()
        (odd / "json.py").write_text("raise SystemExit('a module of the project')\n")
        p = self.trial("hi", env={"CRUCIBLE_PLACES": str(closed / "x")})
        self.assertEqual(p.wait(timeout=20), 0, p.stderr.read())
        r = subprocess.run(["nice", "-n", "20", "claude", "-p"], input="hi", capture_output=True, text=True, env={**self.env, "PATH": self.path()})
        self.assertEqual((r.returncode, r.stdout.split()[:2]), (0, ["said:", "hi"]), r.stderr)      # there is no lower priority than that: nothing to give way with
        (Path(self.tmp.name) / "real" / "claude").write_text("#!/bin/sh\necho said: hi\n")
        self.assertEqual(subprocess.run(["claude", "-p"], input="hi", capture_output=True, text=True, cwd=odd, env={**self.env, "PATH": self.path(), "PYTHONPATH": str(odd)}).stdout.split()[:2], ["said:", "hi"])
        self.recorded(3)
        self.assertEqual(h.open_pool(self.run_dir.parent / "a:b"), {})      # such a folder cannot stand in PATH


if __name__ == "__main__":
    unittest.main(verbosity=1)
