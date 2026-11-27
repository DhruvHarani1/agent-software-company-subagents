# Examples

## Prompts that work well

Give an outcome, not a staffing plan. The CEO decides the team.

> Build a customer portal where customers can inspect invoices and request support. Keep me updated here.

> Understand this existing app, improve its slow checkout flow, and show me the evidence that it works.

> Make this service reliable enough for next week's pilot and fix the issues you can demonstrate.

## What the journal looks like

The CEO (your main chat) records state with the bundled CLI. These are real outputs from a fresh workspace.

```bash
python scripts/native_company.py --workspace ./proj init \
  --goal "Customer invoice portal" --root-id ceo-main \
  --workers 2 --depth 2 --budget 100 \
  --capability launch --capability message --capability wait --capability interrupt
```
```json
{ "status": "initialized", "name": "Subagent IT Company" }
```

```bash
python scripts/company.py --workspace ./proj status
```
```json
{
  "name": "Subagent IT Company",
  "revision": 0,
  "projects": [],
  "tasks": [],
  "resources": { "unit": "effort", "limit": 100.0, "accounted": 0, "measured": 0,
                 "estimated": 0, "reserved": 0, "remaining": 100.0,
                 "currency_cost": "unknown", "active": 0, "max_active": 2 }
}
```

`init` only writes local state. It never launches a worker. Your agent host does that, and the journal records what really happened. See [native runtime](../references/native-runtime.md) for the full attempt lifecycle.
