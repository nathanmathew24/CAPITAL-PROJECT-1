"""Input/output schemas for every tool.

These are the integration contract. The agent layer consumes the *_Out models and
supplies the *_In models. Keep them stable; changing them breaks the agent.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

AccountStatus = Literal["active", "restricted", "pending_verification", "closed"]
RiskLevel = Literal["low", "medium", "high"]
CaseStatus = Literal["open", "in_progress", "escalated", "closed"]
DocumentStatus = Literal[
    "verified", "expired", "expiring_soon", "missing", "rejected", "pending_review"
]
Team = Literal["kyc_operations", "compliance", "customer_operations"]


# --- shared -----------------------------------------------------------------


class Approval(BaseModel):
    """Human approval attached to any consequential action.

    The agent must never construct this itself; it originates from the operator
    in the UI. Action tools reject calls where it is absent.
    """

    approved_by: str = Field(min_length=1, description="Operator identifier")
    approved_at: datetime
    note: str | None = None


# --- entities ---------------------------------------------------------------


class Customer(BaseModel):
    customer_id: str
    name: str
    country: str
    account_status: AccountStatus
    account_type: Literal["retail", "professional"]
    created_at: date
    risk_level: RiskLevel


class Case(BaseModel):
    case_id: str
    customer_id: str
    case_type: str
    subject: str
    description: str
    created_at: datetime
    status: CaseStatus
    assigned_team: Team


class Document(BaseModel):
    document_id: str
    customer_id: str
    document_type: str
    status: DocumentStatus
    uploaded_at: date | None = None
    expiry_date: date | None = None


class PolicySection(BaseModel):
    section: str
    text: str


class Policy(BaseModel):
    policy_id: str
    title: str
    applies_to: list[str]
    sections: list[PolicySection]


# --- retrieval tool I/O -----------------------------------------------------


class SearchCustomerIn(BaseModel):
    customer_id: str | None = None
    name: str | None = None


class SearchCustomerOut(BaseModel):
    results: list[Customer]
    count: int


class GetCaseIn(BaseModel):
    case_id: str


class GetCustomerCasesIn(BaseModel):
    customer_id: str
    status: CaseStatus | None = None


class GetCustomerCasesOut(BaseModel):
    customer_id: str
    cases: list[Case]
    count: int


class GetCustomerDocumentsIn(BaseModel):
    customer_id: str


class GetCustomerDocumentsOut(BaseModel):
    customer_id: str
    documents: list[Document]
    count: int


class GetPolicyIn(BaseModel):
    policy_id: str | None = None
    case_type: str | None = None


class GetPolicyOut(BaseModel):
    policies: list[Policy]
    count: int


# --- action tool I/O --------------------------------------------------------


class CreateCaseIn(BaseModel):
    customer_id: str
    case_type: str
    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=4000)
    assigned_team: Team
    approval: Approval


class UpdateCaseIn(BaseModel):
    case_id: str
    status: CaseStatus | None = None
    note: str | None = Field(default=None, max_length=4000)
    approval: Approval


class AssignCaseIn(BaseModel):
    case_id: str
    assigned_team: Team
    reason: str = Field(min_length=1, max_length=1000)
    approval: Approval


class SendEmailIn(BaseModel):
    case_id: str
    customer_id: str
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10000)
    approval: Approval
    idempotency_key: str = Field(
        min_length=8,
        description="Caller-supplied key so a retried send is not delivered twice",
    )


class ActionResult(BaseModel):
    ok: bool
    action: str
    entity_id: str
    detail: str
    audit_id: str


# --- agent contract ---------------------------------------------------------
#
# The real schema now lives in agent_contract.py (OperationsCopilotResult),
# supplied by the agent lead. The placeholder that used to sit here has been
# removed so nothing can be built against invented field names.
