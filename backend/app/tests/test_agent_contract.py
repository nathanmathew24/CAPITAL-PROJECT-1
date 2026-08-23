"""Tests for the agent contract (OperationsCopilotResult).

These validate the *shape and rules* of the reasoning layer's output. They do
not test reasoning quality — that is the agent lead's eval suite.

The two worked examples from the spec are included verbatim so we find out
immediately if either side drifts.
"""

import pytest
from pydantic import ValidationError

from app.agent_contract import ACTION_TO_TOOL, MUTATING_ACTIONS, OperationsCopilotResult

HAPPY = {
    "case_id": "18492",
    "status": "ok",
    "summary": "Customer's identity document has expired.",
    "facts": [
        {"fact": "Customer account_status: active", "source": "search_customer"},
        {"fact": "Case type: kyc_document_issue", "source": "get_case"},
        {"fact": "identity_document status: expired", "source": "get_customer_documents"},
    ],
    "policy": {
        "id": "KYC-02",
        "requirement": "An expired identity document must be replaced before further account changes.",
        "evidence": "Section 3.2",
        "conflicting_policy_ids": [],
    },
    "recommendation": {
        "action": "request_updated_document",
        "reason": "Current identity document is expired per KYC-02 s3.2.",
    },
    "confidence": "high",
    "requires_human_approval": True,
    "escalation_reason": None,
    "error": None,
}

NOT_FOUND = {
    "case_id": "99999",
    "status": "not_found",
    "summary": "No matching customer record.",
    "facts": [],
    "policy": None,
    "recommendation": None,
    "confidence": "low",
    "requires_human_approval": True,
    "escalation_reason": "search_customer returned no match for the given identifier.",
    "error": {"code": "not_found", "detail": "customer_id not found"},
}


def test_happy_path_example_validates():
    r = OperationsCopilotResult(**HAPPY)
    assert r.recommendation is not None
    assert r.tool_for_action() == "send_email"


def test_not_found_example_validates():
    r = OperationsCopilotResult(**NOT_FOUND)
    assert r.recommendation is None
    assert r.tool_for_action() is None


# --- cross-field rules ------------------------------------------------------


def test_recommendation_must_be_null_when_status_not_ok():
    bad = {**NOT_FOUND, "recommendation": {"action": "close_case", "reason": "x"}}
    with pytest.raises(ValidationError, match="recommendation must be null"):
        OperationsCopilotResult(**bad)


def test_mutating_action_forces_approval_flag():
    bad = {**HAPPY, "requires_human_approval": False}
    with pytest.raises(ValidationError, match="requires_human_approval must be true"):
        OperationsCopilotResult(**bad)


def test_low_confidence_forces_approval_flag():
    bad = {**HAPPY, "confidence": "low", "requires_human_approval": False}
    with pytest.raises(ValidationError, match="requires_human_approval must be true"):
        OperationsCopilotResult(**bad)


def test_low_confidence_requires_escalation_reason():
    bad = {**HAPPY, "confidence": "low", "escalation_reason": None}
    with pytest.raises(ValidationError, match="escalation_reason is required"):
        OperationsCopilotResult(**bad)


@pytest.mark.parametrize("status", ["conflict", "insufficient_data", "tool_error"])
def test_error_statuses_require_escalation_reason(status):
    bad = {
        **NOT_FOUND,
        "status": status,
        "escalation_reason": "   ",
    }
    with pytest.raises(ValidationError, match="escalation_reason is required"):
        OperationsCopilotResult(**bad)


def test_recommendation_must_cite_a_fact():
    bad = {**HAPPY, "facts": []}
    with pytest.raises(ValidationError, match="must cite at least one fact"):
        OperationsCopilotResult(**bad)


def test_conflicting_policies_only_when_status_is_conflict():
    bad = {
        **HAPPY,
        "policy": {**HAPPY["policy"], "conflicting_policy_ids": ["KYC-02", "KYC-04"]},
    }
    with pytest.raises(ValidationError, match="only be populated when status is 'conflict'"):
        OperationsCopilotResult(**bad)


def test_no_action_does_not_require_approval():
    ok = {
        **HAPPY,
        "recommendation": {"action": "no_action", "reason": "Documents are all valid."},
        "requires_human_approval": False,
    }
    r = OperationsCopilotResult(**ok)
    assert r.tool_for_action() is None


# --- enum + mapping integrity ----------------------------------------------


def test_unknown_fact_source_rejected():
    bad = {**HAPPY, "facts": [{"fact": "x", "source": "web_search"}]}
    with pytest.raises(ValidationError):
        OperationsCopilotResult(**bad)


def test_unknown_action_rejected():
    bad = {**HAPPY, "recommendation": {"action": "delete_customer", "reason": "x"}}
    with pytest.raises(ValidationError):
        OperationsCopilotResult(**bad)


def test_every_action_maps_to_a_known_tool_or_none():
    from app import tools as tool_layer

    for action, tool in ACTION_TO_TOOL.items():
        if tool is None:
            continue
        assert hasattr(tool_layer, tool), f"{action} maps to missing tool {tool}"


def test_every_mutating_action_maps_to_a_real_tool():
    for action in MUTATING_ACTIONS:
        assert ACTION_TO_TOOL[action] is not None, f"{action} is mutating but maps to no tool"


# --- HTTP surface -----------------------------------------------------------


def test_validate_endpoint_accepts_and_reports_tool():
    from fastapi.testclient import TestClient

    from app.main import app

    c = TestClient(app)
    res = c.post("/api/agent/validate", json=HAPPY)
    assert res.status_code == 200
    body = res.json()
    assert body["tool_for_action"] == "send_email"
    assert body["requires_approval_enforced"] is True


def test_validate_endpoint_rejects_contract_violation():
    from fastapi.testclient import TestClient

    from app.main import app

    c = TestClient(app)
    res = c.post("/api/agent/validate", json={**HAPPY, "requires_human_approval": False})
    assert res.status_code == 422
