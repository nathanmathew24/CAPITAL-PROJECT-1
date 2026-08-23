# Operations Copilot — Integration Guide

For the agent lead. Everything here is stable and testable today.
All data is **simulated**. No real Capital.com system is involved.

## Running

```bash
cd backend
python -m pip install -r requirements.txt
```

HTTP API (for the UI):

```bash
python -m uvicorn app.main:app --reload
```

Docs at http://127.0.0.1:8000/docs

MCP server (for the agent):

```bash
python -m app.mcp_server
```

## Connecting the MCP server to Claude Code

Add to `.mcp.json` at the project root:

```json
{
  "mcpServers": {
    "operations-copilot": {
      "command": "python",
      "args": ["-m", "app.mcp_server"],
      "cwd": "backend"
    }
  }
}
```

## Tools available

### Retrieval — read-only, safe to call freely

| Tool | Purpose |
|---|---|
| `search_customer(customer_id?, name?)` | Find a customer. Unknown ID returns 0 results, not an error. |
| `get_case(case_id)` | One case. |
| `get_customer_cases(customer_id, status?)` | That customer's cases only. |
| `get_customer_documents(customer_id)` | Documents with **live** expiry status. |
| `get_policy(policy_id?, case_type?)` | Internal policy text. |
| `get_case_audit(case_id)` | What has already been done on this case. |

### Action — change state, require human approval

`create_case`, `update_case`, `assign_case`, `send_email`

Every one takes an `approval` object:

```json
{ "approved_by": "ops.nathan", "approved_at": "2026-08-21T10:00:00Z" }
```

**This must originate from the operator in the UI.** The agent cannot construct
one. Calls without it return:

```json
{ "error": { "code": "approval_required", "message": "...", "details": {} } }
```

and nothing happens. This is enforced in `tools.py`, below the MCP layer — not
in the UI and not in the prompt, so it holds even if the agent is manipulated.

`send_email` additionally requires an `idempotency_key` so a retry cannot
double-send, and is **simulated** — nothing leaves the machine.

## Error codes

| Code | Meaning |
|---|---|
| `not_found` | Customer / case / policy does not exist |
| `invalid_input` | Malformed or missing parameters |
| `approval_required` | Action attempted without human approval |
| `duplicate_action` | Already done (e.g. same idempotency key, or already assigned to that team) |
| `delivery_failed` | Downstream failure (e.g. recipient account closed) |

Errors are always structured JSON, never a bare exception or prose.

## Case context endpoint (the vertical slice)

`GET /api/cases/{case_id}/context` assembles everything deterministically:

```json
{
  "case": {...},
  "customer": {...},
  "documents": [...],
  "policies": [...],
  "document_issues": ["identity_document is expired"]
}
```

Try `GET /api/cases/18492/context` — the worked example (Ahmed Ali, expired ID).

## Agent contract — RECEIVED, implemented, with 6 corrections

`OperationsCopilotResult` is implemented in `app/agent_contract.py` as Pydantic,
with the spec's prose cross-field rules enforced as validators. Post any agent
output to **`POST /api/agent/validate`** to check it against the contract; a 422
means the contract was broken and names the rule.

`POST /api/cases/{id}/recommendation` still returns **501** because no agent
process is running yet. The contract is settled; the runner is not.

### Corrections needed on the agent side

**1. `facts.source` was missing two tools.** Added `get_case` and
`get_case_audit`. A case is looked up by `case_id` via `get_case` —
`get_customer_cases` needs a `customer_id` you do not have yet, so workflow
step 2 cannot work as written. `get_case_audit` is what stops the agent
recommending an action that was already carried out.

**2. The action enum is NOT 1:1 with the action tools.** The spec says it is;
it is not. The mapping is now explicit in `ACTION_TO_TOOL`:

| agent action | backend tool |
|---|---|
| `no_action` | *(none — display only)* |
| `request_updated_document` | `send_email` |
| `request_missing_document` | `send_email` |
| `send_email` | `send_email` |
| `assign_case` | `assign_case` |
| `escalate` | `assign_case` (compliance) |
| `close_case` | `update_case` (status → closed) |

`create_case` exists as a tool but has no agent action. Fine if intentional.

**3. The worked example cites the wrong policy.** It uses
`KYC-04 / Section 3.2`. In the seeded data, **section 3.2 belongs to KYC-02
(Document Expiry)** — the clause that actually requires an updated document.
KYC-04 is Customer Communication, sections 4.1–4.3. Evals built on this example
will grade a wrong citation as correct.

**4. Other values in the example do not exist in the data.**

| example says | actual value |
|---|---|
| `case_type: missing_documentation` | `kyc_document_issue` |
| `Emirates ID` | `document_type: identity_document` |
| `account_status: Active` | `active` (lowercase enum) |

**5. `search_customer` does not error on an unknown id** — it returns
`count: 0`. Test case 2 expects `status: not_found`, so the agent must map an
empty result to that itself.

**6. Three error codes cannot occur during reasoning.**
`approval_required`, `duplicate_action` and `delivery_failed` are raised at
*execution* time, after human approval. Harmless to keep for symmetry, but the
agent should never emit them.

### What the backend does NOT take on trust

`requires_human_approval` from the agent is **advisory** — used for UI copy.
Enforcement is unchanged: `tools.py` demands a human `Approval` for every
mutating tool regardless of what the agent claims. An agent that sets the flag
to `false` still cannot execute anything. `/api/agent/validate` returns
`requires_approval_enforced`, derived from the mapped tool, which is the value
the backend will actually act on.

## Demo data

| Case | Customer | Scenario |
|---|---|---|
| 18492 | C1024 Ahmed Ali | Identity document **expired** — the main demo case |
| 18493 | C1025 Maria Georgiou | Proof of address **rejected** |
| 18494 | C1026 James Okafor | High risk, source of funds **missing** → must escalate (KYC-03 2.3) |
| 18495 | C1027 Elena Petrova | Withdrawal query, documents all clean |
| 18496 | C1028 Tomasz Nowak | Onboarding, proof of address **missing** |
| 18498 | C1029 Sofia Marchetti | Account **closed** — email send fails by design |

Reset state between demo runs: `POST /api/demo/reset`
