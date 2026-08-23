import { motion } from "framer-motion";
import { riseInTight, staggerPipeline } from "../motion";
import type { CaseContext } from "../types";

/** Shows what the system actually retrieved, one step at a time.
 *
 *  The staggered reveal is presentation of data that has ALREADY been fetched —
 *  it is not a simulated progress bar, and it never claims a step succeeded
 *  unless the retrieved context supports it.
 */
export function RetrievalPipeline({ ctx }: { ctx: CaseContext }) {

  const steps: { label: string; detail: string; state: "ok" | "flag" }[] = [
    {
      label: "Case retrieved",
      detail: `#${ctx.case.case_id} · ${ctx.case.case_type.replace(/_/g, " ")}`,
      state: "ok",
    },
    {
      label: "Customer identified",
      detail: `${ctx.customer.name} · ${ctx.customer.customer_id} · ${ctx.customer.account_status.replace(/_/g, " ")}`,
      state: "ok",
    },
    {
      label: "Documents checked",
      detail:
        ctx.document_issues.length === 0
          ? `${ctx.documents.length} on file · no issues`
          : `${ctx.documents.length} on file · ${ctx.document_issues.length} issue${ctx.document_issues.length > 1 ? "s" : ""}`,
      state: ctx.document_issues.length === 0 ? "ok" : "flag",
    },
    ...ctx.document_issues.map((issue) => ({
      label: issue.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase()),
      detail: "requires action",
      state: "flag" as const,
    })),
    {
      label: "Policy retrieved",
      detail: ctx.policies.map((p) => p.policy_id).join(" · "),
      state: "ok",
    },
  ];

  return (
    <motion.ul
      className="pipeline"
      variants={staggerPipeline}
      initial="hidden"
      animate="visible"
      aria-label="Retrieval steps"
    >
      {steps.map((s, i) => (
        <motion.li
          key={`${s.label}-${i}`}
          className={`pipeline__row pipeline__row--${s.state}`}
          variants={riseInTight}
        >
          <span className="pipeline__mark" aria-hidden="true">
            {s.state === "ok" ? "✓" : "!"}
          </span>
          <span className="pipeline__label">{s.label}</span>
          <span className="pipeline__detail mono">{s.detail}</span>
        </motion.li>
      ))}
    </motion.ul>
  );
}
