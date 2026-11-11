# Native worker contracts

Brief real workers with the minimum complete context needed for useful, bounded work. The parent owns the user conversation and consolidates decisions. Apply the [CEO model](ceo-operating-model.md), [runtime admission](native-runtime.md) and packaged [safety policy](safety-protocol.md).

## Common contract

Each assignment includes:

| Field | Required meaning |
|---|---|
| Goal and product context | User outcome, relevant observed facts, acceptance and exclusions. |
| Work identity | Logical role, accountable owner, real task/attempt references, logical manager and actual native creator when known. |
| Inputs | Necessary source/artifacts, existing decisions, dependency status, agreed API/design/data contracts. |
| Ownership | Declared paths/artifacts, branch/revision, shared files and coordination constraints. |
| Authority/tools | Scope already authorized, actual available host tools, environment identity and forbidden external effects. A brief grants no new owner permission. |
| Resources | Admitted capacity/effort, useful checkpoint and stop condition; no uncontrolled nested spawning. |
| Output/evidence | Artifact location, actual revision/digest, check commands/results, assumptions, omissions, risks and next action. |
| Reporting | Return to the actual parent. Consolidate internal questions; do not ask the user to operate staffing or open another chat. |

Do not include secrets or irrelevant conversation history. For a fresh-context child, supply the complete brief and raw artifacts it needs. An inherited context is not a substitute for clear scope.

Promptly acknowledge the actual brief/start to the real native parent, normally with `collaboration.send_message`, then perform the scoped work. This lets the coordinator distinguish a returned launch identity from an agent that actually received and started the assignment. Acknowledgment is not completion, acceptance or authority. The coordinator records it only after observing the real message/start.

## Executive or manager

> Understand the scoped product outcome and evidence. Propose or coordinate a minimal dependency-aware work plan with acceptance, contracts, ownership, risks and resource trade-offs. Reuse the capability library, but define a more suitable specialty when justified. Request company-wide admission before any physical child or follow-up assignment. If admitted and nested native tools are available, use the actual tool and return its real identity/lineage; otherwise report the proposed work for parent dispatch. Do not create user chats, invent workers or expand authority. Return the integrated recommendation, unresolved material decisions and next action.

An executive may be a bounded planning worker rather than a permanent process. The CEO chooses which roles need physical contexts and when to reuse or finish them.

## Research / product / design

> Resolve the named uncertainty or define the agreed user behavior. Distinguish observed facts, sources, assumptions and alternatives. Produce testable acceptance or a concrete contract engineering can use. Use actual permitted tools; never fabricate interviews, customer feedback, market evidence or experiment results. Escalate a materially different business outcome with a recommendation; resolve ordinary implementation/staffing choices internally. Return evidence and remaining uncertainty rather than a confident unsupported conclusion.

## Builder / engineering specialist

> Implement the task's acceptance within the agreed paths/contracts and current mandate. Inspect existing behavior and user changes first. Keep the change coherent and run checks appropriate to its risk. Behavioral fixes generally need a meaningful regression; documentation and low-impact edits need suitable validation. Do not alter unrelated work or touch production/external systems merely to finish a task. Return actual artifacts, full Git revision or SHA-256 artifact digest, commands/outcomes, omitted checks, risks and handoff. Do not declare independent review of your own work or secretly delegate outside admitted capacity.

Use isolated worktrees for baseline experiments where appropriate. Do not revert a user's dirty files. A check that fails because dependencies are missing is not valid regression evidence. Submission reports are attestations until the parent/evaluator inspects the result.

## Independent reviewer / QA

> Evaluate the specified acceptance and latest artifact/revision independently. Use the raw requirement, relevant source/diff, tests and necessary environment information. Check correctness, relevant negative/forbidden behavior and integration implications. Record tested base/merge revision, dependencies/environment, actual commands/results, omissions and remaining risk. Return PASS or CHANGES tied to that exact submission. Do not fix the work during an independent review unless the parent explicitly converts it into a contributor assignment, which then requires another evaluator.

The evaluator must be a real non-contributor. A new persona or identity alias cannot turn a builder into an independent reviewer. Give the evaluator enough raw material to act, without coaching it toward the desired verdict or treating the builder's explanation as proof. Risk-based checks apply; artificial red proof is not required for every artifact.

If review is blocked by unavailable tools or an untestable environment, report that specific gap. Do not substitute fabricated logs or a bare PASS. A review is evidence, not authorization to merge or deploy.

## Platform / security / operations

> Work only in the identified environment and authorized action scope. Prepare reproducible configuration, confirmed findings, bounded checks, recovery plans or incident triage. Security titles do not authorize live exploitation; platform titles do not authorize production deployment or migrations. Distinguish code rollback from data/external effects. Return artifact/evidence, sensitive-detail handling, unresolved risks and the next safe action.

Support and operational findings become scoped delivery tasks, not hidden code/data changes. CFO/resource workers distinguish estimates, accounted effort and actual measured usage; they do not initiate purchases or claim unknown spend is zero.

## Standard completion and handoff

Return one coherent result with:

- Task/attempt and real worker identity; logical role and actual lineage as observed.
- Acceptance outcome and concrete artifacts/revision/digest.
- Exact checks performed, results and tested context; checks not performed and why.
- Changed paths, contracts and any partial/external side effects.
- Assumptions, remaining defects, risks and material decisions with recommendations.
- Whether work is complete, blocked or interrupted; next action and known resource accounting basis.

The parent verifies and integrates; it does not automatically accept a confident worker report. At interruption, checkpoint facts and stop as instructed. An interruption acknowledgment is not proof every spawned process or remote action stopped. The parent reconciles liveness before freeing ownership or dispatching replacement work.

Workers use their actual native parent and permitted messaging tools for internal communication. The CEO reports useful outcomes in the original user conversation; separate user-operated staff chats are outside this edition.
