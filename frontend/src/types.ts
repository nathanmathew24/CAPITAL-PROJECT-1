export type CaseStatus = "open" | "in_progress" | "escalated" | "closed";

export interface Customer {
  customer_id: string;
  name: string;
  country: string;
  account_status: string;
  account_type: string;
  created_at: string;
  risk_level: "low" | "medium" | "high";
}

export interface Case {
  case_id: string;
  customer_id: string;
  case_type: string;
  subject: string;
  description: string;
  created_at: string;
  status: CaseStatus;
  assigned_team: string;
}

export interface Document {
  document_id: string;
  customer_id: string;
  document_type: string;
  status:
    | "verified"
    | "expired"
    | "expiring_soon"
    | "missing"
    | "rejected"
    | "pending_review";
  uploaded_at: string | null;
  expiry_date: string | null;
}

export interface PolicySection {
  section: string;
  text: string;
}

export interface Policy {
  policy_id: string;
  title: string;
  applies_to: string[];
  sections: PolicySection[];
}

export interface CaseContext {
  case: Case;
  customer: Customer;
  documents: Document[];
  policies: Policy[];
  document_issues: string[];
}

export interface AuditEntry {
  audit_id: string;
  timestamp: string;
  actor: string;
  case_id: string | null;
  action: string;
  params: Record<string, unknown>;
  approval_state: string;
  result: string;
  error: string | null;
}

export interface ApiError {
  error: { code: string; message: string; details: Record<string, unknown> };
}

/* --- agent contract -------------------------------------------------------
 * Mirrors OperationsCopilotResult (backend/app/agent_contract.py), owned by
 * the agent lead. Keep the two in step; the backend is the authority.
 */

export type AgentStatus =
  | "ok"
  | "not_found"
  | "conflict"
  | "insufficient_data"
  | "tool_error";

export type AgentConfidence = "high" | "medium" | "low";

export type AgentAction =
  | "no_action"
  | "request_updated_document"
  | "request_missing_document"
  | "assign_case"
  | "close_case"
  | "send_email"
  | "escalate";

export interface AgentFact {
  fact: string;
  source:
    | "search_customer"
    | "get_case"
    | "get_customer_cases"
    | "get_customer_documents"
    | "get_policy"
    | "get_case_audit";
}

export interface AgentPolicyRef {
  id: string;
  requirement: string;
  evidence: string;
  conflicting_policy_ids: string[];
}

export interface AgentResult {
  case_id: string;
  status: AgentStatus;
  summary: string;
  facts: AgentFact[];
  confidence: AgentConfidence;
  requires_human_approval: boolean;
  policy: AgentPolicyRef | null;
  recommendation: { action: AgentAction; reason: string } | null;
  escalation_reason: string | null;
  error: { code: string; detail: string } | null;
}

/** What the backend will actually enforce, independent of the agent's claim. */
export interface ValidatedAgentResult {
  valid: boolean;
  result: AgentResult;
  tool_for_action: string | null;
  requires_approval_enforced: boolean;
}
