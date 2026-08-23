import { motion } from "framer-motion";
import { riseInTight, staggerRows } from "../motion";
import type { Case } from "../types";
import { StatusDot } from "./StatusDot";

const TONE: Record<string, "open" | "active" | "warning" | "neutral"> = {
  open: "open",
  in_progress: "active",
  escalated: "warning",
  closed: "neutral",
};

export function CaseQueue({
  cases,
  selectedId,
  onSelect,
}: {
  cases: Case[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {

  return (
    <motion.ul
      className="queue"
      variants={staggerRows}
      initial="hidden"
      animate="visible"
    >
      {cases.map((c) => {
        const selected = c.case_id === selectedId;
        return (
          <motion.li key={c.case_id} variants={riseInTight}>
            <button
              type="button"
              className={`queue__card ${selected ? "queue__card--selected" : ""}`}
              onClick={() => onSelect(c.case_id)}
              aria-current={selected ? "true" : undefined}
            >
              <span className="queue__top">
                <span className="queue__id mono">#{c.case_id}</span>
                <span className="queue__status">
                  <StatusDot
                    tone={TONE[c.status] ?? "neutral"}
                    live={c.status === "open" || c.status === "in_progress"}
                  />
                  {c.status.replace(/_/g, " ")}
                </span>
              </span>
              <span className="queue__subject">{c.subject}</span>
              <span className="queue__meta mono">
                {c.customer_id} · {c.assigned_team.replace(/_/g, " ")}
              </span>
            </button>
          </motion.li>
        );
      })}
    </motion.ul>
  );
}
