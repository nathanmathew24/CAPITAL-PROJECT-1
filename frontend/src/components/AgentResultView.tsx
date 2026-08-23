import { motion } from "framer-motion";
import { riseInTight, staggerTight } from "../motion";
import type { AgentResult, ValidatedAgentResult } from "../types";

/** Renders a reasoning-layer result.
 *
 *  Presentation only — it never decides anything. Two rules it holds to:
 *
 *  1. Facts are shown with their source tool attached, so an operator can see
 *     that a claim came from a retrieval call and not from the model.
 *  2. The approval line reports what the BACKEND will enforce
 *     (`requires_approval_enforced`), not the agent's own claim about itself.
 */

const ACTION_LABEL: Record<string, string> = {
  no_action: "No action needed",
  request_updated_document: "Request an updated document",
  request_missing_document: "Request the missing document",
  assign_case: "Reassign the case",
  close_case: "Close the case",
  send_email: "Email the customer",
  escalate: "Escalate",
};

const SOURCE_LABEL: Record<string, string> = {
  search_customer: "customer lookup",
  get_case: "case record",
  get_customer_cases: "case list",
  get_customer_documents: "documents",
  get_policy: "policy",
  get_case_audit: "audit trail",
};

const STATUS_NOTE: Record<string, string> = {
  not_found: "The agent could not identify the record.",
  conflict: "Applicable policies disagree.",
  insufficient_data: "Not enough retrieved data to decide.",
  tool_error: "A retrieval tool failed.",
};

export function AgentResultView({ data }: { data: ValidatedAgentResult }) {
  const r: AgentResult = data.result;
  const halted = r.status !== "ok";

  return (
    <div className="panel__body">
      <motion.div variants={staggerTight} initial="hidden" animate="visible">
        <motion.p className="agent-summary" variants={riseInTight}>
          {r.summary}
        </motion.p>

        {halted && (
          <motion.div className="notice notice--warn" role="status" variants={riseInTight}>
            <strong>{r.status.replace(/_/g, " ")}.</strong>{" "}
            <span>{STATUS_NOTE[r.status] ?? "The agent stopped before recommending."}</span>
          </motion.div>
        )}

        {r.facts.length > 0 && (
          <motion.div variants={riseInTight}>
            <p className="label agent-sec">Facts retrieved</p>
            <ul className="agent-facts">
              {r.facts.map((f, i) => (
                <li key={i}>
                  <span>{f.fact}</span>
                  <span className="agent-src">
                    {SOURCE_LABEL[f.source] ?? f.source}
                  </span>
                </li>
              ))}
            </ul>
          </motion.div>
        )}

        {r.policy && (
          <motion.div variants={riseInTight}>
            <p className="label agent-sec">Policy basis</p>
            <div className="agent-policy">
              <span className="agent-policy__id">
                {r.policy.id} &middot; {r.policy.evidence}
              </span>
              <p>{r.policy.requirement}</p>
              {r.policy.conflicting_policy_ids.length > 0 && (
                <p className="agent-conflict">
                  Conflicts with {r.policy.conflicting_policy_ids.join(", ")}
                </p>
              )}
            </div>
          </motion.div>
        )}

        {r.recommendation && (
          <motion.div variants={riseInTight}>
            <p className="label agent-sec">Recommendation</p>
            <p className="agent-action">
              {ACTION_LABEL[r.recommendation.action] ?? r.recommendation.action}
            </p>
            <p className="agent-reason">{r.recommendation.reason}</p>
          </motion.div>
        )}

        {r.escalation_reason && (
          <motion.div variants={riseInTight}>
            <p className="label agent-sec">Why this is escalated</p>
            <p className="agent-reason">{r.escalation_reason}</p>
          </motion.div>
        )}

        <motion.div className="agent-foot" variants={riseInTight}>
          <span className={`pill pill--conf-${r.confidence}`}>
            {r.confidence} confidence
          </span>
          {/* What the backend enforces — not what the agent asserts. */}
          {data.requires_approval_enforced ? (
            <span className="agent-gate">
              Human approval required before this runs
            </span>
          ) : (
            <span className="agent-gate agent-gate--none">
              No system change proposed
            </span>
          )}
        </motion.div>
      </motion.div>
    </div>
  );
}
