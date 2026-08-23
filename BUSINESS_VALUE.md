# Operations Copilot — business value

**Every number in this document is an assumption we made up.** None of it is
Capital.com data. We have no access to their case volumes, handling times, or
staffing. What follows is a transparent model: the inputs are stated, the
arithmetic is shown, and the inputs can be replaced with real figures in
minutes if anyone supplies them.

We would rather be obviously-estimating than quietly-wrong.

---

## 1. Where the time actually goes

The fourteen manual steps from the problem statement, with an assumed duration
for each, and what our system does to it.

| # | Step | Assumed | Our system |
|---|---|---|---|
| 1 | Open the case | 0.3 | automated |
| 2 | Identify the customer | 0.7 | automated |
| 3 | Review account information | 1.0 | automated |
| 4 | Review the case | 1.5 | automated |
| 5 | Find relevant customer documents | 2.0 | automated |
| 6 | Determine missing / expired / incorrect | 1.5 | automated |
| 7 | Find the relevant internal policy | 2.5 | automated |
| 8 | Interpret the policy | 1.5 | assisted |
| 9 | Decide what happens next | 1.0 | assisted |
| 10 | Draft the response | 3.0 | assisted |
| 11 | Update the internal case | 0.8 | on approval |
| 12 | Assign to another team | 0.4 | on approval |
| 13 | Send communication | 0.3 | on approval |
| 14 | Record what happened | 0.5 | automatic |
| | **Total** | **17.0 min** | |

**The important observation: 9.5 of those 17 minutes — 56% — is fetching and
cross-referencing, not deciding.** That is the part a computer should have been
doing all along, and it is the part we automated. We deliberately did not try
to automate step 9.

## 2. What replaces it

Three things still cost the operator time, and we have not pretended otherwise:

| | Cost | Why it doesn't go to zero |
|---|---|---|
| Read + verify retrieved context | 1.5 min | The operator must confirm the system fetched the right things. Trust-but-verify is the whole point of showing evidence. |
| Judgement (steps 8–10) | 2.5 min | Still human. Faster because the policy clause and document status are already on screen, not because the thinking is skipped. |
| Approve + execute | 0.2 min | One click, then update / assign / send / log happen together. |
| **Total** | **4.2 min** | |

**Saving: 12.8 minutes per case (75%).**

## 3. Three scenarios, because 75% deserves scepticism

*(Figures below match the interactive model exactly — it is the authority, so
there is only one set of numbers to defend.)*

A single number invites the question "says who?". So here is the range, driven
by how much verification the operator actually does:

| Scenario | Verify | Judgement retained | After | Saved | % |
|---|---|---|---|---|---|
| **Conservative** | 3.0 min | 70% | 7.5 min | 9.5 min | 56% |
| **Base** | 1.5 min | 45% | 4.2 min | 12.8 min | 75% |
| **Optimistic** | 1.0 min | 30% | 2.8 min | 14.2 min | 84% |

We quote the **conservative** figure when asked. It is still a majority
reduction, and it survives an operator who double-checks everything.

## 4. Capacity created

Two further assumptions:

- **Volume: 150 cases/week.** Placeholder from the problem statement.
- **Coverage: 65%.** Not every case is routine. Enhanced due diligence, fraud,
  and genuinely novel situations are not suitable for this and should not be
  forced through it. We assume roughly two thirds are document/KYC-shaped.

**Base case: 150 x 65% x 12.8 min = ~20.8 hours/week.**
Over a 46-week working year that is ~957 hours, or roughly **0.6 FTE** of
capacity returned — not headcount removed, capacity redirected to the cases
that actually need a human.

**Conservative case: ~15.4 hours/week.**

### Sensitivity (base scenario, hours/week)

| Volume | 40% coverage | 50% | 65% | 80% |
|---|---|---|---|---|
| 80/wk | 6.8 | 8.5 | 11.1 | 13.7 |
| 150/wk | 12.8 | 16.0 | 20.8 | 25.6 |
| 300/wk | 25.6 | 32.0 | 41.6 | 51.2 |
| 500/wk | 42.7 | 53.3 | 69.3 | 85.3 |

The model scales linearly, so the honest summary is: **the saving per case is
the finding; the total depends entirely on volume we do not know.**

## 5. Value that isn't hours

These matter and we are not going to put fake numbers on them.

- **Consistency.** The same policy clause is retrieved for the same case type
  every time. Policy lookup is currently the single longest manual step (2.5
  min assumed) and the easiest to do inconsistently under load.
- **Auditability.** Every consequential action is logged with the approver, the
  tool used, and the outcome — including failures. That is a regulatory
  artefact, not a nice-to-have.
- **Onboarding.** A new operator sees which policy applies and why, instead of
  learning where policies live.
- **Error reduction.** Document expiry is computed against today's date rather
  than eyeballed. We have not estimated the current error rate because we do
  not know it.

## 6. What this does not claim

- It does not remove headcount. It is human-in-the-loop by design; every
  customer-facing action still requires an approval.
- It does not handle complex cases, and pushing them through it would be worse
  than the status quo.
- The 4.2-minute assisted figure has never been measured with a real operator.
  It is an estimate of our own prototype, and the first thing we would test.
- Nothing here has been validated against Capital.com's actual operations.

## 7. How to replace our guesses with facts

Three numbers would turn this from a model into a business case:

1. Actual median handling time for document/KYC cases.
2. Actual weekly volume, split routine vs complex.
3. Actual proportion of cases resolved by a documentation request.

With those, section 4 recalculates in about ten minutes.
