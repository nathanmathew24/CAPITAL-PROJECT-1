import { motion } from "framer-motion";
import { riseInTight, staggerTight } from "../motion";
import type { AuditEntry } from "../types";

export function AuditTrail({ entries }: { entries: AuditEntry[] }) {

  if (entries.length === 0) {
    return (
      <div className="panel__body">
        <p className="empty">
          No actions recorded against this case yet. Anything executed here will
          appear immediately.
        </p>
      </div>
    );
  }

  return (
    <motion.ol
      className="audit"
      variants={staggerTight}
      initial="hidden"
      animate="visible"
    >
      {entries.map((e) => (
        <motion.li
          key={e.audit_id}
          className="audit__row"
          variants={riseInTight}
        >
          <span className="mono audit__time">
            {new Date(e.timestamp).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            })}
          </span>
          <span className="audit__action mono">{e.action}</span>
          <span
            className={`pill pill--${e.result === "success" ? "ok" : "bad"}`}
          >
            {e.result}
          </span>
          <span className="audit__actor mono">{e.actor}</span>
        </motion.li>
      ))}
    </motion.ol>
  );
}
