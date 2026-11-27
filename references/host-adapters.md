# Host adapters: mapping the workflow to your agent

The skill's workflow is written in terms of six abstract operations. Map them to the tools your host actually exposes. If your host lacks an operation, say so in the parent conversation and continue with what is real. Never pretend a role ran.

| Operation | Codex (`collaboration.*`) | Claude Code |
|---|---|---|
| Spawn a worker with a complete brief | `collaboration.spawn_agent` | `Agent` tool (pick a `subagent_type`; the brief is the `prompt`) |
| Message an existing worker | `collaboration.send_message` | `SendMessage` |
| Give an idle worker a new task | `collaboration.followup_task` | `SendMessage` to the named/returned agent |
| List observed workers and state | `collaboration.list_agents` | `ListAgents` |
| Wait for progress/completion | `collaboration.wait_agent` | Completion notifications arrive automatically; end the turn or continue independent work |
| Stop a worker | `collaboration.interrupt_agent` | `TaskStop` |

## Rules that hold on every host

- **Identity is whatever the host returns.** Journal the returned ID/name via `attempt launched --native-id`. Never invent one.
- **Dispatch is not completion.** A returned tool call, a queued message or a worker saying "done" is not evidence. Read the artifact and run the checks.
- **Independent review needs a different worker.** A reviewer that contributed to the artifact is not independent, whatever title it has.
- **Capacity is real.** Count the parent, waiting managers and all running descendants before spawning.
- **Nesting varies.** Claude Code subagents generally cannot spawn their own subagents; keep managers *logical* and let the parent create every specialist, recording the true creator and the logical reporting line separately.
- **Background vs. foreground.** Where the host supports background workers, prefer them for independent tasks and keep the parent conversation responsive.

## Claude Code quick recipe

1. `attempt reserve <TASK> --phase build --parent <PARENT_ID> --manager <ROLE> --estimate 2`
2. Call the `Agent` tool with a self-contained brief (see [worker contracts](worker-contracts.md)). Subagents start without your conversation history.
3. `attempt launched <ATTEMPT> --native-id <RETURNED_AGENT_ID>`
4. When the worker reports back, read its actual output, then `attempt ack` / `attempt finish` and `company.py task submit` with real revision and evidence.
5. Reserve a **review** attempt and spawn a *fresh* `Agent` that never touched the artifact.

Tool names evolve. If a name above is wrong for your version, trust the tools your host lists, and send a fix via a pull request.
