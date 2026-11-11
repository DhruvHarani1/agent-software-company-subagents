"""Pure native-worker bookkeeping; the host performs and attests runtime actions.

Mutate through the company Store transaction. No function launches, stops, waits
for, authenticates, or contacts a worker. An unknown launch retains admission.
"""
from __future__ import annotations

import copy
import re

from . import company_state as c


STATUSES = {"reserved", "launched", "running", "waiting", "completed", "launch-failed",
            "stop-requested", "stopped", "unknown"}
TERMINAL = {"completed", "launch-failed", "stopped"}
IDENT = re.compile(r"[a-z][a-z0-9-]{0,63}\Z")
AUTHORITY = "Only the actual user mandate and host permissions grant authority; role/tool metadata does not."


def _strings(value, label, nonempty=False):
    if not isinstance(value, list) or (nonempty and not value):
        raise c.CompanyError(f"{label} must be a list" + (" with evidence" if nonempty else ""))
    return [c.text(item, label) for item in value]


def _history(attempt, status, evidence):
    attempt["history"].append({"at": c.now(), "status": status, "evidence": c.text(evidence, "runtime evidence")})


def _extension(s):
    validate_native(s)
    if "native" not in s:
        raise c.CompanyError("Native company is not initialized")
    return s["native"]


def _attempt(s, attempt_id):
    n = _extension(s)
    if attempt_id not in n["attempts"]:
        raise c.CompanyError(f"Unknown native attempt {attempt_id}")
    return n["attempts"][attempt_id]


def _live(attempt):
    return attempt["status"] not in TERMINAL


def initialize(s, root_id="/root", max_workers=3, max_depth=2, capabilities=None):
    c.validate(s)
    root_id = c.text(root_id, "actual root host ID")
    if type(max_workers) is not int or max_workers < 1 or type(max_depth) is not int or max_depth < 1:
        raise c.CompanyError("Native worker/depth limits must be positive integers")
    capabilities = {} if capabilities is None else copy.deepcopy(capabilities)
    if not isinstance(capabilities, dict) or any(not isinstance(k, str) or type(v) is not bool for k, v in capabilities.items()):
        raise c.CompanyError("Capabilities must be observed boolean flags")
    if "native" in s:
        validate_native(s)
        return s["native"]
    s["native"] = {"schema_version": 1, "root_id": root_id,
                   "limits": {"max_workers": max_workers, "max_depth": max_depth},
                   "capabilities": capabilities, "stop_requested": None,
                   "product_profile": None, "organization_decisions": [],
                   "role_versions": {}, "retired_roles": {}, "attempts": {}}
    c.event(s, "native-initialized", "company", {"root_id": root_id, "limits": s["native"]["limits"]})
    return s["native"]


def record_product(s, profile):
    n = _extension(s)
    if not isinstance(profile, dict):
        raise c.CompanyError("Product profile must be an object")
    if not isinstance(profile.get("facts"), list):
        raise c.CompanyError("Product facts must be a list of statement/evidence objects")
    facts = []
    for fact in profile["facts"]:
        if not isinstance(fact, dict):
            raise c.CompanyError("Each product fact needs statement and evidence")
        facts.append({"statement": c.text(fact.get("statement"), "fact statement"),
                      "evidence": c.text(fact.get("evidence"), "fact evidence")})
    result = {"facts": facts, "assumptions": _strings(profile.get("assumptions", []), "assumption"),
              "constraints": _strings(profile.get("constraints", []), "constraint"),
              "authority_notice": AUTHORITY}
    for key in ("name", "goal"):
        if key in profile:
            result[key] = c.text(profile[key], key)
    if "acceptance" in profile:
        result["acceptance"] = _strings(profile["acceptance"], "product acceptance")
    n["product_profile"] = result
    c.event(s, "native-product-profile", "company", result)
    return result


def define_role(s, role_id, card, reason):
    n = _extension(s)
    reason = c.text(reason, "organization change reason")
    if not isinstance(role_id, str) or not IDENT.fullmatch(role_id) or not isinstance(card, dict):
        raise c.CompanyError("Role needs a safe lowercase ID and an object card")
    allowed = {"id", "title", "mission", "department", "reports_to", "outputs", "inputs", "completion", "escalation", "tools"}
    if set(card) - allowed or ("id" in card and card["id"] != role_id):
        raise c.CompanyError("Unsupported role fields; cards describe tools, never grant permissions")
    result = {"id": role_id, "authority": AUTHORITY}
    for key in ("title", "mission", "department", "reports_to"):
        result[key] = c.text(card.get(key), "role " + key)
    result["outputs"] = _strings(card.get("outputs"), "role outputs", nonempty=True)
    result["inputs"] = _strings(card.get("inputs", []), "role inputs")
    result["tools"] = _strings(card.get("tools", []), "descriptive tool capability")
    result["completion"] = c.text(card.get("completion", "Acceptance evidence and limitations returned to its owner."), "completion")
    result["escalation"] = c.text(card.get("escalation", result["reports_to"]), "escalation")
    roles = copy.deepcopy(s["organization"]["roles"])
    roles[role_id] = result
    for name in roles:
        seen, parent = {name}, roles[name]["reports_to"]
        while parent != "owner":
            if parent not in roles or parent in seen:
                raise c.CompanyError("Role reporting lines must name known roles without cycles")
            seen.add(parent)
            parent = roles[parent]["reports_to"]
    if result["escalation"] != "owner" and result["escalation"] not in roles:
        raise c.CompanyError("Unknown escalation role")
    version = n["role_versions"].get(role_id, 1 if role_id in s["organization"]["roles"] else 0) + 1
    result["version"] = version
    s["organization"]["roles"][role_id] = result
    n["role_versions"][role_id] = version
    c.event(s, "native-role-defined", role_id, {"reason": reason, "version": version, "card": result})
    return result


def organization_decision(s, decision):
    n = _extension(s)
    if not isinstance(decision, dict):
        raise c.CompanyError("Organization decision must be an object")
    result = {"id": f"O{len(n['organization_decisions']) + 1:04d}", "at": c.now(),
              "reason": c.text(decision.get("reason"), "organization reason"),
              "evidence": _strings(decision.get("evidence"), "organization evidence", nonempty=True),
              "expected_benefit": c.text(decision.get("expected_benefit"), "expected benefit"),
              "affected_tasks": _strings(decision.get("affected_tasks", []), "affected task"),
              "roles": _strings(decision.get("roles", []), "affected role"), "authority_notice": AUTHORITY}
    for task in result["affected_tasks"]:
        c.get_task(s, task)
    for role in result["roles"]:
        c.require_role(s, role)
    if "kind" in decision:
        result["kind"] = c.text(decision["kind"], "organization change kind")
    n["organization_decisions"].append(result)
    c.event(s, "native-organization-decision", result["id"], result)
    return result


def retire_role(s, role_id, reason):
    n = _extension(s)
    c.require_role(s, role_id)
    reason = c.text(reason, "role retirement reason")
    if any(_live(a) and a["role_id"] == role_id for a in n["attempts"].values()):
        raise c.CompanyError("Cannot retire a role with a live or pending execution attempt")
    record = {"at": c.now(), "reason": reason}
    n.setdefault("retired_roles", {})[role_id] = record
    c.event(s, "native-role-retired", role_id, record)
    return {"role_id": role_id, "retired": True, "reason": reason}


def activate_role(s, role_id, reason):
    n = _extension(s)
    c.require_role(s, role_id)
    reason = c.text(reason, "role activation reason")
    n.setdefault("retired_roles", {}).pop(role_id, None)
    c.event(s, "native-role-activated", role_id, {"reason": reason})
    return {"role_id": role_id, "retired": False, "reason": reason}


def _depth(n, parent_id):
    if parent_id == n["root_id"]:
        return 1
    matches = [a for a in n["attempts"].values() if a["native_id"] == parent_id and
               a["status"] in {"launched", "running", "waiting"}]
    if len(matches) != 1:
        raise c.CompanyError("Parent must be the actual root or one observed live native worker")
    if not n["capabilities"].get("nested_delegation", False):
        raise c.CompanyError("Native child delegation unavailable; route the work order through the root")
    return matches[0]["depth"] + 1


def _pending(s, exclude=None):
    return [a for a in s["native"]["attempts"].values()
            if a["id"] != exclude and _live(a) and a["binding"] != "bound"]


def _admit(s, task_id, phase, estimate, exclude=None):
    n = s["native"]
    if n["stop_requested"]:
        raise c.CompanyError("Company stop requested; only an explicit user resume permits new dispatch")
    if not n["capabilities"].get("launch", False):
        raise c.CompanyError("Native launch capability unavailable")
    others = [a for a in n["attempts"].values() if a["id"] != exclude and _live(a)]
    if len(others) >= n["limits"]["max_workers"]:
        raise c.CompanyError("Native worker capacity full (root excluded)")
    if any(a["task_id"] == task_id for a in others):
        raise c.CompanyError("Task already has a native execution attempt")
    t = c.get_task(s, task_id)
    role_id = t["role"] if phase == "build" else "code-reviewer"
    if role_id in n.get("retired_roles", {}):
        raise c.CompanyError("Role is retired; CEO must explicitly reactivate or rescope the task")
    if any(a["task_id"] == task_id and a["binding"] == "reconciliation-required" for a in n["attempts"].values() if a["id"] != exclude):
        raise c.CompanyError("Prior native binding requires reconciliation before retry")
    pending = _pending(s, exclude)
    resources = c.resources(s)
    if resources["active"] + len(pending) >= resources["max_active"]:
        raise c.CompanyError("Company assignment capacity full")
    if resources["remaining"] - sum(a["estimate"] for a in pending) < estimate:
        raise c.CompanyError("Company budget limit including pending native reservations")
    project = c.project_resources(s, t["project"])
    if project["remaining"] is not None and project["remaining"] - sum(a["estimate"] for a in pending if a["project"] == t["project"]) < estimate:
        raise c.CompanyError("Project budget limit including pending native reservations")
    if t["blocked"] and not t["parked"]:
        raise c.CompanyError("Task explicitly blocked")
    if phase == "build":
        if not (t["state"] == "ready" or (t["state"] == "in-progress" and t["parked"])):
            raise c.CompanyError("Build requires ready work or a reconciled parked build")
        if any(s["tasks"][dep]["state"] not in c.ACCEPTED or s["tasks"][dep]["blocked"] for dep in t["depends"]):
            raise c.CompanyError("Task dependencies are not accepted")
        for other in s["tasks"].values():
            if other["id"] != task_id and other["state"] == "in-progress" and not other["parked"] and c.overlaps(other["paths"], t["paths"]):
                raise c.CompanyError("Active build path ownership overlaps " + other["id"])
        for other in pending:
            if other["phase"] == "build" and c.overlaps(other["paths"], t["paths"]):
                raise c.CompanyError("Pending native path ownership overlaps " + other["id"])
    elif phase == "review":
        if t["state"] != "review" or not t["submissions"] or (t["review_assignment"] and not t["parked"]):
            raise c.CompanyError("Review requires an available submitted artifact")
    else:
        raise c.CompanyError("Native phase must be build or review")


def reserve(s, task_id, phase, parent_id, logical_manager, estimate=1):
    n = _extension(s)
    c.require_role(s, logical_manager)
    if phase not in {"build", "review"}:
        raise c.CompanyError("Native phase must be build or review")
    task = c.get_task(s, task_id)
    effort = (task["remaining_estimate"] if task["parked"] else task["estimate"]) if phase == "build" else (
        task["review_assignment"]["estimate"] if task["parked"] and task["review_assignment"] else c.units(estimate, "review estimate"))
    depth = _depth(n, c.text(parent_id, "physical parent ID"))
    if depth > n["limits"]["max_depth"]:
        raise c.CompanyError("Native delegation depth limit; route through the coordinator")
    _admit(s, task_id, phase, effort)
    attempt_id = c.next_id(n["attempts"], "A")
    role_id = task["role"] if phase == "build" else "code-reviewer"
    c.require_role(s, role_id)
    role = copy.deepcopy(s["organization"]["roles"][role_id])
    assignment = {"task_id": task_id, "title": task["title"], "phase": phase,
                  "project": copy.deepcopy(s["projects"][task["project"]]), "acceptance": list(task["acceptance"]),
                  "paths": list(task["paths"]), "depends": list(task["depends"]),
                  "latest_submission": copy.deepcopy(task["submissions"][-1]) if task["submissions"] else None,
                  "contributors_excluded_from_review": list(task["contributors"]) if phase == "review" else [],
                  "authority_notice": AUTHORITY}
    attempt = {"id": attempt_id, "task_id": task_id, "project": task["project"], "phase": phase,
               "parent_id": parent_id, "logical_manager": logical_manager, "depth": depth,
               "estimate": effort, "paths": list(task["paths"]), "native_id": None,
               "status": "reserved", "binding": "pending", "reconciliation_reason": None,
               "role_id": role_id, "role_version": n["role_versions"].get(role_id, 1),
               "role_snapshot": role, "assignment_snapshot": assignment,
               "last_observed_status": None, "history": []}
    _history(attempt, "reserved", "Admission reserved; no worker has been launched by this ledger.")
    n["attempts"][attempt_id] = attempt
    c.event(s, "native-reserved", attempt_id, {"task_id": task_id, "phase": phase, "estimate": effort})
    return attempt


def _bind(s, attempt):
    try:
        current = s["tasks"][attempt["task_id"]]
        snapshot = attempt["assignment_snapshot"]
        if any(current[key] != snapshot[key] for key in ("title", "acceptance", "paths", "depends")) or (
                attempt["phase"] == "build" and current["role"] != attempt["role_id"]):
            raise c.CompanyError("Assignment scope changed after reservation; reconcile the actual worker and its work order")
        latest = current["submissions"][-1] if current["submissions"] else None
        if attempt["phase"] == "review" and latest != snapshot["latest_submission"]:
            raise c.CompanyError("Review submission changed after reservation; reconcile the exact reviewed artifact")
        _admit(s, attempt["task_id"], attempt["phase"], attempt["estimate"], exclude=attempt["id"])
        trial = copy.deepcopy(s)
        task = trial["tasks"][attempt["task_id"]]
        if task["parked"]:
            c.handoff(trial, task["id"], attempt["native_id"], "New native execution attempt after prior worker reconciliation.")
            c.resume_task(trial, task["id"])
        elif attempt["phase"] == "build":
            c.start_task(trial, task["id"], attempt["native_id"])
        else:
            c.start_review(trial, task["id"], attempt["native_id"], attempt["estimate"])
        c.validate(trial)
        for key in trial:
            if key != "native":
                s[key] = trial[key]
        attempt["binding"], attempt["reconciliation_reason"] = "bound", None
        return True
    except (c.CompanyError, KeyError, TypeError, ValueError) as exc:
        attempt["binding"] = "reconciliation-required"
        attempt["reconciliation_reason"] = str(exc)
        attempt["status"] = "unknown"
        return False


def launched(s, attempt_id, native_id):
    attempt = _attempt(s, attempt_id)
    native_id = c.text(native_id, "actual native worker ID")
    n = s["native"]
    if attempt["native_id"] == native_id:
        return attempt  # Retried persistence of the same confirmed launch is idempotent.
    if attempt["native_id"] is not None or attempt["status"] in TERMINAL:
        raise c.CompanyError("Attempt already identifies a worker or is terminal")
    if native_id == n["root_id"] or any(a["native_id"] == native_id and _live(a) for a in n["attempts"].values()):
        raise c.CompanyError("Native ID already belongs to the root or another live attempt")
    attempt["native_id"] = native_id  # Record before attempting a fallible base-ledger binding.
    if attempt["phase"] == "build":
        task = s["tasks"][attempt["task_id"]]
        if native_id not in task["contributors"]:
            task["contributors"].append(native_id)
    if n["stop_requested"] or attempt["status"] == "stop-requested":
        attempt["status"] = "stop-requested"
        attempt["reconciliation_reason"] = "Launch returned after stop; interrupt and reconcile the actual worker."
    else:
        attempt["status"] = "launched"
        _bind(s, attempt)
    _history(attempt, attempt["status"], "Actual ID returned by host launch; ledger performed no launch.")
    return attempt


def acknowledged(s, attempt_id):
    return observe(s, attempt_id, "running", "Host acknowledged that the assigned worker started.")


def observe(s, attempt_id, status, evidence):
    attempt = _attempt(s, attempt_id)
    evidence = c.text(evidence, "observed runtime evidence")
    if status not in {"launched", "running", "waiting", "unknown"} or not _live(attempt):
        raise c.CompanyError("Use explicit completion/stopped confirmation for terminal runtime observations")
    if attempt["native_id"] is None and status != "unknown":
        raise c.CompanyError("No real native worker ID has been returned")
    attempt["last_observed_status"] = status
    if attempt["status"] != "stop-requested":
        attempt["status"] = "unknown" if attempt["binding"] == "reconciliation-required" else status
    _history(attempt, attempt["status"], evidence)
    return attempt


def finish(s, attempt_id, evidence):
    attempt = _attempt(s, attempt_id)
    evidence = c.text(evidence, "runtime completion evidence")
    if attempt["status"] == "completed":
        return attempt
    if not _live(attempt) or attempt["native_id"] is None:
        raise c.CompanyError("Completion requires an actual nonterminal native worker")
    if attempt["binding"] != "bound":
        attempt["binding"] = "reconciliation-required"
        attempt["reconciliation_reason"] = "Completed worker has no base assignment; reconcile its artifact and ownership before retry."
    attempt["status"] = "completed"
    attempt["last_observed_status"] = "completed"
    _history(attempt, "completed", evidence)
    return attempt


def fail_launch(s, attempt_id, reason):
    attempt = _attempt(s, attempt_id)
    reason = c.text(reason, "confirmed launch failure")
    if attempt["native_id"] is not None or not _live(attempt):
        raise c.CompanyError("A returned worker ID cannot be discarded as a failed launch")
    attempt["status"] = "launch-failed"
    _history(attempt, "launch-failed", reason)
    return attempt


def request_stop(s, attempt_id, reason):
    attempt = _attempt(s, attempt_id)
    reason = c.text(reason, "stop request reason")
    if _live(attempt):
        attempt["status"] = "stop-requested"
        _history(attempt, "stop-requested", reason)
    return attempt


def confirm_stopped(s, attempt_id, evidence, spent=0, basis="estimate"):
    attempt = _attempt(s, attempt_id)
    evidence = c.text(evidence, "confirmed stop and file reconciliation evidence")
    c.units(spent, "newly incurred effort")
    if basis not in {"estimate", "measured"}:
        raise c.CompanyError("Invalid incurred-effort basis")
    if attempt["status"] == "stopped":
        return attempt
    if not _live(attempt):
        raise c.CompanyError("Cannot confirm a different terminal attempt as stopped")
    task = c.get_task(s, attempt["task_id"])
    if attempt["binding"] == "bound":
        assigned = task["actor"] if attempt["phase"] == "build" else (task["review_assignment"] or {}).get("actor")
        if assigned != attempt["native_id"]:
            raise c.CompanyError("Base assignment changed; reconcile it before parking this worker")
        if not task["parked"]:
            note = evidence + (" Effort is an unmeasured zero placeholder; actual cost remains unknown." if spent == 0 and basis == "estimate" else "")
            c.park_task(s, task["id"], note, spent, basis)
    elif attempt["native_id"] and attempt["phase"] == "build":
        # A live launch that could not bind may still have touched files. Preserve
        # its contributor identity even though the coordinator must reconcile work.
        if attempt["native_id"] not in task["contributors"]:
            task["contributors"].append(attempt["native_id"])
    attempt["status"] = "stopped"
    attempt["last_observed_status"] = "stopped"
    attempt["binding"] = "bound" if attempt["binding"] == "bound" else "pending"
    attempt["reconciliation_reason"] = None
    _history(attempt, "stopped", evidence)
    return attempt


def request_company_stop(s, reason):
    n = _extension(s)
    reason = c.text(reason, "company stop reason")
    n["stop_requested"] = {"at": c.now(), "reason": reason}
    for attempt in n["attempts"].values():
        if _live(attempt):
            attempt["status"] = "stop-requested"
            _history(attempt, "stop-requested", reason)
    return n


def resume_company(s, evidence):
    """Caller must establish actual user resume; evidence does not grant authority."""
    n = _extension(s)
    evidence = c.text(evidence, "actual user resume evidence")
    n["stop_requested"] = None
    c.event(s, "native-company-resumed", "company", {"evidence": evidence, "notice": AUTHORITY})
    # Existing stop requests remain until their individual runtime reconciliation.
    return n


def reconcile(s, attempt_id, observed_status, evidence):
    attempt = _attempt(s, attempt_id)
    evidence = c.text(evidence, "runtime/file reconciliation evidence")
    if observed_status == "completed":
        if attempt["native_id"] is not None and attempt["binding"] != "bound" and not s["native"]["stop_requested"]:
            was_completed = attempt["status"] == "completed"
            _bind(s, attempt)
            if was_completed:
                attempt["status"] = "completed"
                _history(attempt, "completed", evidence)
                return attempt
        return finish(s, attempt_id, evidence)
    if observed_status == "stopped":
        return confirm_stopped(s, attempt_id, evidence)
    if observed_status == "launch-failed":
        return fail_launch(s, attempt_id, evidence)
    if observed_status not in {"launched", "running", "waiting", "unknown"}:
        raise c.CompanyError("Unsupported observed native runtime status")
    if attempt["native_id"] is None:
        return observe(s, attempt_id, observed_status, evidence)
    if not _live(attempt):
        raise c.CompanyError("Terminal attempts cannot be revived; reserve a new execution attempt")
    if s["native"]["stop_requested"]:
        return observe(s, attempt_id, observed_status, evidence)
    if observed_status != "unknown" and attempt["binding"] != "bound":
        _bind(s, attempt)
    attempt["last_observed_status"] = observed_status
    attempt["status"] = "unknown" if attempt["binding"] == "reconciliation-required" else observed_status
    _history(attempt, attempt["status"], evidence)
    return attempt


def validate_native(s):
    """Reject malformed extension data; absence leaves a normal base ledger valid."""
    c.validate(s)
    if "native" not in s:
        return
    try:
        n = s["native"]
        if not isinstance(n, dict) or type(n["schema_version"]) is not int or n["schema_version"] != 1:
            raise c.CompanyError("Unsupported native state schema")
        c.text(n["root_id"], "native root ID")
        for key in ("max_workers", "max_depth"):
            if type(n["limits"][key]) is not int or n["limits"][key] < 1:
                raise c.CompanyError("Invalid native worker/depth limit")
        if not isinstance(n["capabilities"], dict) or any(not isinstance(k, str) or type(v) is not bool for k, v in n["capabilities"].items()):
            raise c.CompanyError("Invalid native capabilities")
        if n["stop_requested"] is not None:
            c.text(n["stop_requested"]["reason"], "company stop reason")
            c.text(n["stop_requested"]["at"], "company stop timestamp")
        if n["product_profile"] is not None:
            profile = n["product_profile"]
            if not isinstance(profile["facts"], list):
                raise c.CompanyError("Invalid product facts")
            for fact in profile["facts"]:
                c.text(fact["statement"], "fact")
                c.text(fact["evidence"], "fact evidence")
            _strings(profile["assumptions"], "assumption")
            _strings(profile["constraints"], "constraint")
        if not isinstance(n["role_versions"], dict) or any(role not in s["organization"]["roles"] or type(v) is not int or v < 1 for role, v in n["role_versions"].items()):
            raise c.CompanyError("Invalid native role versions")
        if not isinstance(n.get("retired_roles", {}), dict):
            raise c.CompanyError("Invalid retired-role registry")
        for role, retirement in n.get("retired_roles", {}).items():
            c.require_role(s, role)
            c.text(retirement["reason"], "role retirement reason")
            c.text(retirement["at"], "role retirement timestamp")
        if not isinstance(n["organization_decisions"], list):
            raise c.CompanyError("Invalid organization decisions")
        for decision in n["organization_decisions"]:
            c.text(decision["reason"], "organization reason")
            c.text(decision["expected_benefit"], "expected benefit")
            _strings(decision["evidence"], "organization evidence", nonempty=True)
            for task in decision["affected_tasks"]:
                c.get_task(s, task)
        if not isinstance(n["attempts"], dict):
            raise c.CompanyError("Invalid native attempt registry")
        ids = set()
        for key, a in n["attempts"].items():
            if not re.fullmatch(r"A[0-9]{4,}", key) or a["id"] != key:
                raise c.CompanyError("Invalid native attempt ID")
            task = c.get_task(s, a["task_id"])
            if a["project"] != task["project"] or a["phase"] not in {"build", "review"} or a["status"] not in STATUSES:
                raise c.CompanyError("Invalid native task/phase/status")
            if a["binding"] not in {"pending", "bound", "reconciliation-required"}:
                raise c.CompanyError("Invalid native/base binding")
            c.units(a["estimate"], "native estimate")
            if not isinstance(a["paths"], list) or c.normalize_paths(a["paths"]) != a["paths"]:
                raise c.CompanyError("Invalid native owned paths")
            c.require_role(s, a["logical_manager"])
            c.require_role(s, a["role_id"])
            if type(a["depth"]) is not int or not 1 <= a["depth"] <= n["limits"]["max_depth"]:
                raise c.CompanyError("Invalid native depth")
            if a["parent_id"] == n["root_id"]:
                if a["depth"] != 1:
                    raise c.CompanyError("Invalid root-child depth")
            elif not any(parent["native_id"] == a["parent_id"] and parent["depth"] + 1 == a["depth"] for parent in n["attempts"].values()):
                raise c.CompanyError("Unknown physical native parent or inconsistent depth")
            if a["native_id"] is not None:
                c.text(a["native_id"], "actual native ID")
                if a["native_id"] == n["root_id"] or (_live(a) and a["native_id"] in ids):
                    raise c.CompanyError("Concurrent native IDs must be unique and distinct from root")
                if _live(a):
                    ids.add(a["native_id"])
            elif a["status"] in {"launched", "running", "waiting", "completed"} or a["binding"] == "bound":
                raise c.CompanyError("Observed launched/bound worker requires an actual host ID")
            if a["status"] == "launch-failed" and a["native_id"] is not None:
                raise c.CompanyError("A confirmed worker cannot be a failed launch")
            if a["binding"] == "reconciliation-required":
                c.text(a["reconciliation_reason"], "native reconciliation reason")
            if a["binding"] == "bound" and _live(a):
                actor = task["actor"] if a["phase"] == "build" else (task["review_assignment"] or {}).get("actor")
                if actor != a["native_id"]:
                    raise c.CompanyError("Live native/base actor mismatch requires reconciliation")
            if not isinstance(a["role_snapshot"], dict) or not isinstance(a["assignment_snapshot"], dict):
                raise c.CompanyError("Missing native assignment snapshots")
            if type(a["role_version"]) is not int or a["role_version"] < 1 or not isinstance(a["history"], list) or not a["history"]:
                raise c.CompanyError("Invalid native role version/history")
            for record in a["history"]:
                if record["status"] not in STATUSES:
                    raise c.CompanyError("Invalid native history status")
                c.text(record["at"], "native history timestamp")
                c.text(record["evidence"], "native history evidence")
        if sum(_live(a) for a in n["attempts"].values()) > n["limits"]["max_workers"]:
            raise c.CompanyError("Native registry exceeds its worker ceiling")
    except (KeyError, TypeError, AttributeError, RecursionError) as exc:
        raise c.CompanyError("Incomplete or corrupt native state; reconcile a known snapshot without resetting") from exc


def summary(s):
    n = _extension(s)
    attempts = n["attempts"].values()
    pending = _pending(s)
    return {"root_id": n["root_id"], "limits": copy.deepcopy(n["limits"]),
            "live_workers_and_reservations": sum(_live(a) for a in attempts),
            "available_worker_slots": n["limits"]["max_workers"] - sum(_live(a) for a in attempts),
            "pending_effort_reservations": sum(a["estimate"] for a in pending),
            "base_resources": c.resources(s), "stop_requested": copy.deepcopy(n["stop_requested"]),
            "retired_roles": copy.deepcopy(n.get("retired_roles", {})),
            "role_versions": copy.deepcopy(n["role_versions"]),
            "organization_decisions": copy.deepcopy(n["organization_decisions"]),
            "product_profile": copy.deepcopy(n["product_profile"]),
            "attempts": copy.deepcopy(n["attempts"]),
            "notice": "Operator-observed runtime evidence, not authentication. No workers or external actions are executed by this ledger."}
