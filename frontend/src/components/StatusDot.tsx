/** Status dot with an expanding ring.
 *
 *  The ring only animates for genuinely live states, so motion means "this is
 *  changing", not "this is a dot". Static states get a plain dot.
 */
type Tone = "open" | "active" | "warning" | "error" | "neutral";

const TONE_VAR: Record<Tone, string> = {
  open: "var(--accent)",
  active: "var(--success)",
  warning: "var(--warning)",
  error: "var(--error)",
  neutral: "var(--text-muted)",
};

export function StatusDot({
  tone = "neutral",
  live = false,
  label,
}: {
  tone?: Tone;
  live?: boolean;
  label?: string;
}) {
  return (
    <span
      className={`status-dot ${live ? "status-dot--live" : ""}`}
      style={{ ["--dot" as string]: TONE_VAR[tone] }}
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    />
  );
}
