# Operations Copilot — demo script

**Target: 6 minutes.** The first 45 seconds are the problem, not the product.
Do not open on the dashboard.

Two speakers: **N** (systems, backend, integration) and **S** (agent, reasoning,
evaluation). Adjust if only one of you presents.

---

## Pre-flight (do this before you walk in)

```bash
curl -s -X POST http://127.0.0.1:8000/api/demo/reset
```

Then check, in order:

- [ ] Backend responds: `curl -s http://127.0.0.1:8000/health` → `{"status":"ok","data":"mock"}`
- [ ] Frontend loads, **6 cases** in the queue
- [ ] Audit trail **empty** (the app opens on **18496**, the newest case — that's
      expected; clicking 18492 is the first move of the demo)
- [ ] Browser at ~1280px, zoom 100%, tab **visible** (animations pause in a hidden tab)
- [ ] If the agent is running: confirm the badge on the AI panel says **Live**, not *Not connected*
- [ ] Close the "Paste agent output" panel — it is an integration tool, not part of the demo

Run the reset again between rehearsals. Actions are idempotent, so a second
send will be *refused* — correct behaviour, but confusing if unplanned.

---

## 0. Cold open — the problem (45s) · **N**

Screen: **not yet shared**, or on a blank slide.

> "An operations employee at a broker opens a case. To close it, they open the
> case, identify the customer, review the account, review the case, find the
> customer's documents, work out which one is expired or missing, find the
> internal policy, interpret it, decide what happens next, draft a message,
> update the case, maybe reassign it, send the message, and record what they
> did.
>
> Fourteen steps. We timed them out, and about **nine of the seventeen minutes
> is fetching and cross-referencing** — not deciding. That's the part a
> computer should have been doing all along.
>
> So we didn't build something that decides. We built something that does the
> fetching, shows its evidence, and then stops and asks."

*Share screen now.*

---

## 1. The queue (20s) · **N**

Screen: app open, queue visible.

> "This is one operations team's live queue. Six open cases. Everything you're
> about to see is simulated data — no real customer information anywhere in
> this system."

**Point at the "Simulated data" badge in the header.** Say it out loud. It
buys you enormous credibility and costs four seconds.

---

## 2. Case 18492 — retrieval (50s) · **N**

**Click case #18492.**

Expected on screen:

```
Case 18492 / kyc document issue
Identity document requires review

Ahmed Ali · C1024 · active · kyc operations · 1 issue

✓ Case retrieved              #18492 · kyc document issue
✓ Customer identified         Ahmed Ali · C1024 · active
! Documents checked           2 on file · 1 issue
! Identity document is expired  requires action
✓ Policy retrieved            KYC-01 · KYC-02 · KYC-03 · KYC-04 · OPS-01
```

> "One click. The system has pulled the case, identified the customer, checked
> every document they hold, and retrieved the policies that apply to this case
> type.
>
> It's showing its work deliberately. Each line is a real tool call against the
> case system — the operator can see *what* was retrieved, not just a
> conclusion. And the expiry isn't read off a field; it's recalculated against
> today's date, so this can't quietly go stale."

**Scroll to Documents, then Policy evidence. Expand KYC-02.**

> "There's the clause: KYC-02, section 3.2 — where an identity document has
> expired, request an updated one before approving further account changes.
> That's retrieved text, not a summary. If we're going to act on a policy, an
> auditor should be able to read the policy."

---

## 3. The recommendation (45s) · **S**

### Track A — agent connected

**Click "Request recommendation".**

> "Now the reasoning layer. It gets exactly the context you just saw — nothing
> else — and returns a structured result.
>
> Every fact carries the tool it came from, so nothing here is model knowledge.
> It cites the policy clause. It states its confidence. And it flags that this
> needs human approval."

**Point at the confidence pill and the approval line.**

> "Confidence isn't the model's mood — it's set by fact completeness. One
> customer, one clear case type, unambiguous document status, one applicable
> policy: high. Anything missing or contradictory drops it, and low confidence
> escalates automatically rather than the model deciding to be brave."

### Track B — agent not connected

Say this instead. **Do not hide it.**

> "The reasoning layer is my half and it isn't wired in for this build. You'll
> notice the panel says *not connected* rather than showing you something
> plausible — that's deliberate. We'd rather show you a gap than a mock.
>
> The contract between the two halves is agreed and enforced: the backend
> validates every field the agent returns and rejects anything that breaks the
> rules. What you're seeing is retrieval and execution working end to end, with
> the reasoning slot ready."

Then continue at step 4 — **the rest of the demo works unchanged.**

---

## 4. Approval and execution (60s) · **N**

**Click "Request documents".**

> "The system drafts the message. This text is a fixed template — deterministic
> code, not generated — and it's built from the retrieved facts: it names the
> document and the actual expiry date, and per KYC-04 it never mentions the
> customer's internal risk rating.
>
> The operator can edit any of it."

**Click "Approve & execute".**

Expected: `Executed. Email sent to customer C1024 (simulated).` and a new audit
row.

> "That went through because a human approved it. My name is on it."

**Now the important bit — click "Request documents" again, then "Approve & execute" again.**

Expected: `Not executed. An email with this idempotency key has already been sent.`

> "Same action, second time. Refused. A retry can't double-message a customer —
> and notice it says *not executed*. The UI never claims success when the
> backend failed."

---

## 5. The safety claim (45s) · **N**

> "The obvious question is whether the AI can do any of this on its own.
>
> It cannot. The approval check lives in the backend tool layer, underneath the
> interface the agent talks to — not in the UI, and not in the prompt. Prompt
> injection can't talk its way past it, because the check isn't made of words.
>
> We have a test that tries all four state-changing actions with no approval
> attached and asserts every one is refused with nothing changed."

*If asked, this is `test_mcp.py::test_agent_cannot_act_without_approval`, and
`python -m pytest app/tests -q` runs all 49 in about five seconds. Only offer
to run it if you have time — it's a strong close if the room is technical.*

---

## 6. When it should refuse — case 18494 (45s) · **N or S**

**Click case #18494.**

Expected:

```
Case 18494 / enhanced due diligence
James Okafor · C1026 · restricted · kyc operations · 2 issues
! Source of funds is missing
! Proof of address is expiring soon
```

> "Different case. High-risk customer, source of funds missing entirely.
>
> KYC-03 section 2.3 says a case like this must go to compliance and must
> **not** be resolved by customer operations. So the right answer here isn't a
> better email — it's don't handle this yourself."

**Click "Escalate to compliance", then approve.**

Expected: `Executed. Case 18494 assigned to compliance.` and the owner in the
header flips to **compliance**.

> "The system's job is to route it correctly and record why."

**Optional, if you have 15 seconds — click case #18495 (Elena Petrova).**

> "And when there's nothing wrong, it offers nothing. Documents all clean, so
> the document-request action is greyed out. A tool that always has a
> suggestion is a tool that will eventually suggest something wrong."

---

## 7. Value and close (45s) · **N**

**Scroll to the audit trail.**

> "Everything we just did is recorded — timestamp, action, approver, outcome,
> including the refusal. We deliberately don't log message contents, so the
> audit trail can't become its own data-leak.
>
> On the numbers: our assumptions, not Capital.com's — we don't have their
> data. Seventeen minutes a case today, about four with this. Even on our most
> conservative assumptions, where the operator re-checks everything, it's a
> **56% reduction — roughly fifteen hours a week** at a hundred and fifty cases.
>
> That's not headcount removed. It's the fetching taken off people so they
> spend their time on the cases that actually need judgement."

**Close:**

> "AI does the retrieval. Policy does the reasoning. A human does the
> approving. And everything that happens is written down."

---

## Q&A — the five you should expect

**"Could the AI send an email by itself?"**
No. The check is in the tool layer beneath the agent's interface, and there's a
test that proves all four action tools refuse without approval. Offer to run it.

**"What if the AI is wrong?"**
Then the operator sees it's wrong, because every fact shows its source and the
policy text is on screen. That's the reason we show evidence rather than a
verdict. And it can't act on being wrong without a human.

**"Where did these numbers come from?"**
We made them up, and we say so on the page. Give them three real numbers —
median handling time, weekly volume, share of cases resolved by a document
request — and it recalculates in ten minutes.

**"Is this real customer data?"**
No. Six invented customers. Email sending is simulated — nothing leaves the
machine.

**"What would you do next?"**
Time it with a real operator, because the four-minute figure is our estimate of
our own prototype. Then widen the case types beyond KYC.

---

## If something breaks

| Symptom | Do this |
|---|---|
| Queue empty / "Backend unavailable" | Backend is down. `python -m uvicorn app.main:app --port 8000` in `backend/`. There's a Retry button. |
| Action says "already been sent" unexpectedly | You didn't reset. Say "that's the duplicate guard" — it's a feature, keep going. |
| Nothing animates | Tab was hidden. Harmless; the data is correct. |
| Agent panel errors | Switch to Track B wording and continue. Nothing downstream depends on it. |

**Never** improvise a claim about what the system does. If something doesn't
work, say what it does instead. The one thing that would actually sink this
demo is being caught overstating it.
