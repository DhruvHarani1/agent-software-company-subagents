"""End-to-end coordinator journal behavior without pretending to spawn workers."""
import json
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
REV = "1" * 40


class NativeCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="native-company-cli-")
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.run_native("init", "--goal", "Only ticket owners may close tickets", "--root-id", "host-root",
                        "--workers", "2", "--capability", "launch", "--capability", "wait", "--capability", "interrupt")
        self.run_base("project", "plan", "Help desk", "--goal", "Owner-only ticket closure")
        self.run_base("task", "add", "Owner closure", "--project", "P0001", "--role", "backend-engineer",
                      "--path", "tickets.py", "--estimate", "2", "--acceptance", "Other users cannot close a ticket")

    def run_cli(self, script, args, success=True):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), "--workspace", str(self.workspace), *args],
                                capture_output=True, text=True, timeout=30)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def run_native(self, *args, success=True):
        return self.run_cli("native_company.py", args, success)

    def run_base(self, *args, success=True):
        return self.run_cli("company.py", args, success)

    def reserve(self, phase="build"):
        return self.run_native("attempt", "reserve", "T0001", "--phase", phase,
                               "--parent", "host-root", "--manager", "md", "--estimate", "1")

    def test_recorded_runtime_completion_is_required_for_delivery_evidence(self):
        attempt = self.reserve()
        attempt_id = attempt["id"]
        self.run_native("attempt", "launched", attempt_id, "--native-id", "actual-builder")
        self.run_native("attempt", "ack", attempt_id)
        error = self.run_base("task", "submit", "T0001", "--revision", REV, "--artifact", "tickets.py",
                              "--evidence", "checks", success=False)
        self.assertIn("completed", error.lower())
        self.run_native("attempt", "finish", attempt_id, "--evidence", "Host observed builder completion; ticket checks 3/3")
        task = self.run_base("task", "submit", "T0001", "--revision", REV, "--artifact", "tickets.py", "--evidence", "checks 3/3")
        self.assertEqual(task["state"], "review")
        self.assertEqual(task["submissions"][-1]["native_attempt"], attempt_id)
        review = self.reserve("review")
        self.run_native("attempt", "launched", review["id"], "--native-id", "actual-independent-reviewer")
        self.run_native("attempt", "ack", review["id"])
        self.run_native("attempt", "finish", review["id"], "--evidence", "Host returned independent check output")
        task = self.run_base("review", "finish", "T0001", "--reviewer", "actual-independent-reviewer", "--verdict", "PASS",
                             "--revision", REV, "--evidence", "Independent owner/other/anonymous checks")
        self.assertEqual(task["state"], "verified")

    def test_stop_latch_blocks_new_dispatch_until_explicit_coordinator_resume(self):
        self.run_native("stop", "--evidence", "Owner said stop this project")
        self.run_native("attempt", "reserve", "T0001", "--parent", "host-root", "--manager", "md", success=False)
        self.run_native("resume", "--evidence", "Owner requested resuming within the same scope")
        attempt = self.reserve()
        self.assertTrue(attempt["id"])

    def test_cli_records_discovered_product_and_dynamic_role_without_external_actions(self):
        profile = self.workspace / "product.json"
        profile.write_text(json.dumps({"goal": "Owner-only ticket closure", "facts": [
            {"statement": "Python ticket service", "evidence": "Read tickets.py and its tests"}],
            "assumptions": ["Identifiers are strings"], "constraints": ["Local fixture only"]}), encoding="utf-8")
        self.run_native("product", "--file", str(profile))
        role = self.workspace / "role.json"
        role.write_text(json.dumps({"title": "Ticket Authorization Specialist", "mission": "Check ticket ownership boundaries",
            "department": "backend", "reports_to": "backend-manager", "outputs": ["owner-access regression evidence"]}), encoding="utf-8")
        self.run_native("role", "ticket-authorization-specialist", "--file", str(role), "--reason", "Owner boundary is the product's current risk")
        result = self.run_base("org", "--role", "ticket-authorization-specialist")
        self.assertIn("authorization", result["title"].lower())
        self.assertEqual(len(list(self.workspace.glob(".agent-company/state.json"))), 1)

    def test_concurrent_bare_initializer_does_not_skip_native_initialization(self):
        sys.path.insert(0, str(SCRIPTS))
        spec = importlib.util.spec_from_file_location("native_cli_race", SCRIPTS / "native_company.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory(prefix="native-init-race-") as tmp:
            real_write = module.c.Store.write
            inserted = []

            def competing_write(store, callback=None, initial=None):
                if initial is not None and not inserted:
                    inserted.append(True)
                    real_write(store, initial=module.c.initial_state("Existing company", "Preserve existing goal"))
                return real_write(store, callback=callback, initial=initial)

            args = module.parser().parse_args(["--workspace", tmp, "init", "--goal", "New outcome",
                                               "--root-id", "actual-root", "--capability", "launch"])
            with patch.object(module.c.Store, "write", competing_write):
                module.execute(args)
            persisted = module.c.Store(tmp).load()
            self.assertIn("native", persisted)
            self.assertEqual(persisted["mission"], "Preserve existing goal")


if __name__ == "__main__":
    unittest.main()
