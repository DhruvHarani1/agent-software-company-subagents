"""Native lifecycle tests use local host-response fixtures, never actual workers."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from lib import company_state as c
from lib import native_state as n


REV = "a" * 40


class NativeStateTests(unittest.TestCase):
    def setUp(self):
        self.s = c.initial_state("Native fixture", "Deliver tested owner-only invoices", max_active=4, budget=20)
        self.project = c.add_project(self.s, "Portal", "Owner-only invoice visibility", budget_units=12)["id"]
        n.initialize(self.s, "/root", 3, 2, {"launch": True, "nested_delegation": True, "interrupt": True})

    def task(self, title="Backend", estimate=2, paths=None, depends=()):
        return c.add_task(self.s, self.project, title, "backend-engineer", ["Only the owner sees an invoice"],
                          paths=paths or [title.lower() + ".py"], estimate=estimate, depends=depends)["id"]

    def reserve(self, task=None, phase="build", parent="/root", estimate=1):
        return n.reserve(self.s, task or self.task(), phase, parent, "backend-manager", estimate)

    def launch(self, task=None, worker="/root/worker", phase="build"):
        attempt = self.reserve(task, phase)
        return n.launched(self.s, attempt["id"], worker)

    def test_reserve_is_not_launch_and_build_effort_cannot_be_undercut(self):
        task = self.task(estimate=5)
        attempt = self.reserve(task, estimate=0)
        self.assertEqual(attempt["estimate"], 5)
        self.assertIsNone(attempt["native_id"])
        self.assertEqual(self.s["tasks"][task]["state"], "ready")
        self.assertEqual(n.summary(self.s)["pending_effort_reservations"], 5)
        self.assertEqual(n.summary(self.s)["live_workers_and_reservations"], 1)
        n.validate_native(self.s)

    def test_launch_converts_exact_reservation_and_idempotent_id(self):
        task = self.task(estimate=3)
        attempt = self.reserve(task)
        n.launched(self.s, attempt["id"], "/root/builder")
        before = copy.deepcopy(self.s)
        n.launched(self.s, attempt["id"], "/root/builder")
        self.assertEqual(before, self.s)
        self.assertEqual(c.resources(self.s)["reserved"], 3)
        self.assertEqual(n.summary(self.s)["pending_effort_reservations"], 0)
        self.assertEqual(self.s["tasks"][task]["actor"], "/root/builder")
        n.acknowledged(self.s, attempt["id"])
        self.assertEqual(attempt["status"], "running")

    def test_pending_company_project_path_and_capacity_reservations(self):
        first = self.task(estimate=8, paths=["shared"])
        self.reserve(first)
        with self.assertRaisesRegex(c.CompanyError, "ownership overlaps"):
            self.reserve(self.task("Conflict", estimate=1, paths=["shared/config.json"]))
        with self.assertRaisesRegex(c.CompanyError, "Project budget"):
            self.reserve(self.task("Too much", estimate=5))
        self.s["limits"]["max_active"] = 1
        with self.assertRaisesRegex(c.CompanyError, "assignment capacity"):
            self.reserve(self.task("Capacity", estimate=1))
        self.s["limits"]["max_active"] = 4
        self.s["limits"]["budget_units"] = 8
        with self.assertRaisesRegex(c.CompanyError, "Company budget"):
            self.reserve(self.task("Budget", estimate=1))

    def test_native_ceiling_includes_waiting_unknown_and_root_exclusion(self):
        self.s["native"]["limits"]["max_workers"] = 1
        attempt = self.reserve()
        n.observe(self.s, attempt["id"], "unknown", "Host launch result unavailable")
        with self.assertRaisesRegex(c.CompanyError, "Native worker capacity"):
            self.reserve(self.task("Queued"))
        n.launched(self.s, attempt["id"], "/root/a")
        n.observe(self.s, attempt["id"], "waiting", "Host reports waiting on input")
        self.assertEqual(n.summary(self.s)["available_worker_slots"], 0)

    def test_nesting_uses_actual_parent_and_depth(self):
        parent = self.launch(worker="/root/manager")
        child = self.reserve(self.task("Child"), parent="/root/manager")
        self.assertEqual(child["depth"], 2)
        n.launched(self.s, child["id"], "/root/manager/specialist")
        with self.assertRaisesRegex(c.CompanyError, "depth limit"):
            self.reserve(self.task("Grandchild"), parent="/root/manager/specialist")
        with self.assertRaisesRegex(c.CompanyError, "actual root"):
            self.reserve(self.task("Unregistered"), parent="invented-manager")
        self.s["native"]["capabilities"]["nested_delegation"] = False
        with self.assertRaisesRegex(c.CompanyError, "route the work order"):
            self.reserve(self.task("Shallow"), parent=parent["native_id"])

    def test_launch_success_binding_failure_keeps_real_id_and_slot(self):
        task = self.task()
        attempt = self.reserve(task)
        self.s["tasks"][task]["blocked"] = "Requirements changed during host launch"
        result = n.launched(self.s, attempt["id"], "/root/actual-worker")
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["native_id"], "/root/actual-worker")
        self.assertEqual(result["binding"], "reconciliation-required")
        self.assertEqual(self.s["tasks"][task]["state"], "ready")
        self.assertEqual(n.summary(self.s)["live_workers_and_reservations"], 1)
        n.validate_native(self.s)
        self.s["tasks"][task]["blocked"] = None
        n.reconcile(self.s, attempt["id"], "running", "Inspected files and host; correct scope restored")
        self.assertEqual(result["binding"], "bound")
        self.assertEqual(result["status"], "running")

    def test_completed_unbound_worker_can_be_reconciled_without_relaunch(self):
        task = self.task()
        attempt = self.reserve(task)
        self.s["tasks"][task]["blocked"] = "Temporary admission change"
        n.launched(self.s, attempt["id"], "/root/completed-unbound")
        n.finish(self.s, attempt["id"], "Host confirms completed; coordinator must reconcile result")
        self.s["tasks"][task]["blocked"] = None
        n.reconcile(self.s, attempt["id"], "completed", "Inspected artifact and restored exact reserved scope")
        self.assertEqual(attempt["status"], "completed")
        self.assertEqual(attempt["binding"], "bound")
        self.assertEqual(self.s["tasks"][task]["actor"], "/root/completed-unbound")
        n.validate_native(self.s)

    def test_scope_drift_during_host_launch_requires_reconciliation(self):
        task = self.task()
        attempt = self.reserve(task)
        c.update_task(self.s, task, "Owner changed scope", "Different path", paths=["different.py"])
        n.launched(self.s, attempt["id"], "/root/old-scope-worker")
        self.assertEqual(attempt["status"], "unknown")
        self.assertEqual(attempt["native_id"], "/root/old-scope-worker")
        self.assertIn("scope changed", attempt["reconciliation_reason"])

    def test_confirmed_launch_failure_releases_pending_admission(self):
        attempt = self.reserve()
        n.observe(self.s, attempt["id"], "unknown", "Request timed out; do not retry blindly")
        self.assertEqual(n.summary(self.s)["pending_effort_reservations"], 2)
        n.fail_launch(self.s, attempt["id"], "Host confirmed request was rejected without creating a worker")
        self.assertEqual(n.summary(self.s)["live_workers_and_reservations"], 0)
        self.assertEqual(n.summary(self.s)["pending_effort_reservations"], 0)

    def test_completion_does_not_submit_or_verify_and_base_reservation_remains(self):
        task = self.task()
        attempt = self.launch(task)
        n.finish(self.s, attempt["id"], "Host returned completed artifact and terminal execution state")
        self.assertEqual(attempt["status"], "completed")
        self.assertEqual(self.s["tasks"][task]["state"], "in-progress")
        self.assertEqual(n.summary(self.s)["live_workers_and_reservations"], 0)
        self.assertEqual(c.resources(self.s)["reserved"], 2)
        c.submit_task(self.s, task, REV, "access.py", "Actual checks recorded separately")
        n.validate_native(self.s)

    def test_review_contributor_cannot_bind_as_independent_worker(self):
        task = self.task()
        build = self.launch(task, worker="/root/builder")
        n.finish(self.s, build["id"], "Host completed")
        c.submit_task(self.s, task, REV, "access.py", "Tests passed")
        review = self.reserve(task, phase="review")
        n.launched(self.s, review["id"], "/root/builder")
        self.assertEqual(review["status"], "unknown")
        self.assertEqual(review["binding"], "reconciliation-required")
        self.assertIn("contributor", review["reconciliation_reason"])
        self.assertEqual(review["role_id"], "code-reviewer")
        self.assertEqual(review["assignment_snapshot"]["contributors_excluded_from_review"], ["/root/builder"])

    def test_full_independent_build_review_cycle_has_no_task_status_inference(self):
        task = self.task()
        build = self.launch(task, worker="/root/builder")
        n.finish(self.s, build["id"], "Host completed builder")
        c.submit_task(self.s, task, REV, "artifact", "Tests passed")
        review = self.reserve(task, phase="review", estimate=1)
        n.launched(self.s, review["id"], "/root/qa")
        n.finish(self.s, review["id"], "Host completed independent evaluation")
        self.assertEqual(self.s["tasks"][task]["state"], "review")
        c.review_task(self.s, task, "/root/qa", "PASS", REV, "Independent checks passed")
        n.validate_native(self.s)
        self.assertEqual(self.s["tasks"][task]["state"], "verified")

    def test_stop_holds_slot_until_confirmed_then_parks_preserving_contributor(self):
        task = self.task()
        attempt = self.launch(task)
        n.request_stop(self.s, attempt["id"], "User changed scope")
        n.observe(self.s, attempt["id"], "running", "Host still running; stop not confirmed")
        self.assertEqual(attempt["status"], "stop-requested")
        self.assertEqual(n.summary(self.s)["live_workers_and_reservations"], 1)
        n.confirm_stopped(self.s, attempt["id"], "Host confirmed stopped; files reconciled", 0.5, "measured")
        self.assertEqual(attempt["status"], "stopped")
        self.assertTrue(self.s["tasks"][task]["parked"])
        self.assertIn("/root/worker", self.s["tasks"][task]["contributors"])
        self.assertEqual(c.resources(self.s)["measured"], 0.5)
        self.assertEqual(n.summary(self.s)["available_worker_slots"], 3)
        replacement = self.reserve(task)
        self.assertEqual(replacement["estimate"], 1.5)
        n.launched(self.s, replacement["id"], "/root/replacement")
        self.assertFalse(self.s["tasks"][task]["parked"])
        self.assertEqual(self.s["tasks"][task]["actor"], "/root/replacement")

    def test_stop_request_before_host_result_records_returned_id_without_start(self):
        task = self.task()
        attempt = self.reserve(task)
        n.request_company_stop(self.s, "Owner says stop")
        n.launched(self.s, attempt["id"], "/root/late-return")
        self.assertEqual(attempt["native_id"], "/root/late-return")
        self.assertEqual(attempt["status"], "stop-requested")
        self.assertEqual(self.s["tasks"][task]["state"], "ready")
        with self.assertRaisesRegex(c.CompanyError, "Company stop"):
            self.reserve(self.task("Other"))
        n.resume_company(self.s, "Actual owner explicitly resumed this outcome")
        self.assertEqual(attempt["status"], "stop-requested")
        n.reconcile(self.s, attempt["id"], "running", "Worker and scope reconciled after user resume")
        self.assertEqual(attempt["status"], "running")
        self.assertEqual(attempt["binding"], "bound")

    def test_late_launch_completes_after_stop_and_preserves_authorship_until_reconciled(self):
        task = self.task()
        attempt = self.reserve(task)
        n.request_company_stop(self.s, "Owner requested stop while launch was in flight")
        n.launched(self.s, attempt["id"], "/root/late-builder")
        self.assertIn("/root/late-builder", self.s["tasks"][task]["contributors"])
        n.finish(self.s, attempt["id"], "Host confirms worker completed before interruption")
        self.assertEqual(attempt["binding"], "reconciliation-required")
        n.resume_company(self.s, "Owner explicitly resumed the original scoped outcome")
        with self.assertRaisesRegex(c.CompanyError, "reconciliation"):
            self.reserve(task)
        n.reconcile(self.s, attempt["id"], "completed", "Inspected completed artifact, source and exact original mandate")
        self.assertEqual(attempt["binding"], "bound")
        self.assertEqual(attempt["status"], "completed")
        c.submit_task(self.s, task, REV, "artifact", "Checks passed after reconciliation")
        review = self.reserve(task, phase="review")
        n.launched(self.s, review["id"], "/root/late-builder")
        self.assertEqual(review["binding"], "reconciliation-required")
        self.assertIn("contributor", review["reconciliation_reason"])
        n.validate_native(self.s)

    def test_actual_id_cannot_be_discarded_as_launch_failure(self):
        attempt = self.launch()
        with self.assertRaisesRegex(c.CompanyError, "cannot be discarded"):
            n.fail_launch(self.s, attempt["id"], "Claimed failure despite returned worker")
        with self.assertRaises(c.CompanyError):
            n.observe(self.s, attempt["id"], "completed", "Wrong terminal API")

    def test_completed_parent_does_not_fabricate_child_termination(self):
        parent = self.launch(worker="/root/manager")
        child = self.reserve(self.task("Child"), parent=parent["native_id"])
        n.launched(self.s, child["id"], "/root/manager/child")
        n.finish(self.s, parent["id"], "Host confirms manager assignment finished")
        self.assertEqual(child["status"], "launched")
        self.assertEqual(n.summary(self.s)["live_workers_and_reservations"], 1)
        n.validate_native(self.s)

    def test_product_facts_need_evidence_and_do_not_become_authority(self):
        profile = {"facts": [{"statement": "Invoices are private", "evidence": "Owner request"}],
                   "assumptions": ["IDs are nonempty strings"], "constraints": ["No live data"]}
        result = n.record_product(self.s, profile)
        profile["facts"][0]["statement"] = "Changed caller object"
        self.assertEqual(result["facts"][0]["statement"], "Invoices are private")
        self.assertIn("mandate", result["authority_notice"])
        with self.assertRaises(c.CompanyError):
            n.record_product(self.s, {"facts": [{"statement": "No evidence"}]})

    def test_dynamic_role_versions_preserve_attempt_snapshot(self):
        card = {"title": "Invoice Specialist", "mission": "Implement invoice access", "department": "backend",
                "reports_to": "backend-manager", "outputs": ["Access checks"], "tools": ["local tests"]}
        n.define_role(self.s, "invoice-specialist", card, "Product needs focused authorization capability")
        task = c.add_task(self.s, self.project, "Invoice role", "invoice-specialist", ["Owner-only access"], estimate=1)["id"]
        attempt = self.reserve(task)
        original = copy.deepcopy(attempt["role_snapshot"])
        card["mission"] = "Assess invoice access risks"
        n.define_role(self.s, "invoice-specialist", card, "Specialization evolved after discovery")
        self.assertEqual(attempt["role_snapshot"], original)
        self.assertEqual(attempt["role_version"], 1)
        self.assertEqual(self.s["organization"]["roles"]["invoice-specialist"]["version"], 2)
        with self.assertRaises(c.CompanyError):
            n.define_role(self.s, "unsafe", dict(card, permissions=["deploy"]), "Titles cannot grant deployment")
        with self.assertRaises(c.CompanyError):
            n.define_role(self.s, "invoice-specialist", dict(card, reports_to="invoice-specialist"), "Invalid cycle")

    def test_ceo_can_retire_and_reactivate_roles_without_rewriting_history(self):
        task = self.task()
        n.retire_role(self.s, "backend-engineer", "No current backend capacity needed")
        with self.assertRaisesRegex(c.CompanyError, "retired"):
            self.reserve(task)
        n.activate_role(self.s, "backend-engineer", "New approved product needs backend capability")
        attempt = self.reserve(task)
        with self.assertRaisesRegex(c.CompanyError, "live or pending"):
            n.retire_role(self.s, "backend-engineer", "Cannot retire an in-flight responsibility")
        n.fail_launch(self.s, attempt["id"], "Host confirms no worker created")
        snapshot = copy.deepcopy(attempt)
        n.retire_role(self.s, "backend-engineer", "Capability no longer needed")
        self.assertEqual(attempt, snapshot)
        self.assertIn("backend-engineer", self.s["organization"]["roles"])
        n.validate_native(self.s)

    def test_organization_changes_require_reason_evidence_and_named_task_scope(self):
        task = self.task()
        decision = {"reason": "Queue has independent work", "evidence": ["Two disjoint source paths"],
                    "expected_benefit": "Reduce delivery latency", "affected_tasks": [task], "roles": ["backend-engineer"]}
        result = n.organization_decision(self.s, decision)
        self.assertEqual(result["affected_tasks"], [task])
        self.assertIn("user mandate", result["authority_notice"])
        with self.assertRaises(c.CompanyError):
            n.organization_decision(self.s, dict(decision, evidence=[]))

    def test_invalid_extension_files_fail_cleanly(self):
        self.reserve()
        original = copy.deepcopy(self.s)
        for mutate in (
            lambda s: s["native"].update(schema_version=99),
            lambda s: s["native"].update(attempts=[]),
            lambda s: s["native"]["attempts"]["A0001"].update(depth=99),
            lambda s: s["native"]["attempts"]["A0001"].pop("history"),
            lambda s: s["native"]["attempts"]["A0001"].update(status="running", native_id=None),
        ):
            with self.subTest(mutate=mutate):
                fixture = copy.deepcopy(original)
                mutate(fixture)
                with self.assertRaises(c.CompanyError):
                    n.validate_native(fixture)


if __name__ == "__main__":
    unittest.main()
