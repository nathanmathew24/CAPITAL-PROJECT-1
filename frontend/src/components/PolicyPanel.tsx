import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { EASE_OUT_QUINT, REDUCED } from "../motion";
import type { Policy } from "../types";

/** Evidence, shown as retrieved policy text rather than a summary of it. */
export function PolicyPanel({ policies }: { policies: Policy[] }) {
  const [openId, setOpenId] = useState<string | null>(
    policies[0]?.policy_id ?? null,
  );

  return (
    <div className="policies">
      {policies.map((p) => {
        const open = p.policy_id === openId;
        return (
          <div key={p.policy_id} className="policy">
            <button
              type="button"
              className="policy__head"
              onClick={() => setOpenId(open ? null : p.policy_id)}
              aria-expanded={open}
              aria-controls={`pol-${p.policy_id}`}
            >
              <span className="policy__id mono">{p.policy_id}</span>
              <span className="policy__title">{p.title}</span>
              <span className={`chev ${open ? "chev--open" : ""}`} aria-hidden="true">
                ›
              </span>
            </button>
            <AnimatePresence initial={false}>
              {open && (
                <motion.div
                  id={`pol-${p.policy_id}`}
                  initial={{ height: REDUCED ? "auto" : 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: REDUCED ? "auto" : 0, opacity: 0 }}
                  transition={{
                    duration: REDUCED ? 0.01 : 0.35,
                    ease: EASE_OUT_QUINT,
                  }}
                  style={{ overflow: "hidden" }}
                >
                  <ul className="policy__sections">
                    {p.sections.map((s) => (
                      <li key={s.section}>
                        <span className="mono policy__sec">{s.section}</span>
                        <span>{s.text}</span>
                      </li>
                    ))}
                  </ul>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        );
      })}
    </div>
  );
}
