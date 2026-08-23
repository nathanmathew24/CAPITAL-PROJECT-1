"""The tool layer. All business logic lives here; the HTTP layer is a thin wrapper.

Two classes of tool:
  RETRIEVAL — read-only, safe for the agent to call freely.
  ACTION    — mutates state or contacts the customer. Requires an Approval that
              originated from a human operator, never from the agent.
"""

from datetime import date, datetime, timezone

from . import audit
from .errors import (
    ApprovalRequiredError,
    DeliveryError,
    DuplicateActionError,
    NotFoundError,
    ValidationError,
)
from .models import (
    ActionResult,
    Approval,
    AssignCaseIn,
    Case,
    CreateCaseIn,
    Customer,
    Document,
    GetCustomerCasesOut,
    GetCustomerDocumentsOut,
    GetPolicyOut,
    Policy,
    SearchCustomerOut,
    SendEmailIn,
    UpdateCaseIn,
)
from .store import store

EXPIRING_SOON_DAYS = 30


def _require_approval(approval: Approval | None, action: str) -> None:
    if approval is None or not approval.approved_by.strip():
        raise ApprovalRequiredError(
            f"'{action}' is a consequential action and requires human approval.",
            {"action": action},
        )


# --- retrieval tools --------------------------------------------------------


def search_customer(
    customer_id: str | None = None, name: str | None = None
) -> SearchCustomerOut:
    if not customer_id and not name:
        raise ValidationError("Provide either customer_id or name.")

    matches = store.customers
    if customer_id:
        matches = [c for c in matches if c["customer_id"] == customer_id]
    if name:
        needle = name.strip().lower()
        matches = [c for c in matches if needle in c["name"].lower()]

    return SearchCustomerOut(
        results=[Customer(**c) for c in matches], count=len(matches)
    )


def get_case(case_id: str) -> Case:
    raw = store.find_case(case_id)
    if raw is None:
        raise NotFoundError(f"Case '{case_id}' does not exist.", {"case_id": case_id})
    return Case(**raw)


def get_customer_cases(
    customer_id: str, status: str | None = None
) -> GetCustomerCasesOut:
    if store.find_customer(customer_id) is None:
        raise NotFoundError(
            f"Customer '{customer_id}' does not exist.", {"customer_id": customer_id}
        )

    matches = [c for c in store.cases if c["customer_id"] == customer_id]
    if status:
        matches = [c for c in matches if c["status"] == status]

    return GetCustomerCasesOut(
        customer_id=customer_id,
        cases=[Case(**c) for c in matches],
        count=len(matches),
    )


def get_customer_documents(customer_id: str) -> GetCustomerDocumentsOut:
    if store.find_customer(customer_id) is None:
        raise NotFoundError(
            f"Customer '{customer_id}' does not exist.", {"customer_id": customer_id}
        )

    matches = [d for d in store.documents if d["customer_id"] == customer_id]
    docs = [Document(**d) for d in matches]

    # Expiry is derived here, not trusted from the fixture, so the agent always
    # sees a status consistent with today's date.
    today = date.today()
    for doc in docs:
        if doc.expiry_date is None or doc.status in {"missing", "rejected"}:
            continue
        days_left = (doc.expiry_date - today).days
        if days_left < 0:
            doc.status = "expired"
        elif days_left <= EXPIRING_SOON_DAYS:
            doc.status = "expiring_soon"

    return GetCustomerDocumentsOut(
        customer_id=customer_id, documents=docs, count=len(docs)
    )


def get_policy(policy_id: str | None = None, case_type: str | None = None) -> GetPolicyOut:
    if not policy_id and not case_type:
        raise ValidationError("Provide either policy_id or case_type.")

    if policy_id:
        raw = store.find_policy(policy_id)
        if raw is None:
            raise NotFoundError(
                f"Policy '{policy_id}' does not exist.", {"policy_id": policy_id}
            )
        matches = [raw]
    else:
        matches = [p for p in store.policies if case_type in p["applies_to"]]

    return GetPolicyOut(
        policies=[Policy(**p) for p in matches], count=len(matches)
    )


# --- action tools -----------------------------------------------------------


def create_case(payload: CreateCaseIn) -> ActionResult:
    _require_approval(payload.approval, "create_case")

    if store.find_customer(payload.customer_id) is None:
        raise NotFoundError(
            f"Customer '{payload.customer_id}' does not exist.",
            {"customer_id": payload.customer_id},
        )

    case_id = store.next_case_id()
    store.cases.append(
        {
            "case_id": case_id,
            "customer_id": payload.customer_id,
            "case_type": payload.case_type,
            "subject": payload.subject,
            "description": payload.description,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "open",
            "assigned_team": payload.assigned_team,
        }
    )

    audit_id = audit.record(
        action="create_case",
        actor=payload.approval.approved_by,
        case_id=case_id,
        params=payload.model_dump(),
        result="success",
        approval_state="approved",
    )
    return ActionResult(
        ok=True,
        action="create_case",
        entity_id=case_id,
        detail=f"Case {case_id} created and assigned to {payload.assigned_team}.",
        audit_id=audit_id,
    )


def update_case(payload: UpdateCaseIn) -> ActionResult:
    _require_approval(payload.approval, "update_case")

    raw = store.find_case(payload.case_id)
    if raw is None:
        raise NotFoundError(
            f"Case '{payload.case_id}' does not exist.", {"case_id": payload.case_id}
        )
    if payload.status is None and payload.note is None:
        raise ValidationError("Provide at least one of status or note.")

    if payload.status:
        raw["status"] = payload.status
    if payload.note:
        raw.setdefault("notes", []).append(
            {"at": datetime.now(timezone.utc).isoformat(), "text": payload.note}
        )

    audit_id = audit.record(
        action="update_case",
        actor=payload.approval.approved_by,
        case_id=payload.case_id,
        params=payload.model_dump(),
        result="success",
        approval_state="approved",
    )
    return ActionResult(
        ok=True,
        action="update_case",
        entity_id=payload.case_id,
        detail=f"Case {payload.case_id} updated.",
        audit_id=audit_id,
    )


def assign_case(payload: AssignCaseIn) -> ActionResult:
    _require_approval(payload.approval, "assign_case")

    raw = store.find_case(payload.case_id)
    if raw is None:
        raise NotFoundError(
            f"Case '{payload.case_id}' does not exist.", {"case_id": payload.case_id}
        )
    if raw["assigned_team"] == payload.assigned_team:
        raise DuplicateActionError(
            f"Case {payload.case_id} is already assigned to {payload.assigned_team}.",
            {"case_id": payload.case_id, "assigned_team": payload.assigned_team},
        )

    raw["assigned_team"] = payload.assigned_team

    audit_id = audit.record(
        action="assign_case",
        actor=payload.approval.approved_by,
        case_id=payload.case_id,
        params=payload.model_dump(),
        result="success",
        approval_state="approved",
    )
    return ActionResult(
        ok=True,
        action="assign_case",
        entity_id=payload.case_id,
        detail=f"Case {payload.case_id} assigned to {payload.assigned_team}.",
        audit_id=audit_id,
    )


def send_email(payload: SendEmailIn) -> ActionResult:
    """SIMULATED send. Nothing leaves the machine; the message is stored locally."""
    _require_approval(payload.approval, "send_email")

    if store.find_case(payload.case_id) is None:
        raise NotFoundError(
            f"Case '{payload.case_id}' does not exist.", {"case_id": payload.case_id}
        )
    customer = store.find_customer(payload.customer_id)
    if customer is None:
        raise NotFoundError(
            f"Customer '{payload.customer_id}' does not exist.",
            {"customer_id": payload.customer_id},
        )

    if any(e["idempotency_key"] == payload.idempotency_key for e in store.sent_emails):
        raise DuplicateActionError(
            "An email with this idempotency key has already been sent.",
            {"idempotency_key": payload.idempotency_key},
        )

    if customer["account_status"] == "closed":
        audit_id = audit.record(
            action="send_email",
            actor=payload.approval.approved_by,
            case_id=payload.case_id,
            params=payload.model_dump(),
            result="failed",
            approval_state="approved",
            error="recipient_account_closed",
        )
        raise DeliveryError(
            "Cannot send to a closed account.",
            {"customer_id": payload.customer_id, "audit_id": audit_id},
        )

    store.sent_emails.append(
        {
            "case_id": payload.case_id,
            "customer_id": payload.customer_id,
            "subject": payload.subject,
            "body": payload.body,
            "idempotency_key": payload.idempotency_key,
            "sent_at": datetime.now(timezone.utc).isoformat(),
        }
    )

    audit_id = audit.record(
        action="send_email",
        actor=payload.approval.approved_by,
        case_id=payload.case_id,
        params=payload.model_dump(),
        result="success",
        approval_state="approved",
    )
    return ActionResult(
        ok=True,
        action="send_email",
        entity_id=payload.case_id,
        detail=f"Email sent to customer {payload.customer_id} (simulated).",
        audit_id=audit_id,
    )
