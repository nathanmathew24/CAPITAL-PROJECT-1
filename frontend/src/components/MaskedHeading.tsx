import { motion } from "framer-motion";
import { maskedLine, staggerHeadline } from "../motion";

/** Masked reveal for the case heading.
 *
 *  Keyed on the case id by the caller, so switching cases replays the reveal —
 *  which is the point: it signals "you are now looking at different data".
 */
export function MaskedHeading({
  eyebrow,
  title,
}: {
  eyebrow: string;
  title: string;
}) {
  return (
    <motion.div variants={staggerHeadline} initial="hidden" animate="visible">
      <div className="mask-line">
        <motion.p
          className="case-eyebrow"
          variants={maskedLine}
        >
          {eyebrow}
        </motion.p>
      </div>
      <div className="mask-line">
        <motion.h2
          className="case-title"
          variants={maskedLine}
        >
          {title}
        </motion.h2>
      </div>
    </motion.div>
  );
}
