import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ApiFailure, assignCase, sendEmail } from "../api";
import { EASE_OUT_QUINT, REDUCED } from "../motion";
import type { CaseContext } from "../types";

type ActionKind = "request_documents" | "escalate_compliance";

/** Deterministic message template — plain code, not AI-generated.
 *  Written to satisfy KYC-04 4.1 (state what, why, and how to submit) and
 *  4.2 (never disclose internal risk ratings or compliance reviews). */
function draftDocumentRequest(ctx: CaseContext): { subject: string; body: string } {
  const issues = ctx.documents.filter((d) =>
    ["expired", "missing", "rejected", "expiring_soon"].includes(d.status),
  );
  const lines = issues.map((d) => {
    const label = d.document_type.replace(/_/g, " ");
    if (d.status === "expired")
      return `• Your ${label} expired on ${d.expiry_date}. Please upload a current version.`;
    if (d.status === "rejected")
      return `• Your ${label} could not be accepted. Please upload a clear, complete copy.`;
    if (d.status === "expiring_soon")
      return `• Your ${label} expires on ${d.expiry_date}. Please upload a renewed version.`;
    return `• We do not have a ${label} on file. Please upload one.`;
  });

  return {
    subject: "Action needed: document update required",
    body: [
      `Dear ${ctx.customer.name},`,
      "",
      "To keep your account fully active we need the following document(s):",
      "",
      ...lines,
      "",
      "You can upload these from Account → Documents once signed in.",
      "",
      "Kind regards,",
      "Client Operations",
    ].join("\n"),
  };
}

export function ActionPanel({
  ctx,
  operator,
  onDone,
}: {
  ctx: CaseContext;
  operator: string;
  onDone: () => void;
}) {
  const [kind, setKind] = useState<ActionKind | null>(null);
  const [draft, setDraft] = useState({ subject: "", body: "" });
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<
    { ok: true; detail: string } | { ok: false; message: string } | null
  >(null);
  /* Bumped on every outcome. Used as the notice's key so each result mounts a
     fresh node and reliably animates in — an AnimatePresence keyed on ok/err
     left the entering node stuck at opacity 0, hiding real outcomes. */
  const [resultSeq, setResultSeq] = useState(0);

  const publish = (r: typeof result) => {
    setResult(r);
    setResultSeq((n) => n + 1);
  };

  const hasDocIssues = ctx.document_issues.length > 0;

  function choose(next: ActionKind) {
    setResult(null);
    setKind(next);
    if (next === "request_documents") setDraft(draftDocumentRequest(ctx));
    if (next === "escalate_compliance")
      setReason(
        "Source of funds documentation missing for a high risk customer (KYC-03 2.3).",
      );
  }

  async function approve() {
    if (!kind) return;
    setBusy(true);
    setResult(null);
    const approval = {
      approved_by: operator,
      approved_at: new Date().toISOString(),
    };
    try {
      const res =
        kind === "request_documents"
          ? await sendEmail({
              case_id: ctx.case.case_id,
              customer_id: ctx.customer.customer_id,
              subject: draft.subject,
              body: draft.body,
              approval,
              idempotency_key: `case-${ctx.case.case_id}-docreq-${ctx.customer.customer_id}`,
            })
          : await assignCase({
              case_id: ctx.case.case_id,
              assigned_team: "compliance",
              reason,
              approval,
            });
      publish({ ok: true, detail: res.detail });
      setKind(null);
      onDone();
    } catch (e) {
      publish({
        ok: false,
        message:
          e instanceof ApiFailure ? e.message : "The action could not be completed.",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="act-h">
      <div className="panel__head">
        <h3 id="act-h">Action</h3>
        <span className="tag">Requires approval</span>
      </div>

      <div className="panel__body">
      <p className="hint">
        Actions are executed by the backend only with an approval recorded
        against your name. Message text below is a fixed template, not AI output.
      </p>

      <div className="action-choices">
        <button
          type="button"
          className={`btn ${kind === "request_documents" ? "btn--on" : ""}`}
          onClick={() => choose("request_documents")}
          disabled={!hasDocIssues}
          title={
            hasDocIssues ? undefined : "No outstanding document issues on this case"
          }
        >
          Request documents
        </button>
        <button
          type="button"
          className={`btn ${kind === "escalate_compliance" ? "btn--on" : ""}`}
          onClick={() => choose("escalate_compliance")}
          disabled={ctx.case.assigned_team === "compliance"}
          title={
            ctx.case.assigned_team === "compliance"
              ? "Already assigned to compliance"
              : undefined
          }
        >
          Escalate to compliance
        </button>
      </div>

      <AnimatePresence mode="wait">
        {kind === "request_documents" && (
          <motion.div
            key="email"
            className="draft"
            initial={{ opacity: 0, height: REDUCED ? "auto" : 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: REDUCED ? "auto" : 0 }}
            transition={{ duration: REDUCED ? 0.01 : 0.35, ease: EASE_OUT_QUINT }}
          >
            <label className="field">
              <span className="label">Subject</span>
              <input
                value={draft.subject}
                onChange={(e) =>
                  setDraft({ ...draft, subject: e.target.value })
                }
              />
            </label>
            <label className="field">
              <span className="label">Message to customer</span>
              <textarea
                rows={10}
                value={draft.body}
                onChange={(e) => setDraft({ ...draft, body: e.target.value })}
              />
            </label>
          </motion.div>
        )}

        {kind === "escalate_compliance" && (
          <motion.div
            key="escalate"
            className="draft"
            initial={{ opacity: 0, height: REDUCED ? "auto" : 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: REDUCED ? "auto" : 0 }}
            transition={{ duration: REDUCED ? 0.01 : 0.35, ease: EASE_OUT_QUINT }}
          >
            <label className="field">
              <span className="label">Reason for escalation</span>
              <textarea
                rows={3}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            </label>
          </motion.div>
        )}
      </AnimatePresence>

      {kind && (
        <div className="approve-bar">
          <span className="approve-bar__who">
            APPROVING AS <b>{operator}</b>
          </span>
          <div>
            <button
              type="button"
              className="btn btn--ghost"
              onClick={() => setKind(null)}
              disabled={busy}
            >
              Cancel
            </button>
            <button
              type="button"
              className="btn btn--primary"
              onClick={approve}
              disabled={busy}
            >
              {busy ? "Executing…" : "Approve & execute"}
            </button>
          </div>
        </div>
      )}

      {/* Plain CSS animation, deliberately not a motion component: this notice
          lives inside a variant-driven parent, and an inheriting child stayed
          frozen at its initial opacity — silently hiding real outcomes. */}
      {result && (
        <div
          key={resultSeq}
          role="status"
          className={`notice notice--enter ${result.ok ? "notice--ok" : "notice--err"}`}
        >
          {result.ok ? (
            <>
              <strong>Executed.</strong> <span>{result.detail}</span>
            </>
          ) : (
            <>
              <strong>Not executed.</strong> <span>{result.message}</span>
            </>
          )}
        </div>
      )}
      </div>
    </section>
  );
}
