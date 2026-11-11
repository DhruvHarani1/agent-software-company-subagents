# Native runtime bridge

Native delegation is performed with the host's actual `collaboration` tools. Local Python commands record planning, attempts, identities and evidence; they cannot invoke MCP/native tools from a shell. Follow the [CEO model](ceo-operating-model.md), [worker contracts](worker-contracts.md) and packaged [safety policy](safety-protocol.md).

## One parent conversation

The CEO retains the user dialogue. Native subagents have internal delegated contexts and return work through their parent. Do not create or fork user-owned chats/threads for employees. Internal native lineage and logical company reporting are separate records.

If the host does not expose the required native tools, report that limitation. Continue useful authorized local work where possible; do not label a text-only role assignment as a running subagent. The skill does not install a new runtime, bypass capacity or run continuously after the active task ends.

## Actual tool semantics

| Tool | Actual role in this workflow |
|---|---|
| `collaboration.spawn_agent` | Creates a native child. Supply a permitted task name and complete brief; capture the actual returned agent/canonical-task reference. Dispatch is not completion. |
| `collaboration.send_message` | Sends information to an existing agent. It does not trigger a new turn for an idle agent. Delivery can wait for a sampling/tool boundary. |
| `collaboration.followup_task` | Supplies new work to an existing agent and triggers it when idle. Admit this new work before triggering it. |
| `collaboration.list_agents` | Retrieves observed runtime agents/state/lineage for reconciliation. Do not manufacture a response schema or infer unobserved external process termination. |
| `collaboration.wait_agent` | Waits for an update notification or timeout; actual worker messages/status arrive through the host. A timeout is not failure or completion. |
| `collaboration.interrupt_agent` | Requests interruption and returns the previous state. The agent remains addressable; inspect subsequent state and outstanding work before releasing resources. |

Use these as native tool calls, not shell command names. Do not imply a ledger operation executed them. In this host they are separate collaboration tools, not nested `functions.exec` helpers.

## Dispatch and admission

Before each native start, reconcile the company's registered attempts with observed runtime state. Check scope/authorization, dependencies, artifact/path ownership, available host slots and reserved effort. Count actual coordinator/manager/child occupancy and all active descendants, not just the current department. Catalog roles consume no slots until instantiated.

Reserve an attempt before a new spawn or follow-up, then call the native tool. Bind its actual returned identity and creator lineage after success. An intended role name is not a worker ID. If the result is ambiguous, record it as unresolved and reconcile before retrying; otherwise a duplicate native child can run the same task.

An example `spawn_agent` argument shape supported by this host is:

```json
{
  "task_name": "api_contract",
  "fork_turns": "none",
  "message": "Acknowledge the actual assignment to your parent promptly, then create the scoped API contract described in this complete brief. Return the artifact, evidence, limitations and next action. Do not expand scope or spawn children without company admission."
}
```

Replace that abbreviated example with the actual [worker contract](worker-contracts.md) and necessary raw artifacts. `fork_turns: "none"` starts without conversation history, so the brief must be self-contained. A full-history fork is appropriate only when the task needs that context. Inherit the runtime's model/settings unless the actual host/user policy authorizes a supported override.

Record the real returned target for later `send_message`, `followup_task`, `list_agents` reconciliation or interruption. Do not invent IDs in examples and then journal them as actual workers.

## Coordinator-side journal sequence

These are internal operator commands, not staffing instructions for the user. Substitute the actual installed package/workspace paths, returned task/attempt IDs and host-provided identities. The user supplies the outcome; the CEO selects limits within the real host constraints and prepares the product/work records.

```text
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> init --goal <USER_OUTCOME> --root-id <ACTUAL_COORDINATOR_ID> --workers 2 --depth 2 --budget 100 --capability launch --capability message --capability wait --capability interrupt
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> product --file <ACTUAL_PRODUCT_MODEL_JSON>
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> organization --file <ACTUAL_ORGANIZATION_DECISION_JSON>
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> attempt reserve <TASK_ID> --phase build --parent <ACTUAL_PARENT_ID> --manager <LOGICAL_MANAGER_ROLE> --estimate 2
```

`init` writes local state; it does not launch workers. `--workers` is an internal assignment ceiling excluding the coordinator, not proof those runtime slots exist. Declare only observed capabilities; add `nested_delegation` only where the host supports it. The CEO records actual product evidence and role/organization decisions; the bundled company CLI supplies projects/tasks. Read [journal inputs](journal-inputs.md) for concrete JSON and task commands rather than inventing fields or task IDs.

After reservation, make the actual native `spawn_agent` or admitted `followup_task` call. Then journal the returned real identity:

```text
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> attempt launched <ATTEMPT_ID> --native-id <ACTUAL_WORKER_ID>
```

Ask the worker to acknowledge the brief promptly through its actual native parent, normally using `collaboration.send_message`, before returning its scoped result. Observe that real acknowledgment/start, then record it:

```text
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> attempt ack <ATTEMPT_ID>
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> attempt observe <ATTEMPT_ID> running --evidence <ACTUAL_OBSERVATION>
```

`launched` alone is not acknowledgment. When the actual runtime result is complete and observed, finish the native attempt, then record the checked company submission:

```text
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> attempt finish <ATTEMPT_ID> --evidence <ACTUAL_COMPLETION_OBSERVATION>
python <SKILL_DIR>/scripts/company.py --workspace <PROJECT_DIR> task submit <TASK_ID> --revision <ACTUAL_FULL_SHA_OR_SHA256_DIGEST> --artifact <ACTUAL_ARTIFACT> --evidence <ACTUAL_CHECK_EVIDENCE>
python <SKILL_DIR>/scripts/native_company.py --workspace <PROJECT_DIR> attempt reserve <TASK_ID> --phase review --parent <ACTUAL_PARENT_ID> --manager <LOGICAL_REVIEW_MANAGER_ROLE> --estimate 1
```

Finishing the native attempt releases its native assignment slot only. Company submission settles the build effort/assignment and must consume a completed matching bound attempt; it does not perform the checks. Repeat the actual launch/follow-up, identity binding, acknowledgment and completion observation with a genuine independent evaluator. Finish that native review attempt before recording `company.py review finish` for its actual reviewer, exact latest revision, PASS/CHANGES and evidence. Completion must not be reused to satisfy another submission/review.

An observed launch known never to have started can use `attempt launch-failed --evidence ...`. An ambiguous launch must instead remain unresolved, for example `attempt observe <ID> unknown --evidence ...`; it holds admission until reconciled. Do not retry blindly or label uncertain runtime work as never launched.

## Logical managers and native nesting

The CEO may delegate delivery management or technical coordination when it adds value. A manager can then create native specialists only after company-wide capacity admission, with nested delegation actually supported by its host context. A parent's approval is insufficient if global capacity is full.

Avoid slot deadlock: a waiting manager still exists physically and may consume a slot. Queue specialists, finish a manager's bounded planning phase, or have the CEO physically create the specialist while preserving the logical management line. Record the true creator/parent and the logical reporting role separately. Never claim a logical manager used tools it did not use.

Managers report subtree children, capacity requests and outcomes to the CEO. They must not secretly fan out another full organization or allocate a new budget independently. Native descendants inherit only the task's permitted scope, not extra authority from their title.

## Bounded progress and reuse

Use messages for actual contract changes, new evidence, handoffs and blocker resolution. Use `followup_task` for an admitted new assignment to an idle existing agent. Reusing an agent does not erase its contributor history or make it eligible to review its own work.

Some hosts cap total created contexts as well as simultaneous active work. Prefer an eligible actual idle worker and `followup_task` when a new spawn would hit that limit. Bind the same real native identity to the new admitted attempt; never invent another ID or reuse a contributor for its own independent review. Completed attempts remain historical even when their physical worker is reused.

Wait through bounded native notifications while continuing independent work where useful. Maintain user updates and avoid busy polling. Observe completion and read the actual final artifact/evidence before marking an attempt complete. A tool call returning, a message being queued or a worker saying “done” does not prove acceptance or stopped external side effects.

Keep role/context reuse bounded: send the changed facts and necessary artifacts rather than replaying the whole company history. If context is stale or unsuitable, use an admitted fresh child and a complete handoff. Preserve identity lineage and earlier contribution facts across replacements.

## Stop, reconcile and release

On cancellation, failed dispatch, runtime disappearance, tool error or restart:

1. Preserve the attempt record, last known actual identity, role, owner, phase, paths, revision and accounted/reserved effort.
2. Observe current native state with the real runtime tools. If interruption is needed, call `interrupt_agent` for the actual target, then inspect subsequent state/messages.
3. Reconcile files, commands/sessions, partial artifacts and external effects. Native interruption does not guarantee an already-started shell/process or remote operation stopped.
4. Release task ownership and reservations only when their real work is confirmed stopped. If liveness remains ambiguous, keep the attempt unresolved and avoid overlapping reassignment.
5. Account known incurred effort without pretending it is measured telemetry. A stopped attempt may still have cost or useful artifacts.
6. Resume or replace only after checking current dependencies, paths, capacity, budget, actual identity and independent-review eligibility.

Do not delete attempt history, alias a contributor or reset state to manufacture a clean run. A durable journal supports recovery but cannot authenticate a native session or force a process to stop.

`native_company.py stop --evidence ...` and `resume --evidence ...` control the journal's dispatch latch only. `attempt stop` records a stop request; neither command interrupts a runtime agent. Perform the actual interruption and inspect liveness before `attempt stopped --evidence ... --spent <UNITS> --basis estimate|measured`. Use `attempt reconcile --status running|waiting|completed|stopped|unknown --evidence ...` to record the observed outcome after uncertainty. Do not release an unknown live attempt because its record was inconvenient.

If a task has a blocked checkpoint after its native worker completed, reconcile the actual blocker first. The bundled `company.py resume <TASK_ID>` can clear only that nonparked checkpoint when an unused completed/bound attempt matches the actual assignment and no native work on the task remains live. It cannot restart a worker or bypass admission. Parked assignments require a new native admission and reconciled handoff.

## Evidence boundary

Workers perform actual actions with their available host tools; the bridge records their outcomes. Before accepting output, verify artifacts and relevant checks against the task acceptance. A builder's latest revision/digest and an independent evaluator's tested context must agree. Record missing capabilities and skipped checks honestly.

External posts, merge, deployment, publication, messages, purchases and production operations remain governed by actual user/host authority. Native delegation never converts those actions into implicitly permitted internal company work.
