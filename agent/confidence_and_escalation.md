# Confidence & Escalation Rules

HIGH — ALL of:
- customer found (exactly one match)
- case found, case_type clear
- required document(s) found with unambiguous status
- exactly one applicable policy found
- no contradictions between facts

MEDIUM — ANY of:
- non-critical field missing
- document status present but expiry date missing
- policy matched by case_type inference, not exact match

LOW — ANY of:
- customer not found, or multiple ambiguous matches
- case not found
- required document missing entirely
- no policy found
- two+ policies apply and disagree
- any tool call errored or returned partial data

Escalation mapping (fixed, not model discretion):
- high    → approval required only if action is mutating
- medium  → approval required, recommendation shown with caveat
- low     → approval required, mandatory, no action beyond "escalate"