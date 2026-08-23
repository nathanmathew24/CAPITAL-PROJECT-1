"""MCP-layer tests.

The critical one is test_agent_cannot_act_without_approval: it proves that an
agent calling an action tool directly over MCP, with no human in the loop, is
refused and changes nothing.
"""

import json

import pytest

from app import mcp_server
from app.store import store


@pytest.fixture(autouse=True)
def clean_store():
    store.reset()
    yield
    store.reset()


def call(tool_name: str, **kwargs) -> dict:
    """Invoke the underlying function of a registered MCP tool."""
    fn = getattr(mcp_server, tool_name)
    fn = getattr(fn, "fn", fn)  # SDK 2.0 returns the plain function
    return json.loads(fn(**kwargs))


APPROVAL = {"approved_by": "ops.nathan", "approved_at": "2026-08-21T10:00:00Z"}


# --- retrieval --------------------------------------------------------------


def test_search_customer_over_mcp():
    out = call("search_customer", customer_id="C1024")
    assert out["count"] == 1
    assert out["results"][0]["name"] == "Ahmed Ali"


def test_missing_case_returns_structured_error_not_exception():
    out = call("get_case", case_id="00000")
    assert out["error"]["code"] == "not_found"


def test_documents_report_expired_identity():
    out = call("get_customer_documents", customer_id="C1024")
    identity = next(
        d for d in out["documents"] if d["document_type"] == "identity_document"
    )
    assert identity["status"] == "expired"


def test_policy_lookup_by_case_type():
    out = call("get_policy", case_type="kyc_document_issue")
    assert "KYC-02" in {p["policy_id"] for p in out["policies"]}


def test_customer_documents_are_scoped_to_one_customer():
    out = call("get_customer_documents", customer_id="C1025")
    assert {d["customer_id"] for d in out["documents"]} == {"C1025"}


# --- the security property that matters -------------------------------------


@pytest.mark.parametrize(
    "tool_name,kwargs",
    [
        (
            "send_email",
            dict(
                case_id="18492",
                customer_id="C1024",
                subject="Please upload ID",
                body="Your document expired.",
                idempotency_key="agent-attempt-1",
            ),
        ),
        ("update_case", dict(case_id="18492", status="closed")),
        (
            "assign_case",
            dict(case_id="18492", assigned_team="compliance", reason="because"),
        ),
        (
            "create_case",
            dict(
                customer_id="C1024",
                case_type="general_query",
                subject="s",
                description="d",
                assigned_team="compliance",
            ),
        ),
    ],
)
def test_agent_cannot_act_without_approval(tool_name, kwargs):
    out = call(tool_name, **kwargs, approval=None)
    assert "error" in out, f"{tool_name} executed without approval"
    assert out["error"]["code"] in {"approval_required", "invalid_input"}
    assert store.sent_emails == []


def test_agent_cannot_forge_a_blank_approval():
    out = call(
        "send_email",
        case_id="18492",
        customer_id="C1024",
        subject="s",
        body="b",
        idempotency_key="agent-attempt-2",
        approval={"approved_by": "  ", "approved_at": "2026-08-21T10:00:00Z"},
    )
    assert out["error"]["code"] == "approval_required"
    assert store.sent_emails == []


def test_approved_action_succeeds_and_is_audited():
    out = call(
        "send_email",
        case_id="18492",
        customer_id="C1024",
        subject="Updated identity document required",
        body="Please upload a current identity document.",
        idempotency_key="operator-approved-1",
        approval=APPROVAL,
    )
    assert out["ok"] is True
    assert len(store.sent_emails) == 1

    trail = call("get_case_audit", case_id="18492")
    assert trail["count"] == 1
    assert trail["entries"][0]["approval_state"] == "approved"


def test_malformed_input_is_rejected_cleanly():
    out = call("update_case", case_id="18492", status="not_a_real_status", approval=APPROVAL)
    assert out["error"]["code"] == "invalid_input"
