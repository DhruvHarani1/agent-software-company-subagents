"""Copied base CLI cannot bypass native lifecycle admission.

Lifecycle observations here are fixture data, not real native tool calls. Full
native extension schema/state transitions are covered in test_native_state.py.
"""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from lib import company_state as c

SPEC = importlib.util.spec_from_file_location("native_company_bridge", SCRIPTS / "company.py")
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)
REV = "a" * 40


class NativeBridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="native-bridge-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.store = c.Store(self.root)
        state = c.initial_state("Native fixture", "Check guarded workflow")
        project = c.add_project(state, "Fixture", "Prove actual execution correlation")["id"]
        self.task = c.add_task(state, project, "Edit docs", "technical-writer", ["Steps work"])["id"]
        state["native"] = {"attempts": {}}
        self.store.write(initial=state)
        # Test bridge transaction boundaries independently of extension schema.
        # Other test modules exercise the real validate_native implementation.
        def fixture_validator(s):
            if s.get("native", {}).get("invalid"):
                raise c.CompanyError("invalid native fixture")
        self.validator = patch.object(bridge, "validate_native_state", side_effect=fixture_validator).start()
        self.addCleanup(patch.stopall)

    def execute(self, *args):
        parsed = bridge.parser().parse_args(["--workspace", str(self.root), *args])
        return bridge.execute(parsed)

    def observe(self, *, phase="build", actor="native-builder", status="completed", binding="bound", start=True):
        def record(s):
            if start:
                if phase == "build":
                    c.start_task(s, self.task, actor)
                else:
                    c.start_review(s, self.task, actor)
            aid = f"A{len(s['native']['attempts']) + 1:04d}"
            s["native"]["attempts"][aid] = {"id": aid, "task_id": self.task, "phase": phase,
                "native_id": actor, "status": status, "binding": binding}
            return aid
        return self.store.write(record)

    def submit(self):
        return self.execute("task", "submit", self.task, "--revision", REV,
                            "--artifact", "README.md", "--evidence", "Fixture steps checked")

    def test_pending_native_reservations_cannot_be_bypassed_by_base_assignment_commands(self):
        self.observe(status="reserved", binding="pending", actor=None, start=False)
        commands = [
            ("task", "start", self.task, "--actor", "unregistered-worker"),
            ("resume", self.task),
            ("task", "handoff", self.task, "--actor", "other", "--evidence", "not enough"),
            ("task", "park", self.task, "--next", "try later", "--spent", "0"),
            ("review", "start", self.task, "--reviewer", "unregistered-reviewer"),
        ]
        before = self.store.path.read_bytes()
        for command in commands:
            with self.subTest(command=command):
                with self.assertRaisesRegex(c.CompanyError, "bypass native admission|Native resume"):
                    self.execute(*command)
                self.assertEqual(before, self.store.path.read_bytes())

    def test_running_unknown_unbound_and_wrong_actor_cannot_submit(self):
        for status, binding, actor in (("running", "bound", "native-builder"),
                                       ("unknown", "reconciliation-required", "native-builder"),
                                       ("completed", "pending", "native-builder"),
                                       ("completed", "bound", "different-native-id")):
            with self.subTest(status=status, binding=binding, actor=actor):
                def reset(s):
                    s["native"]["attempts"] = {"A0001": {"id": "A0001", "task_id": self.task,
                        "phase": "build", "native_id": actor, "status": status, "binding": binding}}
                    t = s["tasks"][self.task]
                    if t["state"] == "ready":
                        c.start_task(s, self.task, "native-builder")
                self.store.write(reset)
                before = self.store.path.read_bytes()
                with self.assertRaisesRegex(c.CompanyError, "completed, bound native attempt"):
                    self.submit()
                self.assertEqual(before, self.store.path.read_bytes())

    def test_matching_completed_build_and_review_are_tagged(self):
        build_attempt = self.observe()
        result = self.submit()
        self.assertEqual(result["submissions"][-1]["native_attempt"], build_attempt)
        review_attempt = self.observe(phase="review", actor="native-reviewer")
        result = self.execute("review", "finish", self.task, "--reviewer", "native-reviewer",
                              "--verdict", "PASS", "--revision", REV, "--evidence", "Independent fixture check")
        self.assertEqual(result["reviews"][-1]["native_attempt"], review_attempt)
        self.assertEqual(result["state"], "verified")
        self.assertGreaterEqual(self.validator.call_count, 4)

    def test_rework_cannot_reuse_an_already_consumed_build_attempt(self):
        self.observe()
        self.submit()
        def rework(s):
            c.start_review(s, self.task, "reviewer")
            c.review_task(s, self.task, "reviewer", "CHANGES", REV, "Needs revision")
            c.start_task(s, self.task, "native-builder")
        self.store.write(rework)
        with self.assertRaisesRegex(c.CompanyError, "unused completed"):
            self.submit()

    def test_review_finish_needs_its_own_completed_actual_attempt(self):
        self.observe()
        self.submit()
        self.observe(phase="review", actor="reviewer", status="running")
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(c.CompanyError, "completed, bound native attempt"):
            self.execute("review", "finish", self.task, "--reviewer", "reviewer",
                         "--verdict", "PASS", "--revision", REV, "--evidence", "Claimed checks")
        self.assertEqual(before, self.store.path.read_bytes())

    def test_wrong_phase_and_ambiguous_completed_attempts_are_rejected(self):
        self.observe()
        def duplicate(s):
            record = dict(s["native"]["attempts"]["A0001"], id="A0002")
            s["native"]["attempts"]["A0002"] = record
        self.store.write(duplicate)
        with self.assertRaisesRegex(c.CompanyError, "Exactly one"):
            self.submit()
        def wrong_phase(s):
            del s["native"]["attempts"]["A0002"]
            s["native"]["attempts"]["A0001"]["phase"] = "review"
        self.store.write(wrong_phase)
        with self.assertRaisesRegex(c.CompanyError, "Exactly one"):
            self.submit()

    def test_native_validation_failure_preserves_entire_transaction(self):
        native_store = bridge.NativeAwareStore(self.root)
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(c.CompanyError, "invalid native fixture"):
            native_store.write(lambda s: s["native"].update(invalid=True))
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertFalse(native_store.lock.exists())
        self.store.write(lambda s: s["native"].update(invalid=True))
        with self.assertRaisesRegex(c.CompanyError, "invalid native fixture"):
            native_store.load()

    def test_idempotent_base_initializer_keeps_native_registry(self):
        self.observe(status="reserved", binding="pending", actor=None, start=False)
        before = self.store.path.read_bytes()
        result = self.execute("init", "--apply", "--name", "Do not replace")
        self.assertEqual(result["status"], "already-initialized")
        self.assertEqual(before, self.store.path.read_bytes())

    def test_base_planning_commands_still_work_with_native_ledger(self):
        result = self.execute("project", "plan", "Another", "--goal", "Plan without execution")
        self.assertEqual(result["id"], "P0002")
        self.assertEqual(self.store.load()["native"], {"attempts": {}})


class RealNativeBridgeIntegrationTests(unittest.TestCase):
    """Real extension transitions with fixture host IDs; no runtime tools called."""

    def setUp(self):
        from lib import native_state as n
        self.n = n
        self.tmp = tempfile.TemporaryDirectory(prefix="native-real-bridge-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.store = bridge.NativeAwareStore(self.root)
        state = c.initial_state("Native fixture", "Verify completion-to-evidence bridge", max_active=2, budget=20)
        project = c.add_project(state, "Backend", "Verify access rules")["id"]
        self.task = c.add_task(state, project, "Access control", "backend-engineer", ["Forbidden role denied"])["id"]
        n.initialize(state, "/root", 2, 2, {"launch": True, "nested_delegation": True})
        self.store.write(initial=state)

    def execute(self, *args):
        return bridge.execute(bridge.parser().parse_args(["--workspace", str(self.root), *args]))

    def launch(self, phase="build", actor="/root/native-builder"):
        attempt = self.store.write(lambda s: self.n.reserve(s, self.task, phase, "/root", "backend-manager"))
        self.store.write(lambda s: self.n.launched(s, attempt["id"], actor))
        self.store.write(lambda s: self.n.acknowledged(s, attempt["id"]))
        return attempt["id"]

    def finish(self, attempt):
        return self.store.write(lambda s: self.n.finish(s, attempt, "Fixture host returned completed result"))

    def submit(self):
        return self.execute("task", "submit", self.task, "--revision", REV,
                            "--artifact", "access.py", "--evidence", "Fixture checks 4/4")

    def review_finish(self, verdict="PASS"):
        return self.execute("review", "finish", self.task, "--reviewer", "/root/native-reviewer",
                            "--verdict", verdict, "--revision", REV, "--evidence", "Independent fixture checks 4/4")

    def test_real_extension_build_and_independent_review_complete_with_tags(self):
        build = self.launch()
        with self.assertRaisesRegex(c.CompanyError, "completed, bound"):
            self.submit()
        self.finish(build)
        result = self.submit()
        self.assertEqual(result["submissions"][-1]["native_attempt"], build)
        review = self.launch("review", "/root/native-reviewer")
        self.finish(review)
        result = self.review_finish()
        self.assertEqual(result["state"], "verified")
        self.assertEqual(result["reviews"][-1]["native_attempt"], review)
        self.n.validate_native(self.store.load())

    def test_real_completed_build_blocker_can_clear_without_new_worker(self):
        build = self.launch()
        self.execute("task", "checkpoint", self.task, "--next", "Clarify business rule", "--blocked")
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(c.CompanyError, "still live or uncertain"):
            self.execute("resume", self.task)
        self.assertEqual(before, self.store.path.read_bytes())
        self.finish(build)
        with self.assertRaisesRegex(c.CompanyError, "unblocked"):
            self.submit()
        self.execute("resume", self.task)
        state = self.store.load()
        self.assertIsNone(state["tasks"][self.task]["blocked"])
        self.assertEqual(state["native"]["attempts"][build]["status"], "completed")
        self.assertEqual(len(state["native"]["attempts"]), 1)
        self.assertEqual(self.submit()["submissions"][-1]["native_attempt"], build)

    def test_real_completed_review_blocker_can_clear_without_relaunch(self):
        self.finish(self.launch())
        self.submit()
        review = self.launch("review", "/root/native-reviewer")
        self.execute("task", "checkpoint", self.task, "--next", "Resolve reviewer question", "--blocked")
        self.finish(review)
        with self.assertRaisesRegex(c.CompanyError, "unblocked"):
            self.review_finish()
        self.execute("resume", self.task)
        result = self.review_finish()
        self.assertEqual(result["state"], "verified")
        self.assertEqual(result["reviews"][-1]["native_attempt"], review)

    def test_stopped_parked_worker_cannot_resume_through_base_cli(self):
        build = self.launch()
        self.store.write(lambda s: self.n.request_stop(s, build, "Fixture owner stop"))
        self.store.write(lambda s: self.n.confirm_stopped(s, build, "Fixture host confirmed stopped", 0.2, "measured"))
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(c.CompanyError, "Native resume"):
            self.execute("resume", self.task)
        self.assertEqual(before, self.store.path.read_bytes())

    def test_late_result_from_previous_attempt_cannot_finish_current_rework(self):
        first = self.launch()
        self.finish(first)
        self.submit()
        review = self.launch("review", "/root/native-reviewer")
        self.finish(review)
        self.review_finish("CHANGES")
        current = self.launch(actor="/root/native-builder")
        self.finish(first)  # Idempotent old host delivery does not complete current work.
        with self.assertRaisesRegex(c.CompanyError, "unused completed"):
            self.submit()
        self.finish(current)
        self.assertEqual(self.submit()["submissions"][-1]["native_attempt"], current)

    def test_invalid_native_schema_cannot_be_read_reset_or_mutated_by_base_cli(self):
        # Simulate damaged bytes through the permissive legacy store, not a bridge operation.
        c.Store(self.root).write(lambda s: s["native"].update(schema_version=99))
        before = self.store.path.read_bytes()
        for command in (("status",), ("init", "--apply"), ("project", "plan", "New", "--goal", "Must not save")):
            with self.subTest(command=command):
                with self.assertRaisesRegex(c.CompanyError, "native state schema"):
                    self.execute(*command)
                self.assertEqual(before, self.store.path.read_bytes())


if __name__ == "__main__":
    unittest.main()
