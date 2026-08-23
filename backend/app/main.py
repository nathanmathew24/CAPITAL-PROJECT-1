"""HTTP surface for Operations Copilot.

Thin wrapper over tools.py so the same logic can later be exposed over MCP
without duplication.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import audit, tools
from .agent_contract import OperationsCopilotResult
from .errors import ToolError
from .models import (
    ActionResult,
    AssignCaseIn,
    Case,
    CreateCaseIn,
    Customer,
    Document,
    Policy,
    SendEmailIn,
    UpdateCaseIn,
)
from .store import store

app = FastAPI(
    title="Operations Copilot API",
    version="0.1.0",
    description="Simulated operations backend. All data is mock data.",
)


@app.exception_handler(ToolError)
async def tool_error_handler(_: Request, exc: ToolError) -> JSONResponse:
    return JSONResponse(status_code=exc.http_status, content=exc.to_dict())


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _: Request, exc: RequestValidationError
) -> JSONResponse:
    """Report schema violations in our own error shape, naming the broken rule.

    FastAPI's default 422 body is a list of Pydantic internals. For the agent
    contract that is the difference between "422" and "escalation_reason is
    required when confidence is low" — so the messages are surfaced verbatim.
    """
    problems = []
    for err in exc.errors():
        loc = ".".join(str(p) for p in err.get("loc", []) if p not in ("body",))
        msg = err.get("msg", "invalid")
        # Pydantic prefixes messages raised from validators.
        msg = msg.removeprefix("Value error, ")
        problems.append(f"{loc}: {msg}" if loc else msg)

    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "invalid_input",
                "message": "; ".join(problems) or "Request failed validation.",
                "details": {"violations": problems},
            }
        },
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "data": "mock"}


# --- retrieval --------------------------------------------------------------


@app.get("/api/customers")
def search_customer(customer_id: str | None = None, name: str | None = None):
    return tools.search_customer(customer_id=customer_id, name=name)


@app.get("/api/cases/{case_id}")
def get_case(case_id: str):
    return tools.get_case(case_id)


@app.get("/api/customers/{customer_id}/cases")
def get_customer_cases(customer_id: str, status: str | None = None):
    return tools.get_customer_cases(customer_id, status=status)


@app.get("/api/customers/{customer_id}/documents")
def get_customer_documents(customer_id: str):
    return tools.get_customer_documents(customer_id)


@app.get("/api/policies")
def get_policy(policy_id: str | None = None, case_type: str | None = None):
    return tools.get_policy(policy_id=policy_id, case_type=case_type)


# --- orchestration ----------------------------------------------------------


class CaseContext(BaseModel):
    """Everything the agent needs for one case, assembled deterministically."""

    case: Case
    customer: Customer
    documents: list[Document]
    policies: list[Policy]
    document_issues: list[str]


@app.get("/api/cases/{case_id}/context", response_model=CaseContext)
def get_case_context(case_id: str) -> CaseContext:
    case = tools.get_case(case_id)
    customer = tools.search_customer(customer_id=case.customer_id).results[0]
    documents = tools.get_customer_documents(case.customer_id).documents
    policies = tools.get_policy(case_type=case.case_type).policies

    issues = [
        f"{d.document_type} is {d.status}"
        for d in documents
        if d.status in {"expired", "missing", "rejected", "expiring_soon"}
    ]

    return CaseContext(
        case=case,
        customer=customer,
        documents=documents,
        policies=policies,
        document_issues=issues,
    )


@app.post("/api/cases/{case_id}/recommendation")
def get_recommendation(case_id: str) -> JSONResponse:
    """Agent entry point — the reasoning layer is not running yet.

    The contract is settled (OperationsCopilotResult) but no agent process is
    connected, so this still fails loudly rather than returning invented
    output. Point it at the agent runner when that exists; validate whatever
    comes back with POST /api/agent/validate before trusting it.
    """
    return JSONResponse(
        status_code=501,
        content={
            "error": {
                "code": "agent_not_connected",
                "message": (
                    "The reasoning layer is not running yet. Retrieval context is "
                    f"available at /api/cases/{case_id}/context, and agent output "
                    "can be checked against the contract at /api/agent/validate."
                ),
                "details": {"owner": "agent_lead", "contract": "OperationsCopilotResult"},
            }
        },
    )


class ValidatedAgentResult(BaseModel):
    valid: bool
    result: OperationsCopilotResult
    tool_for_action: str | None
    requires_approval_enforced: bool


@app.post("/api/agent/validate", response_model=ValidatedAgentResult)
def validate_agent_result(payload: OperationsCopilotResult) -> ValidatedAgentResult:
    """Check a reasoning-layer result against the contract.

    Lets the agent lead test output shape without the UI, and gives the
    orchestrator one place to reject malformed results. A 422 here means the
    agent broke the contract; the cross-field rules (approval flags, escalation
    reasons, recommendation nulling) are enforced, not merely documented.

    `requires_approval_enforced` is what the BACKEND will demand, derived from
    the mapped tool — not copied from the agent's own flag.
    """
    tool = payload.tool_for_action()
    return ValidatedAgentResult(
        valid=True,
        result=payload,
        tool_for_action=tool,
        requires_approval_enforced=tool is not None,
    )


# --- actions ----------------------------------------------------------------


@app.post("/api/cases", response_model=ActionResult)
def create_case(payload: CreateCaseIn):
    return tools.create_case(payload)


@app.patch("/api/cases/{case_id}", response_model=ActionResult)
def update_case(case_id: str, payload: UpdateCaseIn):
    if payload.case_id != case_id:
        from .errors import ValidationError

        raise ValidationError("case_id in path and body must match.")
    return tools.update_case(payload)


@app.post("/api/cases/{case_id}/assign", response_model=ActionResult)
def assign_case(case_id: str, payload: AssignCaseIn):
    if payload.case_id != case_id:
        from .errors import ValidationError

        raise ValidationError("case_id in path and body must match.")
    return tools.assign_case(payload)


@app.post("/api/emails", response_model=ActionResult)
def send_email(payload: SendEmailIn):
    return tools.send_email(payload)


# --- audit ------------------------------------------------------------------


@app.get("/api/audit")
def get_audit(case_id: str | None = None):
    entries = audit.entries(case_id)
    return {"entries": entries, "count": len(entries)}


@app.post("/api/demo/reset")
def reset_demo() -> dict:
    """Reset mock state between demo runs."""
    store.reset()
    return {"status": "reset"}
