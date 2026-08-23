"""Predictable, structured errors shared by the tool layer and the HTTP layer."""


class ToolError(Exception):
    code = "tool_error"
    http_status = 400

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            }
        }


class NotFoundError(ToolError):
    code = "not_found"
    http_status = 404


class ValidationError(ToolError):
    code = "invalid_input"
    http_status = 422


class ApprovalRequiredError(ToolError):
    """Raised when an action tool is invoked without a valid human approval."""

    code = "approval_required"
    http_status = 403


class DuplicateActionError(ToolError):
    code = "duplicate_action"
    http_status = 409


class DeliveryError(ToolError):
    """Simulated downstream failure, e.g. the email gateway rejecting a send."""

    code = "delivery_failed"
    http_status = 502
