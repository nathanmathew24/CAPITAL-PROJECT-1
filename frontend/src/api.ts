import type {
  AuditEntry,
  Case,
  CaseContext,
  ValidatedAgentResult,
} from "./types";

const BASE = "/api";

export class ApiFailure extends Error {
  code: string;
  constructor(code: string, message: string) {
    super(message);
    this.code = code;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...init,
    });
  } catch {
    throw new ApiFailure(
      "network_error",
      "Cannot reach the operations backend. Is it running on port 8000?",
    );
  }

  const body = await res.json().catch(() => null);

  if (!res.ok) {
    const err = body?.error;
    throw new ApiFailure(
      err?.code ?? "unknown_error",
      err?.message ?? `Request failed (${res.status}).`,
    );
  }
  return body as T;
}

/** The backend has no "list all cases" tool, so the queue is assembled from the
 *  known demo customers. Deliberately explicit rather than inventing an endpoint. */
const DEMO_CUSTOMERS = ["C1024", "C1025", "C1026", "C1027", "C1028", "C1029"];

export async function fetchCaseQueue(): Promise<Case[]> {
  const results = await Promise.all(
    DEMO_CUSTOMERS.map((id) =>
      request<{ cases: Case[] }>(`/customers/${id}/cases`)
        .then((r) => r.cases)
        .catch(() => [] as Case[]),
    ),
  );
  return results
    .flat()
    .filter((c) => c.status !== "closed")
    .sort((a, b) => b.created_at.localeCompare(a.created_at));
}

export const fetchCaseContext = (caseId: string) =>
  request<CaseContext>(`/cases/${caseId}/context`);

export const fetchAudit = (caseId: string) =>
  request<{ entries: AuditEntry[] }>(`/audit?case_id=${caseId}`).then(
    (r) => r.entries,
  );

export const fetchRecommendation = (caseId: string) =>
  request<ValidatedAgentResult>(`/cases/${caseId}/recommendation`, {
    method: "POST",
  });

/** Check a hand-supplied agent result against the contract.
 *  Used by the integration-test panel until the agent runner exists. */
export const validateAgentResult = (raw: unknown) =>
  request<ValidatedAgentResult>("/agent/validate", {
    method: "POST",
    body: JSON.stringify(raw),
  });

export interface Approval {
  approved_by: string;
  approved_at: string;
}

export const sendEmail = (payload: {
  case_id: string;
  customer_id: string;
  subject: string;
  body: string;
  approval: Approval;
  idempotency_key: string;
}) =>
  request<{ ok: boolean; detail: string; audit_id: string }>("/emails", {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const assignCase = (payload: {
  case_id: string;
  assigned_team: string;
  reason: string;
  approval: Approval;
}) =>
  request<{ ok: boolean; detail: string; audit_id: string }>(
    `/cases/${payload.case_id}/assign`,
    { method: "POST", body: JSON.stringify(payload) },
  );
