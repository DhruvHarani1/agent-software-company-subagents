<div align="center">

# 🏢 agent-software-company-subagents

**Turn one AI chat into a software company.**
A CEO that discovers your product, hires real subagents, and gets every result independently reviewed. You only state the outcome.

[![CI](https://github.com/DhruvHarani1/agent-software-company-subagents/actions/workflows/ci.yml/badge.svg)](https://github.com/DhruvHarani1/agent-software-company-subagents/actions/workflows/ci.yml)
[![npm](https://img.shields.io/npm/v/agent-software-company-subagents)](https://www.npmjs.com/package/agent-software-company-subagents)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

```bash
npx agent-software-company-subagents install
```

</div>

## Why

Multi-agent setups usually make *you* the project manager: pick roles, count agents, relay messages. This skill moves that job to a CEO inside your existing conversation.

- **Say the outcome.** "Build a customer portal where customers can inspect invoices and request support."
- **The CEO does the rest.** It studies your code and docs, designs a team that fits the work, and delegates to real native subagents.
- **Nothing is faked.** Worker IDs come from your host, completion needs evidence, and a role name is never treated as a running agent.
- **Independent review is enforced.** A reviewer that touched the artifact can't approve it. The journal checks contributor history against the exact revision.

## Install

```bash
# Claude Code (default, ~/.claude/skills)
npx agent-software-company-subagents install

# Only this project (./.claude/skills)
npx agent-software-company-subagents install --project

# Codex, or any folder
npx agent-software-company-subagents install --target codex
npx agent-software-company-subagents install --dir ./my-skills

npx agent-software-company-subagents doctor      # check Python + install locations
npx agent-software-company-subagents uninstall
```

Requires Node 16+ for the installer and Python 3.10+ for the local journal. There are no other dependencies. Prefer not to use npm? Copy this folder into your agent's skills directory.

## Use

Start a new session and ask:

> Use the agent-software-company-subagents skill to build a customer portal where customers can inspect invoices and request support. Keep me updated here.

More prompts and real journal output are in [examples](examples/README.md).

## How it works

```
You ── outcome ──▶ CEO (your main chat)
                    │  1. discover product, code, risks
                    │  2. choose roles from an 80-role / 18-department library
                    │  3. reserve capacity, then spawn real subagents
                    ▼
        builders ◀── briefs ── managers (logical) ── briefs ──▶ researchers
                    │  4. artifacts + evidence + revision
                    ▼
            independent reviewer (never a contributor)
                    │  5. PASS / CHANGES on the exact revision
                    ▼
You ◀── verified result, evidence, open risks ── CEO
```

The bundled Python journal (`scripts/`) records tasks, attempts, real worker identities, capacity, budget estimates and reviews. It **cannot** launch workers or prove they ran. Your host's native tools do that, and the journal keeps the CEO honest about it.

## What's included

- CEO operating model and an 80-role catalog across 18 departments, used as a starting library rather than a fixed org chart.
- Versioned specialist profiles with retirement and reactivation.
- Identity, capacity, ownership, stop/retry and contributor-history guards.
- Review tied to the exact artifact revision.
- A [safety policy](references/safety-protocol.md): roles and reviews never grant permission to merge, deploy, spend or publish.

Docs: [SKILL.md](SKILL.md) · [host adapters](references/host-adapters.md) · [native runtime](references/native-runtime.md) · [worker contracts](references/worker-contracts.md) · [journal inputs](references/journal-inputs.md) · [CEO model](references/ceo-operating-model.md)

## Supported hosts

| Host | Status |
|---|---|
| Codex (`collaboration.*` tools) | Verified in 1.0.0 on Windows |
| Claude Code (`Agent`, `SendMessage`) | Mapped in [host adapters](references/host-adapters.md); reports welcome |
| Others | Anything exposing spawn, message, list and stop tools; see the adapter guide |

## FAQ

**Is this a background daemon?** No. It works inside your active session and stops when the task ends.

**Does it run my code or spend money on its own?** No. External actions stay under your existing permissions and the safety policy.

**Why a journal at all?** Long multi-agent runs lose track of who did what. The journal gives recovery, honest accounting and enforceable review independence.

**Can I add my own roles?** Yes. The CEO defines new specialties on demand, or edit `templates/organization.json`.

## Development

```bash
npm test      # Node installer tests + 57 Python journal tests
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [CHANGELOG](CHANGELOG.md). MIT licensed.
