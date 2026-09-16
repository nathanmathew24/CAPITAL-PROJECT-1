# Operations Copilot (Document Verification Agent)

A case-review copilot for operations teams handling KYC / document-verification cases. It retrieves the case, the customer, their documents, and the applicable policy clauses; shows its evidence; and then stops and asks a human to approve any action. Built for a hackathon, targeting a KYC/document-review workflow at a retail broker.

**This is a team project.** N (backend, systems, integration) built the retrieval, tool layer, and approval/audit mechanics described below. S ([Samyukth Kalathil](https://github.com/samm12331231)) built the reasoning/agent layer. Everything in this README describes the system as a whole; it is not solo work.

## Problem

Operations staff working document/KYC cases repeat the same 14-step process for every case: open it, identify the customer, review the account, review the case, find the customer's documents, work out what's missing or expired, find the relevant policy, interpret it, decide what to do, draft a response, update the case, maybe reassign it, send it, and log it. About 56% of that time (conservatively) is fetching and cross-referencing information — not making a judgement call. See [BUSINESS_VALUE.md](BUSINESS_VALUE.md) for the full time breakdown and the assumptions behind it (all clearly labeled as assumptions, not real operational data).

## Solution

The system automates the fetching and leaves the deciding to a human:

- **Retrieval** — one click pulls the case, identifies the customer, checks every document on file (expiry is recalculated against today's date, not read off a stale field), and retrieves the exact policy clauses that apply to this case type.
- **Reasoning** — a structured recommendation is generated from that retrieved context only. Every fact in it cites the tool call it came from. Confidence is derived from fact completeness (one clear case type, unambiguous document status, one applicable policy → high; anything missing or contradictory → low, which escalates automatically).
- **Execution with approval** — actions (request documents, escalate to compliance, etc.) are drafted from retrieved facts as fixed templates, not generated text, and require explicit human approval before anything executes. The approval check lives in the backend tool layer, *underneath* the agent's interface — not in the UI and not in the prompt — so it can't be talked around by prompt injection.
- **Idempotency** — every state-changing action carries an idempotency key; a duplicate approval is refused rather than double-sending a customer message.
- **Audit trail** — every action is logged with timestamp, approver, and outcome, including refusals. Message contents are deliberately not logged, so the audit trail can't become its own data-leak.

## Key features

- Evidence-first UI: every retrieved fact is shown with the tool call that produced it, not just a conclusion
- Policy clauses shown as retrieved text (not summarized), so a human can verify the citation directly
- Deterministic action drafting — the message template is code, not an LLM generation, built from the retrieved facts
- Hard backend-level approval gate on all four state-changing actions, independent of the agent/prompt layer
- Idempotency guard against duplicate execution
- Escalation path: cases outside the system's scope (e.g. enhanced due diligence) are routed to a human/compliance rather than handled
- Full audit log of actions, approvers, and outcomes
- All data in the demo is simulated — no real customer information

## Architecture

```
Case system (simulated) → Backend tool layer → Agent (reasoning) → Frontend (review + approve)
                                 │
                                 └── Approval gate + idempotency + audit log
                                     (enforced here, not in the UI or the prompt)
```

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI (see `backend/app`) |
| Agent / reasoning | Python (see `agent/`) |
| Frontend | TypeScript |
| Testing | pytest (`backend/app/tests`) |

## Installation

```bash
git clone https://github.com/nathanmathew24/DOCUMENT-VERIFICATION-AGENT.git
cd DOCUMENT-VERIFICATION-AGENT
pip install -r backend/requirements.txt
```

See `backend/INTEGRATION.md` for how the backend and agent layers connect, and the frontend directory for UI setup.

## Environment variables

This is a hackathon prototype using simulated data; no real credentials are required to run the demo build. Check `backend/app` for any provider keys the agent layer expects if you wire in a live LLM.

## Usage

```bash
# Backend
cd backend
uvicorn app.main:app --port 8000

# Reset demo state between runs
curl -s -X POST http://127.0.0.1:8000/api/demo/reset
```

Then start the frontend per its own setup and open the app — it loads a queue of simulated cases.

## Example

Open a case (e.g. an identity-document expiry). The system retrieves the case, customer, document status, and applicable policy clauses (e.g. KYC-02 §3.2), generates a cited recommendation, and drafts a document-request message for approval. Approving it executes once; approving the same action again is refused as a duplicate.

## Project structure

```
DOCUMENT-VERIFICATION-AGENT/
├── backend/
│   ├── app/                 # FastAPI app, tool layer, approval gate, tests
│   ├── INTEGRATION.md       # How backend and agent connect
│   └── requirements.txt
├── agent/                   # Reasoning / recommendation layer
├── frontend/                # Review-and-approve UI
├── BUSINESS_VALUE.md        # Time-savings model, all assumptions stated
└── DEMO_SCRIPT.md           # Full walkthrough of the system's behaviour
```

## Limitations

- Prototype built for a hackathon demo — six invented customers, simulated case data, simulated email sending. No real customer data anywhere in the system.
- Single case type (KYC/document review). Other case types would need new policy mappings and templates.
- The ~4-minute assisted-handling time in BUSINESS_VALUE.md is an estimate against this prototype, not a measurement from a real operator.
- The reasoning/agent layer's live-LLM wiring may or may not be connected depending on which build you're running — see DEMO_SCRIPT.md's "Track A / Track B" for both cases.

## Future improvements

- Time the assisted flow with a real operator to replace the estimated figure
- Widen beyond KYC to other document/case types
- Replace the three placeholder business-value inputs (real median handling time, real weekly volume, real % resolved by document request) with actual operational numbers

## Security notes

- No real customer data is used or stored; all cases are simulated
- The approval gate is enforced in the backend tool layer, independent of the UI and the prompt, specifically so it cannot be bypassed via prompt injection
- Audit log records actions/approvers/outcomes but deliberately excludes message contents

## License

No license specified.

## Contact

Nathan Mathew — [nxthxnmxthew7@gmail.com](mailto:nxthxnmxthew7@gmail.com) · [LinkedIn](https://www.linkedin.com/in/nathan-mathew-126273218/)
