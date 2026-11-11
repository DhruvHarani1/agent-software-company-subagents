# Coordinator journal inputs

These files and commands are internal mechanics for the CEO. The user gives an outcome; the coordinator discovers the product, chooses roles and fills in real context. Python does not make the staffing decision or launch native tools.

## Product model

Record observed facts with their sources and separate assumptions and constraints. Example JSON for `native_company.py product --file <file>`:

```json
{
  "name": "Customer support service",
  "goal": "Customers can create tickets and close only their own tickets",
  "facts": [
    {"statement": "The service uses Python and a local test suite", "evidence": "Read the project source and executed the existing test command"}
  ],
  "assumptions": ["User identifiers are nonempty strings"],
  "constraints": ["Use the existing codebase and local test environment"],
  "acceptance": ["Owner can close their ticket; another user and anonymous callers cannot"]
}
```

Replace example observations with what was actually established. A source string is an attestation, not verified telemetry or permission. Keep sensitive information out of stored profiles.

## Work and organization

Use the bundled company CLI to record a project and scoped tasks. Returned IDs, not example IDs, identify subsequent attempts:

```text
python <SKILL_DIR>/scripts/company.py --workspace <PROJECT_DIR> project plan "Ticket ownership" --goal "Only owners can close tickets" --owner md
python <SKILL_DIR>/scripts/company.py --workspace <PROJECT_DIR> task add "Owner-only ticket closure" --project <RETURNED_PROJECT_ID> --role backend-engineer --path tickets.py --path tests --acceptance "Allowed and forbidden callers are checked" --estimate 2
```

The CEO selects the role, paths, evidence requirements and resources based on product discovery. These are not questions for the user to answer.

Meaningful staffing decisions use `native_company.py organization --file <file>`:

```json
{
  "kind": "activate",
  "reason": "The next deliverable is a focused backend ownership correction",
  "evidence": ["The existing request handler and its tests expose the affected boundary"],
  "expected_benefit": "A scoped implementation followed by an independent verification",
  "affected_tasks": ["T0001"],
  "roles": ["backend-engineer", "code-reviewer"]
}
```

`kind` describes the decision; it does not execute it. Replace task IDs with existing affected work. Actual native launches and resulting identities are tracked separately.

## Added or evolved role

When the product needs a specialty missing from the library, use `native_company.py role <role-id> --file <file> --reason <observed-need>`. A card defines work, not new permissions:

```json
{
  "title": "Ticket Authorization Specialist",
  "mission": "Implement and check the ticket ownership boundary",
  "department": "backend",
  "reports_to": "backend-manager",
  "outputs": ["Scoped implementation", "Owner and forbidden-caller regression evidence"],
  "inputs": ["Current handler", "Acceptance criteria", "Existing test conventions"],
  "tools": ["Existing permitted local code and test tools"]
}
```

Keep reporting references valid and avoid cycles. The role profile used for an attempt must remain in its snapshot even if the current profile later evolves. A role named “administrator” is not an access grant. Managers remain accountable for useful outputs rather than ceremonial hierarchy.

## Native launch and observed completion

The full native sequence is in [native-runtime.md](native-runtime.md). The coordinator reserves admission, calls the real host tool, binds its actual returned ID, records actual acknowledgment, reads actual completion evidence, and only then records completion. Submission/review settlement follows completion.

```text
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> attempt show <ATTEMPT_ID>
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> status
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> report
```

If a host tool times out ambiguously, keep the attempt unknown and reconcile actual runtime workers. Only use `launch-failed` when the launch is known not to have started. Status, input files and role names cannot prove native activity by themselves.

## Resource and identity meaning

Effort estimates support admission and comparison; they are not measured token or currency usage. Explicitly account observed or estimated incurred effort on interrupted work. A zero default means no additional incurred effort was recorded, not proof that the worker cost nothing.

Native IDs come from real host observations. Use a separate non-contributor for independent evaluation. Reusing a completed idle native worker for a different task is possible only after admission and ownership checks; it does not erase earlier contributions or make the worker independent of its own artifacts.
