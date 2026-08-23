"""Audit trail for consequential actions.

Deliberately records *what happened*, not customer content. Email bodies, case
notes and customer names are never written here — only identifiers and outcome.
"""

import uuid
from datetime import datetime, timezone

from .store import store

SAFE_PARAM_KEYS = {
    "case_id",
    "customer_id",
    "assigned_team",
    "status",
    "case_type",
    "idempotency_key",
}


def record(
    *,
    action: str,
    actor: str,
    case_id: str | None,
    params: dict,
    result: str,
    approval_state: str,
    recommendation: str | None = None,
    error: str | None = None,
) -> str:
    audit_id = f"A{uuid.uuid4().hex[:10]}"
    store.audit_log.append(
        {
            "audit_id": audit_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "actor": actor,
            "case_id": case_id,
            "action": action,
            "params": {k: v for k, v in params.items() if k in SAFE_PARAM_KEYS},
            "recommendation": recommendation,
            "approval_state": approval_state,
            "result": result,
            "error": error,
        }
    )
    return audit_id


def entries(case_id: str | None = None) -> list[dict]:
    if case_id is None:
        return list(store.audit_log)
    return [e for e in store.audit_log if e["case_id"] == case_id]
