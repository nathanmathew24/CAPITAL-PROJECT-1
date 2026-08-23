from datetime import datetime, timezone

import pytest

from app import audit, tools
from app.errors import (
    ApprovalRequiredError,
    DeliveryError,
    DuplicateActionError,
    NotFoundError,
    ValidationError,
)
from app.models import Approval, AssignCaseIn, CreateCaseIn, SendEmailIn, UpdateCaseIn
from app.store import store

APPROVAL = Approval(approved_by="ops.nathan", approved_at=datetime.now(timezone.utc))


@pytest.fixture(autouse=True)
def clean_store():
    store.reset()
    yield
    store.reset()


# --- retrieval --------------------------------------------------------------


def test_search_customer_by_id():
    out = tools.search_customer(customer_id="C1024")
    assert out.count == 1
    assert out.results[0].name == "Ahmed Ali"


def test_search_customer_requires_a_criterion():
    with pytest.raises(ValidationError):
        tools.search_customer()


def test_search_customer_unknown_id_returns_empty_not_error():
    assert tools.search_customer(customer_id="C9999").count == 0


def test_get_case_missing():
    with pytest.raises(NotFoundError):
        tools.get_case("00000")


def test_get_customer_cases_unknown_customer():
    with pytest.raises(NotFoundError):
        tools.get_customer_cases("C9999")


def test_expired_document_is_derived_from_today():
    docs = tools.get_customer_documents("C1024").documents
    identity = next(d for d in docs if d.document_type == "identity_document")
    assert identity.status == "expired"


def test_missing_document_status_is_preserved():
    docs = tools.get_customer_documents("C1028").documents
    poa = next(d for d in docs if d.document_type == "proof_of_address")
    assert poa.status == "missing"


def test_get_policy_by_case_type():
    out = tools.get_policy(case_type="kyc_document_issue")
    assert "KYC-02" in {p.policy_id for p in out.policies}


def test_get_policy_missing_id():
    with pytest.raises(NotFoundError):
        tools.get_policy(policy_id="KYC-99")


# --- approval gate ----------------------------------------------------------


def test_action_without_approval_is_rejected():
    with pytest.raises(ApprovalRequiredError):
        tools.update_case(
            UpdateCaseIn(
                case_id="18492",
                status="in_progress",
                approval=Approval(approved_by="   ", approved_at=datetime.now(timezone.utc)),
            )
        )


# --- actions ----------------------------------------------------------------


def test_create_case_writes_audit_entry():
    result = tools.create_case(
        CreateCaseIn(
            customer_id="C1024",
            case_type="kyc_document_issue",
            subject="Follow-up on identity document",
            description="Created from case 18492.",
            assigned_team="kyc_operations",
            approval=APPROVAL,
        )
    )
    assert result.ok
    entry = audit.entries(result.entity_id)[0]
    assert entry["action"] == "create_case"
    assert entry["approval_state"] == "approved"


def test_create_case_unknown_customer():
    with pytest.raises(NotFoundError):
        tools.create_case(
            CreateCaseIn(
                customer_id="C9999",
                case_type="general_query",
                subject="x",
                description="y",
                assigned_team="compliance",
                approval=APPROVAL,
            )
        )


def test_update_case_requires_a_change():
    with pytest.raises(ValidationError):
        tools.update_case(UpdateCaseIn(case_id="18492", approval=APPROVAL))


def test_assign_case_to_same_team_is_duplicate():
    with pytest.raises(DuplicateActionError):
        tools.assign_case(
            AssignCaseIn(
                case_id="18492",
                assigned_team="kyc_operations",
                reason="already there",
                approval=APPROVAL,
            )
        )


def test_assign_case_changes_team():
    result = tools.assign_case(
        AssignCaseIn(
            case_id="18492",
            assigned_team="compliance",
            reason="Requires compliance judgement per OPS-01 5.1.",
            approval=APPROVAL,
        )
    )
    assert result.ok
    assert store.find_case("18492")["assigned_team"] == "compliance"


def _email(key: str = "idem-key-0001", customer_id: str = "C1024", case_id: str = "18492"):
    return SendEmailIn(
        case_id=case_id,
        customer_id=customer_id,
        subject="Updated identity document required",
        body="Please upload a current identity document.",
        approval=APPROVAL,
        idempotency_key=key,
    )


def test_send_email_success():
    result = tools.send_email(_email())
    assert result.ok
    assert len(store.sent_emails) == 1


def test_send_email_is_idempotent():
    tools.send_email(_email())
    with pytest.raises(DuplicateActionError):
        tools.send_email(_email())
    assert len(store.sent_emails) == 1


def test_send_email_to_closed_account_fails_and_is_audited():
    with pytest.raises(DeliveryError):
        tools.send_email(_email(key="idem-key-0002", customer_id="C1029", case_id="18498"))
    assert store.sent_emails == []
    assert audit.entries("18498")[0]["result"] == "failed"


# --- audit hygiene ----------------------------------------------------------


def test_audit_does_not_store_customer_content():
    tools.send_email(_email(key="idem-key-0003"))
    entry = audit.entries("18492")[0]
    assert "body" not in entry["params"]
    assert "subject" not in entry["params"]
