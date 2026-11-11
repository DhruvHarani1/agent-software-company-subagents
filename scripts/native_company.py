#!/usr/bin/env python3
"""Coordinator-side journal for native delegation; host tools execute workers.

The CEO runs these internally. Users supply product outcomes, not staffing flags.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from lib import company_state as c
from lib import native_state as n


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workspace", default=".")
    sub = p.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Initialize local company and native journal; no workers launched")
    init.add_argument("--goal", required=True)
    init.add_argument("--name", default="Subagent IT Company")
    init.add_argument("--root-id", required=True, help="Actual coordinator ID from the host")
    init.add_argument("--workers", type=int, default=2, help="Native assignment ceiling excluding coordinator; respect actual host limits")
    init.add_argument("--depth", type=int, default=2)
    init.add_argument("--budget", type=float, default=100)
    init.add_argument("--capability", action="append", default=[], help="Observed native capability, e.g. launch/message/wait/interrupt/nested_delegation")
    product = sub.add_parser("product", help="Record product facts and assumptions discovered by the CEO")
    product.add_argument("--file", type=Path, required=True)
    role = sub.add_parser("role", help="Define/evolve a scoped specialist role")
    role.add_argument("id")
    lifecycle = role.add_mutually_exclusive_group(required=True)
    lifecycle.add_argument("--file", type=Path)
    lifecycle.add_argument("--retire", action="store_true")
    lifecycle.add_argument("--activate", action="store_true")
    role.add_argument("--reason", required=True)
    decision = sub.add_parser("organization", help="Record a reasoned staffing/reorganization decision")
    decision.add_argument("--file", type=Path, required=True)
    attempt = sub.add_parser("attempt")
    ops = attempt.add_subparsers(dest="operation", required=True)
    reserve = ops.add_parser("reserve", help="Reserve admission before calling native tools")
    reserve.add_argument("task")
    reserve.add_argument("--phase", choices=["build", "review"], default="build")
    reserve.add_argument("--parent", required=True)
    reserve.add_argument("--manager", required=True, help="Logical manager role ID")
    reserve.add_argument("--estimate", type=float, default=1)
    launched = ops.add_parser("launched", help="Record an actual host-returned ID, including work requiring reconciliation")
    launched.add_argument("id")
    launched.add_argument("--native-id", required=True)
    for name in ("ack", "show"):
        command = ops.add_parser(name)
        command.add_argument("id")
    observe = ops.add_parser("observe")
    observe.add_argument("id")
    observe.add_argument("status", choices=["launched", "running", "waiting", "unknown"])
    observe.add_argument("--evidence", required=True)
    for name in ("finish", "launch-failed", "stop", "stopped", "reconcile"):
        command = ops.add_parser(name)
        command.add_argument("id")
        command.add_argument("--evidence", required=True)
        if name == "stopped":
            command.add_argument("--spent", type=float, default=0)
            command.add_argument("--basis", choices=["estimate", "measured"], default="estimate")
        if name == "reconcile":
            command.add_argument("--status", choices=["running", "waiting", "completed", "stopped", "unknown"], required=True)
    for name in ("stop", "resume"):
        command = sub.add_parser(name, help="Record coordinator dispatch control, not a runtime stop/resume call")
        command.add_argument("--evidence", required=True)
    sub.add_parser("status")
    sub.add_parser("report")
    return p


def payload(path):
    if path.stat().st_size > 1_048_576:
        raise c.CompanyError("Coordinator input must be at most 1 MiB")
    value = c.load_json(path)
    if not isinstance(value, dict):
        raise c.CompanyError("Coordinator input must be a JSON object")
    return value


def state(store):
    result = store.load()
    n.validate_native(result)
    return result


def owner_report(s):
    snapshot = n.summary(s)
    lines = [f"# {s['name']}: native company", "", s["mission"], "",
             "This is observed/journaled state; host tools execute real workers.", "", "## Native execution", "",
             json.dumps(snapshot, indent=2, ensure_ascii=True), "", "## Delivery", "", c.report(s)]
    return "\n".join(lines)


def execute(a):
    store = c.Store(a.workspace)
    if a.command == "init":
        capabilities = {key: True for key in a.capability}
        if not store.path.exists():
            s = c.initial_state(a.name, a.goal, max_active=a.workers, budget=a.budget)
            n.initialize(s, a.root_id, a.workers, a.depth, capabilities)
            n.validate_native(s)
            result = store.write(initial=s)
            # A bare company initializer may have won the lock after the exists
            # check. Verify persisted state rather than assuming ours was saved.
            persisted = store.load()
            if "native" in persisted:
                n.validate_native(persisted)
                return result
        existing = store.load()
        if "native" in existing:
            n.validate_native(existing)
            return {"status": "already-initialized", "name": existing["name"], "notice": "Existing goal, limits and work preserved."}

        def initialize(s):
            n.initialize(s, a.root_id, a.workers, a.depth, capabilities)
            n.validate_native(s)
            return {"status": "native-initialized", "name": s["name"]}
        return store.write(initialize)

    if a.command in {"status", "report"} or (a.command == "attempt" and a.operation == "show"):
        s = state(store)
        if a.command == "report":
            return owner_report(s)
        if a.command == "status":
            return n.summary(s)
        attempts = s["native"]["attempts"]
        if a.id not in attempts:
            raise c.CompanyError("Unknown attempt")
        return attempts[a.id]

    def mutate(s):
        n.validate_native(s)
        if a.command == "product":
            result = n.record_product(s, payload(a.file))
        elif a.command == "role":
            if a.retire:
                result = n.retire_role(s, a.id, a.reason)
            elif a.activate:
                result = n.activate_role(s, a.id, a.reason)
            else:
                result = n.define_role(s, a.id, payload(a.file), a.reason)
        elif a.command == "organization":
            result = n.organization_decision(s, payload(a.file))
        elif a.command == "stop":
            result = n.request_company_stop(s, a.evidence)
        elif a.command == "resume":
            result = n.resume_company(s, a.evidence)
        elif a.operation == "reserve":
            result = n.reserve(s, a.task, a.phase, a.parent, a.manager, a.estimate)
        elif a.operation == "launched":
            result = n.launched(s, a.id, a.native_id)
        elif a.operation == "ack":
            result = n.acknowledged(s, a.id)
        elif a.operation == "observe":
            result = n.observe(s, a.id, a.status, a.evidence)
        elif a.operation == "finish":
            result = n.finish(s, a.id, a.evidence)
        elif a.operation == "launch-failed":
            result = n.fail_launch(s, a.id, a.evidence)
        elif a.operation == "stop":
            result = n.request_stop(s, a.id, a.evidence)
        elif a.operation == "stopped":
            result = n.confirm_stopped(s, a.id, a.evidence, a.spent, a.basis)
        else:
            result = n.reconcile(s, a.id, a.status, a.evidence)
        n.validate_native(s)
        return result
    return store.write(mutate)


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        result = execute(a)
        print(result if isinstance(result, str) else json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (c.CompanyError, OSError, ValueError) as exc:
        print(f"native company: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
