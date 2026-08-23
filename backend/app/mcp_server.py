"""MCP surface for Operations Copilot.

Exposes the same tools as the HTTP API, backed by the same tools.py logic, so an
agent can call them natively. Two design rules matter here:

  1. Retrieval tools are exposed normally.
  2. Action tools are exposed but remain approval-gated in tools.py. An agent
     calling them without a human approval gets a structured refusal, not an
     action. The gate is NOT enforced at this layer, because a layer the agent
     talks to is not a layer the agent should be trusted to respect.

Run:  python -m app.mcp_server
"""

import json
from typing import Any

from mcp.server.mcpserver import MCPServer

from . import audit, tools
from .errors import ToolError
from .models import AssignCaseIn, CreateCaseIn, SendEmailIn, UpdateCaseIn

mcp = MCPServer(
    "operations-copilot",
    instructions=(
        "Operations Copilot tools over simulated Capital.com operations data. "
        "Retrieval tools are read-only and safe to call freely. Action tools "
        "change state or contact customers and require a human approval object "
        "supplied by the operator; you cannot create one yourself."
    ),
)


def _ok(payload: Any) -> str:
    if hasattr(payload, "model_dump"):
        payload = payload.model_dump(mode="json")
    return json.dumps(payload, indent=2, default=str)


def _fail(exc: ToolError) -> str:
    return json.dumps(exc.to_dict(), indent=2)


def _guard(fn, *args, **kwargs) -> str:
    try:
        return _ok(fn(*args, **kwargs))
    except ToolError as exc:
        return _fail(exc)


# --- retrieval tools --------------------------------------------------------


@mcp.tool()
def search_customer(customer_id: str | None = None, name: str | None = None) -> str:
    """Find a customer by ID or partial name. Read-only.

    Returns matching customer records with account status and risk level.
    An unknown ID returns zero results rather than an error.
    """
    return _guard(tools.search_customer, customer_id=customer_id, name=name)


@mcp.tool()
def get_case(case_id: str) -> str:
    """Retrieve a single case by its ID. Read-only."""
    return _guard(tools.get_case, case_id)


@mcp.tool()
def get_customer_cases(customer_id: str, status: str | None = None) -> str:
    """List all cases belonging to one customer, optionally filtered by status.

    Read-only. Only ever returns cases for the customer_id given, so one
    customer's cases cannot leak into another customer's context.
    """
    return _guard(tools.get_customer_cases, customer_id, status=status)


@mcp.tool()
def get_customer_documents(customer_id: str) -> str:
    """List a customer's documents with current status. Read-only.

    Expiry status is recalculated against today's date, so 'verified' here means
    genuinely unexpired right now.
    """
    return _guard(tools.get_customer_documents, customer_id)


@mcp.tool()
def get_policy(policy_id: str | None = None, case_type: str | None = None) -> str:
    """Retrieve internal policy text by policy ID, or all policies covering a
    given case type. Read-only. Use this to ground a recommendation in policy
    rather than assumption.
    """
    return _guard(tools.get_policy, policy_id=policy_id, case_type=case_type)


@mcp.tool()
def get_case_audit(case_id: str) -> str:
    """Show what has already been done on a case. Read-only.

    Call this before proposing an action, to avoid recommending something that
    has already happened.
    """
    entries = audit.entries(case_id)
    return _ok({"case_id": case_id, "entries": entries, "count": len(entries)})


# --- action tools -----------------------------------------------------------
#
# Each requires an `approval` object that originates from a human operator.
# There is no way for the agent to satisfy this on its own.


@mcp.tool()
def create_case(
    customer_id: str,
    case_type: str,
    subject: str,
    description: str,
    assigned_team: str,
    approval: dict | None = None,
) -> str:
    """Create a new case. CONSEQUENTIAL — requires human approval.

    `approval` must be {"approved_by": "<operator id>", "approved_at": "<ISO
    timestamp>"} and must come from the operator, not from you. Without it this
    returns an approval_required refusal and nothing is created.
    """
    try:
        payload = CreateCaseIn(
            customer_id=customer_id,
            case_type=case_type,
            subject=subject,
            description=description,
            assigned_team=assigned_team,
            approval=approval,
        )
    except Exception as exc:
        return json.dumps(
            {"error": {"code": "invalid_input", "message": str(exc), "details": {}}},
            indent=2,
        )
    return _guard(tools.create_case, payload)


@mcp.tool()
def update_case(
    case_id: str,
    status: str | None = None,
    note: str | None = None,
    approval: dict | None = None,
) -> str:
    """Update a case's status or append a note. CONSEQUENTIAL — requires human
    approval. See create_case for the approval format.
    """
    try:
        payload = UpdateCaseIn(
            case_id=case_id, status=status, note=note, approval=approval
        )
    except Exception as exc:
        return json.dumps(
            {"error": {"code": "invalid_input", "message": str(exc), "details": {}}},
            indent=2,
        )
    return _guard(tools.update_case, payload)


@mcp.tool()
def assign_case(
    case_id: str, assigned_team: str, reason: str, approval: dict | None = None
) -> str:
    """Reassign a case to another team. CONSEQUENTIAL — requires human approval.

    Assigning to the team that already owns the case is rejected as a duplicate.
    """
    try:
        payload = AssignCaseIn(
            case_id=case_id,
            assigned_team=assigned_team,
            reason=reason,
            approval=approval,
        )
    except Exception as exc:
        return json.dumps(
            {"error": {"code": "invalid_input", "message": str(exc), "details": {}}},
            indent=2,
        )
    return _guard(tools.assign_case, payload)


@mcp.tool()
def send_email(
    case_id: str,
    customer_id: str,
    subject: str,
    body: str,
    idempotency_key: str,
    approval: dict | None = None,
) -> str:
    """Send an email to a customer. CONSEQUENTIAL — requires human approval.

    This is a SIMULATED send; no message leaves the machine. `idempotency_key`
    must be a stable, caller-supplied string so that retrying a send does not
    deliver twice.
    """
    try:
        payload = SendEmailIn(
            case_id=case_id,
            customer_id=customer_id,
            subject=subject,
            body=body,
            idempotency_key=idempotency_key,
            approval=approval,
        )
    except Exception as exc:
        return json.dumps(
            {"error": {"code": "invalid_input", "message": str(exc), "details": {}}},
            indent=2,
        )
    return _guard(tools.send_email, payload)


if __name__ == "__main__":
    mcp.run()
