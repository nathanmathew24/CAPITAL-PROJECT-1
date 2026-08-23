"""The agent contract — OperationsCopilotResult.

Owned by the agent lead; implemented here as Pydantic so the backend can
*validate* what the agent sends rather than trusting it. The JSON Schema is
reproduced faithfully; the cross-field rules that were prose in the spec are
enforced as validators, because a rule that is only documented is a rule that
silently breaks.

Two things this module deliberately does NOT do:

  * It does not let the agent execute anything. `recommendation.action` is a
    proposal. Execution still goes through tools.py, which still demands a
    human Approval. The agent's `requires_human_approval` flag is advisory —
    useful for the UI, never load-bearing for safety.

  * It does not assume the agent's action vocabulary matches the tool layer.
    It does not: see ACTION_TO_TOOL below.
"""

from typing import Literal

from pydantic import BaseModel, Field, model_validator

Status = Literal["ok", "not_found", "conflict", "insufficient_data", "tool_error"]
Confidence = Literal["high", "medium", "low"]

# Retrieval tools the agent may cite as a fact's provenance.
#
# NOTE: `get_case` and `get_case_audit` were absent from the agent lead's enum.
# Both exist in the tool layer and both are needed — a case is looked up by
# case_id via get_case (get_customer_cases needs a customer_id you do not have
# yet), and get_case_audit is what stops the agent recommending an action that
# was already taken. Added here; flagged back to the agent lead.
FactSource = Literal[
    "search_customer",
    "get_case",
    "get_customer_cases",
    "get_customer_documents",
    "get_policy",
    "get_case_audit",
]

AgentAction = Literal[
    "no_action",
    "request_updated_document",
    "request_missing_document",
    "assign_case",
    "close_case",
    "send_email",
    "escalate",
]

ErrorCode = Literal[
    "not_found",
    "invalid_input",
    "approval_required",
    "duplicate_action",
    "delivery_failed",
]

# The agent's action vocabulary is intent-shaped; the tool layer is
# operation-shaped. They are NOT 1:1, so the mapping is explicit and lives in
# one place. `None` means "no tool call — display only".
ACTION_TO_TOOL: dict[str, str | None] = {
    "no_action": None,
    "escalate": "assign_case",  # to the compliance team
    "request_updated_document": "send_email",
    "request_missing_document": "send_email",
    "send_email": "send_email",
    "assign_case": "assign_case",
    "close_case": "update_case",  # status -> "closed"
}

# Actions that reach a customer or change stored state. Anything here requires
# a human Approval at the tool layer regardless of what the agent claims.
MUTATING_ACTIONS = {
    "request_updated_document",
    "request_missing_document",
    "send_email",
    "assign_case",
    "close_case",
    "escalate",
}


class Fact(BaseModel):
    fact: str = Field(min_length=1)
    source: FactSource


class PolicyRef(BaseModel):
    id: str
    requirement: str
    evidence: str = Field(description="Section/clause cited from the policy document")
    conflicting_policy_ids: list[str] = []


class Recommendation(BaseModel):
    action: AgentAction
    reason: str = Field(min_length=1)


class AgentError(BaseModel):
    code: ErrorCode
    detail: str


class OperationsCopilotResult(BaseModel):
    """Structured output from the reasoning layer."""

    case_id: str
    status: Status
    summary: str = Field(min_length=1)
    facts: list[Fact]
    confidence: Confidence
    requires_human_approval: bool
    policy: PolicyRef | None = None
    recommendation: Recommendation | None = None
    escalation_reason: str | None = None
    error: AgentError | None = None

    # --- cross-field rules, promoted from prose to enforcement ---------------

    @model_validator(mode="after")
    def _check(self) -> "OperationsCopilotResult":
        # "Null when status != ok."
        if self.status != "ok" and self.recommendation is not None:
            raise ValueError(
                "recommendation must be null when status is not 'ok' "
                f"(status={self.status})"
            )

        # "true whenever action is mutating, OR confidence is low, OR status != ok."
        must_approve = (
            self.status != "ok"
            or self.confidence == "low"
            or (
                self.recommendation is not None
                and self.recommendation.action in MUTATING_ACTIONS
            )
        )
        if must_approve and not self.requires_human_approval:
            raise ValueError(
                "requires_human_approval must be true for this result "
                f"(status={self.status}, confidence={self.confidence}, "
                f"action={self.recommendation.action if self.recommendation else None})"
            )

        # "Required (non-null) when requires_human_approval and confidence is low,
        #  or status in [conflict, insufficient_data, tool_error]."
        needs_reason = (self.requires_human_approval and self.confidence == "low") or (
            self.status in {"conflict", "insufficient_data", "tool_error"}
        )
        if needs_reason and not (self.escalation_reason or "").strip():
            raise ValueError(
                "escalation_reason is required for this result "
                f"(status={self.status}, confidence={self.confidence})"
            )

        # Rule 1 of the system prompt, enforced structurally: a recommendation
        # has to rest on something retrieved.
        if self.status == "ok" and self.recommendation is not None and not self.facts:
            raise ValueError("a recommendation with status 'ok' must cite at least one fact")

        # "conflicting_policy_ids populated only when status = conflict."
        if (
            self.policy is not None
            and self.policy.conflicting_policy_ids
            and self.status != "conflict"
        ):
            raise ValueError(
                "policy.conflicting_policy_ids may only be populated when status is 'conflict'"
            )

        return self

    def tool_for_action(self) -> str | None:
        """Which backend tool would carry out this recommendation, if approved."""
        if self.recommendation is None:
            return None
        return ACTION_TO_TOOL[self.recommendation.action]
