# Motion system — what was implemented, and what was not

The supplied motion spec was written for a marketing website. This is an internal
operations console, so effects were selected on one test: **does the motion tell
the operator something true about the state of the system?** Decorative effects
were dropped rather than retrofitted onto a product that has no use for them.

Stack: React 19 + Vite + framer-motion 13. Simple decorative effects stay in CSS.

Visual direction: **Oxblood & Champagne** — deep wine `#1E1418`, warm apricot accent
`#E0A87E`, with **Oxanium** running the entire interface (weight, size and letter-spacing
carry the hierarchy instead of a second family). Palette and face were both chosen from
the ui-ux-pro-max database after rejecting the slate/navy and pure-hue families as
generic. Oxanium's digits are naturally monospaced (all ten exactly 11.56px at 20px),
so case IDs, timestamps and expiry dates align in columns without a separate mono face.

## Implemented

| # | Effect | Where, and why it earns its place |
|---|---|---|
| 1 | **Staggered reveal** (28px rise, 0.85s, `cubic-bezier(0.22, 1, 0.36, 1)`, once) | Case panels, queue rows, audit rows. On the *retrieval pipeline* it is the centrepiece: each retrieved fact lands in sequence, so the operator sees what the system actually gathered. |
| 2 | **Masked headline reveal** (`translateY(105%)` → 0, 90ms stagger) | Case eyebrow + title. Keyed on case id, so switching cases replays it — it signals "you are now looking at different data", which prevents acting on the wrong case. |
| 3 | **Card hover** (4px lift, warm shadow, accent border, 350ms) | Queue cards, gated behind `@media (hover: hover) and (pointer: fine)` so touch devices never get a stuck hover state. |
| 4 | **Live status dot** (expanding ring, 1.8s) | Case status and the "Simulated data" badge. The ring animates **only** for genuinely live states (`open`, `in_progress`); settled states get a static dot, so motion means "changing". |
| 5 | **Blinking caret** (2px accent) | The "Awaiting reasoning layer" line only. Marks a genuinely pending state; no text is typed or rewritten. |
| 7 | **Sticky nav elevation** | Header gains background, border, shadow and backdrop blur after 16px of scroll. No transparent-over-dark-hero state, because there is no hero. |
| 8 | **Mobile drawer** | Full-screen queue below 900px. Fades in, burger animates to an X, background scroll locked, `role="dialog"` + `aria-modal`, focus moved in, Escape closes. |
| — | **Height/opacity transitions** | Policy accordion and the action draft, so evidence and message text expand rather than jump. |
| — | **Result notice** | Fades and rises on every action outcome. Deliberately a CSS animation, not a motion component — see "Notes" below. |
| — | **Skeleton shimmer** | While case context loads, per the UX guideline that async work must show feedback. |

## Deliberately omitted

| # | Effect | Why |
|---|---|---|
| 6 | Infinite marquee | There is no announcement or partner strip. Adding one would be decoration on a compliance tool. |
| 9 | Slow-rotating ornament | No decorative sparks exist, and the spec itself forbids rotating meaningful icons. Every icon here carries state. |
| 10 | Smooth anchors | Single-view app; there are no same-page anchors to scroll to. |
| 11 | Stacking cards | The spec says to skip it where it reduces readability. Case documents and policy clauses are reference material an operator scans and compares — stacking actively harms that. |

## Accessibility and performance

- `prefers-reduced-motion` is resolved once at module load (`REDUCED` in `src/motion.ts`) and swaps every variant set to a fade-only version; a global CSS rule additionally collapses animation and transition durations.
- Only `transform` and `opacity` are animated, except for the two accordions, where `height: auto` is required to reveal content.
- Reveals run once and never gate content behind scroll position.
- Status is always conveyed by **text as well as colour** (`pill` labels, pipeline `✓` / `!`), never colour alone.
- Focus rings are preserved via `:focus-visible` and never removed.
- No horizontal page scroll at 375px, 768px or desktop — verified. Wide tables scroll inside their own `.table-scroll` container.

## Notes for whoever picks this up

**Animations only run in a visible tab.** Framer Motion and CSS animations are
both driven by `requestAnimationFrame`, which browsers pause in hidden or
non-compositing tabs. In that state every animated element sits frozen at its
*initial* value (opacity 0) while still being present and functional in the DOM.
If you are automating this page and everything looks invisible, check
`document.hidden` before concluding the UI is broken.

**Two patterns to avoid here, both learned the hard way:**

1. Build variants as **stable module constants**. A variants object created
   inside render gets a new identity every pass, and a component that re-renders
   mid-animation can fail to settle.
2. The result notice uses a **CSS animation with a `key` bump**, not
   `AnimatePresence`. An `AnimatePresence` keyed on success/error, with a `null`
   set in between, is fragile: the exiting node and entering node can both
   linger, which would silently hide a real action outcome from the operator.
   Given that this notice is the only thing telling someone whether an email
   actually went to a customer, it is worth keeping boring.
