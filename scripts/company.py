#!/usr/bin/env python3
"""Local company planning/coordination CLI. Standard library; no remote side effects."""
from __future__ import annotations

import argparse
import json
import sys
from lib import company_state as c


def validate_native_state(state):
    """Load the extension only for native companies; base ledgers still work."""
    if "native" in state:
        from lib import native_state as n
        n.validate_native(state)


class NativeAwareStore(c.Store):
    """Keep base-CLI mutations inside the native registry's invariants too."""

    def load(self):
        state = super().load()
        validate_native_state(state)
        return state

    def write(self, callback=None, initial=None):
        if initial is not None:
            validate_native_state(initial)

        def checked(state):
            result = callback(state)
            validate_native_state(state)
            return result

        return super().write(checked if callback is not None else None, initial=initial)


def completed_attempt(state, task_id, actor, phase):
    """Correlate a real completed attempt; an agent name is not completion proof."""
    task = c.get_task(state, task_id)
    used = {record.get("native_attempt") for record in task["submissions"] + task["reviews"]}
    matches = [attempt for attempt in state["native"]["attempts"].values()
               if attempt["task_id"] == task_id and attempt["phase"] == phase
               and attempt["native_id"] == actor and attempt["status"] == "completed"
               and attempt["binding"] == "bound" and attempt["id"] not in used]
    if len(matches) != 1:
        raise c.CompanyError("Exactly one unused completed, bound native attempt for this task/actor/phase is required; reconcile native execution first")
    return matches[0]["id"]


def reconcile_completed_blocker(state, task_id):
    """Clear a completed assignment's blocker without restarting a worker."""
    from lib import native_state as n
    task = c.get_task(state, task_id)
    if not task["blocked"] or task["parked"] or not task["checkpoint"]:
        raise c.CompanyError("Native resume can only clear a reconciled blocked checkpoint after completed execution; use native admission for workers")
    if any(attempt["task_id"] == task_id and attempt["status"] not in n.TERMINAL
           for attempt in state["native"]["attempts"].values()):
        raise c.CompanyError("Native attempt is still live or uncertain; reconcile it before clearing the blocker")
    if task["state"] == "in-progress":
        actor, phase = task["actor"], "build"
    elif task["state"] == "review" and task["review_assignment"]:
        actor, phase = task["review_assignment"]["actor"], "review"
    else:
        raise c.CompanyError("Native blocker reconciliation requires an unfinished build or review assignment")
    completed_attempt(state, task_id, actor, phase)
    return c.resume_task(state, task_id)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workspace", default=".", help="Existing project directory; state lives in .agent-company/")
    sub = p.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Preview company configuration; --apply initializes local state only")
    init.add_argument("--name", default="Agent IT Company")
    init.add_argument("--mission", default="Deliver verified software outcomes within the owner's mandate.")
    init.add_argument("--preset", choices=c.PRESETS, default="startup")
    init.add_argument("--max-active", type=int)
    init.add_argument("--budget", type=float, default=100, help="Effort units, not currency or measured tokens")
    init.add_argument("--apply", action="store_true")
    org = sub.add_parser("org", help="Inspect role catalog; uses company snapshot if initialized")
    org.add_argument("--role")
    project = sub.add_parser("project")
    ps = project.add_subparsers(dest="operation", required=True)
    plan = ps.add_parser("plan", help="Record a project goal; does not invent or execute tasks")
    plan.add_argument("title")
    plan.add_argument("--goal", required=True)
    plan.add_argument("--owner", default="md")
    task = sub.add_parser("task")
    ts = task.add_subparsers(dest="operation", required=True)
    add = ts.add_parser("add")
    add.add_argument("title")
    add.add_argument("--project", required=True)
    add.add_argument("--role", required=True)
    add.add_argument("--acceptance", action="append", required=True)
    add.add_argument("--depends", action="append", default=[])
    add.add_argument("--path", action="append", default=[])
    add.add_argument("--estimate", type=float, default=1)
    ts.add_parser("queue", help="List readiness, dependency, capacity and budget reasons")
    show = ts.add_parser("show")
    show.add_argument("id")
    start = ts.add_parser("start", help="Record actual host assignment; does not spawn an agent")
    start.add_argument("id")
    start.add_argument("--actor", required=True)
    submit = ts.add_parser("submit")
    submit.add_argument("id")
    submit.add_argument("--revision", required=True)
    submit.add_argument("--artifact", required=True)
    submit.add_argument("--evidence", required=True)
    submit.add_argument("--actual", type=float)
    check = ts.add_parser("checkpoint")
    check.add_argument("id")
    check.add_argument("--next", required=True)
    check.add_argument("--blocked", action="store_true")
    park = ts.add_parser("park", help="Record a stopped worker; release capacity while preserving phase and incurred effort")
    park.add_argument("id")
    park.add_argument("--next", required=True)
    park.add_argument("--spent", type=float, required=True)
    park.add_argument("--basis", choices=["estimate", "measured"], default="estimate")
    move = ts.add_parser("transition", help="Record verified integration/release/closure, not execute it")
    move.add_argument("id")
    move.add_argument("state", choices=["integrated", "released", "closed"])
    move.add_argument("--evidence", required=True)
    transfer = ts.add_parser("handoff")
    transfer.add_argument("id")
    transfer.add_argument("--actor", required=True)
    transfer.add_argument("--evidence", required=True)
    review = sub.add_parser("review")
    rs = review.add_subparsers(dest="operation", required=True)
    begin = rs.add_parser("start")
    begin.add_argument("id")
    begin.add_argument("--reviewer", required=True)
    begin.add_argument("--estimate", type=float, default=1)
    finish = rs.add_parser("finish")
    finish.add_argument("id")
    finish.add_argument("--reviewer", required=True)
    finish.add_argument("--verdict", choices=["PASS", "CHANGES"], required=True)
    finish.add_argument("--revision", required=True)
    finish.add_argument("--evidence", required=True)
    finish.add_argument("--actual", type=float)
    resume = sub.add_parser("resume", help="Clear a reconciled blocker, preserving the delivery stage")
    resume.add_argument("id")
    decision = sub.add_parser("decision", help="Record a sourced decision, not create authorization")
    decision.add_argument("question")
    decision.add_argument("--outcome", required=True)
    decision.add_argument("--source", required=True)
    decision.add_argument("--owner", default="md")
    for command in ("status", "budget", "report"):
        sub.add_parser(command)
    return p


def execute(a):
    store = NativeAwareStore(a.workspace)
    if a.command == "init":
        state = c.initial_state(a.name, a.mission, a.preset, a.max_active, a.budget)
        if a.apply:
            return store.write(initial=state)
        return {"status": "preview-only", "name": state["name"], "mission": state["mission"], "preset": state["preset"],
                "limits": state["limits"], "departments": len(state["organization"]["departments"]),
                "roles": len(state["organization"]["roles"]), "destination": str(store.path),
                "notice": "Use --apply to write local state. No instruction files or external services are changed."}
    if a.command == "org":
        org = store.load()["organization"] if store.path.exists() else c.organization()
        if a.role:
            if a.role not in org["roles"]:
                raise c.CompanyError("Unknown role")
            return org["roles"][a.role]
        return org
    if a.command in {"status", "budget", "report"}:
        state = store.load()
        if a.command == "budget":
            return c.resources(state)
        if a.command == "report":
            return c.report(state)
        return {"name": state["name"], "revision": state["revision"], "projects": list(state["projects"].values()),
                "tasks": list(state["tasks"].values()), "resources": c.resources(state)}
    if a.command == "task" and a.operation in {"show", "queue"}:
        s = store.load()
        if a.operation == "show":
            return c.get_task(s, a.id)
        return [{"id": t["id"], "role": t["role"], "state": t["state"], "dispatchable": c.dispatch_reason(s, t) is None,
                 "reason": c.dispatch_reason(s, t)} for t in s["tasks"].values()]

    def mutate(s):
        if "native" in s and ((a.command == "task" and a.operation in {"start", "handoff", "park"}) or
                              (a.command == "review" and a.operation == "start")):
            raise c.CompanyError("Native companies require native_company.py to reserve/register/reconcile actual workers; direct assignment changes would bypass native admission")
        if a.command == "project":
            return c.add_project(s, a.title, a.goal, a.owner)
        if a.command == "resume":
            return reconcile_completed_blocker(s, a.id) if "native" in s else c.resume_task(s, a.id)
        if a.command == "decision":
            c.require_role(s, a.owner)
            result = {"id": f"D{len(s['decisions']) + 1:04d}", "question": c.text(a.question, "question"),
                      "outcome": c.text(a.outcome, "outcome"), "source": c.text(a.source, "source"), "owner": a.owner, "at": c.now()}
            s["decisions"].append(result)
            c.event(s, "decision-recorded", result["id"], result)
            return result
        if a.command == "review":
            if a.operation == "start":
                return c.start_review(s, a.id, a.reviewer, a.estimate)
            attempt = completed_attempt(s, a.id, a.reviewer, "review") if "native" in s else None
            result = c.review_task(s, a.id, a.reviewer, a.verdict, a.revision, a.evidence, a.actual)
            if attempt is not None:
                result["reviews"][-1]["native_attempt"] = attempt
            return result
        if a.operation == "add":
            return c.add_task(s, a.project, a.title, a.role, a.acceptance, a.depends, a.path, a.estimate)
        if a.operation == "start":
            return c.start_task(s, a.id, a.actor)
        if a.operation == "submit":
            attempt = completed_attempt(s, a.id, c.get_task(s, a.id)["actor"], "build") if "native" in s else None
            result = c.submit_task(s, a.id, a.revision, a.artifact, a.evidence, a.actual)
            if attempt is not None:
                result["submissions"][-1]["native_attempt"] = attempt
            return result
        if a.operation == "checkpoint":
            return c.checkpoint(s, a.id, a.next, a.blocked)
        if a.operation == "park":
            return c.park_task(s, a.id, a.next, a.spent, a.basis)
        if a.operation == "handoff":
            return c.handoff(s, a.id, a.actor, a.evidence)
        return c.transition(s, a.id, a.state, a.evidence)
    return store.write(mutate)


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        result = execute(a)
        print(result if isinstance(result, str) else json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (c.CompanyError, OSError) as exc:
        print(f"company: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
