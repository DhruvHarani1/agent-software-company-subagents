# agent-software-company-subagents

An IT company of real native subagents inside one main conversation. Give the CEO a product outcome; it discovers the product, chooses and evolves roles and teams, delegates work, and coordinates independent review. Users do not need staffing commands or separate employee chats.

## Use

Keep this folder together and make its [SKILL.md](SKILL.md) available through your agent host's skill mechanism. Then give it an outcome such as: "Build a customer portal where customers can inspect invoices and request support."

The supported host must expose the native collaboration tools described in [native runtime](references/native-runtime.md). Python 3.10+ runs the bundled local journal without additional dependencies. The host launches real workers; the journal records attempts, resources, identities and evidence.

## Included

- CEO operating model and 80-role starting catalog across 18 departments.
- Product evidence and reasoned organization decisions.
- Versioned specialist profiles, retirement and reactivation.
- Native identity, capacity, ownership, stop/retry and contributor-history guards.
- Independent review tied to the exact artifact revision.

Read [worker contracts](references/worker-contracts.md), [journal inputs](references/journal-inputs.md), and the [action policy](references/safety-protocol.md) as needed. Role titles and records do not grant permissions. This is an active-session skill, not a background daemon.

## Verification

Run `python -B -m unittest discover -s tests -v` from the repository directory. The 1.0.0 edition passed 57 local tests and a real isolated native builder/reviewer walkthrough on Windows. Other hosts and live production behavior require their own verification.
