/** Shared motion vocabulary.
 *
 *  Every effect here communicates state rather than decorating. Effects that
 *  only make sense on a marketing site were deliberately not implemented
 *  (see MOTION.md).
 *
 *  Two hard-won rules baked into this file:
 *
 *  1. Variants are PLAIN OBJECTS, never functions. Dynamic (function) variants
 *     driven by an inherited parent orchestrator left children frozen at their
 *     `hidden` state.
 *  2. Every exported variant is a STABLE module-level constant. Building a new
 *     variants object inside render gives it a fresh identity on each pass, and
 *     a component that re-renders while animating never settles — the page
 *     stays at opacity 0 while remaining present in the DOM.
 *
 *  Reduced motion is resolved once, at module load, by swapping the variant set.
 */
import type { Variants } from "framer-motion";

export const EASE_OUT_QUINT = [0.22, 1, 0.36, 1] as const;

export const REDUCED =
  typeof window !== "undefined" &&
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Reduced motion keeps a quick fade so state changes stay perceivable, but
 *  drops all movement. */
const fadeOnly: Variants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { duration: 0.15 } },
};

const rise = (distance: number, duration: number): Variants => ({
  hidden: { opacity: 0, y: distance },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration, ease: EASE_OUT_QUINT },
  },
});

/** Rise + fade for full-width panels. */
export const riseIn: Variants = REDUCED ? fadeOnly : rise(28, 0.85);

/** Shorter rise for dense rows, where 28px would feel sluggish. */
export const riseInTight: Variants = REDUCED ? fadeOnly : rise(12, 0.5);

/** Masked headline reveal — child of an overflow-hidden wrapper. */
export const maskedLine: Variants = REDUCED
  ? fadeOnly
  : {
      hidden: { opacity: 0, y: "105%" },
      visible: {
        opacity: 1,
        y: 0,
        transition: { duration: 0.7, ease: EASE_OUT_QUINT },
      },
    };

const staggerContainer = (gap: number, delay = 0): Variants => ({
  hidden: {},
  visible: {
    transition: {
      staggerChildren: REDUCED ? 0 : gap,
      delayChildren: REDUCED ? 0 : delay,
    },
  },
});

/* Stable containers, one per call site. */
export const staggerPanels = staggerContainer(0.09, 0.05);
export const staggerRows = staggerContainer(0.06);
export const staggerTight = staggerContainer(0.05);
export const staggerPipeline = staggerContainer(0.09);
export const staggerHeadline = staggerContainer(0.09);
