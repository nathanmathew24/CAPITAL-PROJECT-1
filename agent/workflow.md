# Operations Copilot — Reasoning Workflow

1. Parse request        → extract case_id from natural language
2. Retrieve case         → get_case(case_id)                [gives customer_id]
3. Retrieve customer     → search_customer(customer_id)
4. Retrieve documents     → get_customer_documents(customer_id)
5. Retrieve policy        → get_policy(case_type)
6. Retrieve audit trail    → get_case_audit(case_id)
7. Check for conflicts     → multiple policies? contradictory facts?
8. Determine confidence    → see confidence_and_escalation.md
9. Generate recommendation → action + reason (mapped via rule 10, not executed)
10. Decide approval requirement → based on the mapped tool
11. Emit structured JSON   → validate against POST /api/agent/validate