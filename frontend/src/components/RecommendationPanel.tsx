import { useState } from "react";
import { ApiFailure, fetchRecommendation, validateAgentResult } from "../api";
import type { ValidatedAgentResult } from "../types";
import { AgentResultView } from "./AgentResultView";

/** The agent seam.
 *
 *  The reasoning layer is owned by the agent lead and no agent process is
 *  running yet, so this panel refuses to display invented reasoning. The
 *  renderer underneath is finished and contract-accurate; the moment the agent
 *  returns a real OperationsCopilotResult it will be shown here unchanged.
 *
 *  The paste box is an integration aid, not a demo feature. Anything rendered
 *  through it is labelled as hand-supplied so it can never be mistaken for
 *  live AI output.
 */
export function RecommendationPanel({ caseId }: { caseId: string }) {
  const [state, setState] = useState<"idle" | "running" | "unavailable">("idle");
  const [message, setMessage] = useState("");
  const [result, setResult] = useState<ValidatedAgentResult | null>(null);
  const [fromPaste, setFromPaste] = useState(false);
  const [showPaste, setShowPaste] = useState(false);
  const [raw, setRaw] = useState("");
  const [pasteErr, setPasteErr] = useState<string | null>(null);

  async function run() {
    setState("running");
    setResult(null);
    try {
      const res = await fetchRecommendation(caseId);
      setResult(res);
      setFromPaste(false);
      setState("idle");
    } catch (e) {
      setMessage(
        e instanceof ApiFailure ? e.message : "The agent could not be reached.",
      );
      setState("unavailable");
    }
  }

  async function checkPasted() {
    setPasteErr(null);
    let parsed: unknown;
    try {
      parsed = JSON.parse(raw);
    } catch {
      setPasteErr("That is not valid JSON.");
      return;
    }
    try {
      const res = await validateAgentResult(parsed);
      setResult(res);
      setFromPaste(true);
      setState("idle");
    } catch (e) {
      setPasteErr(
        e instanceof ApiFailure
          ? e.message
          : "The result did not match the contract.",
      );
    }
  }

  return (
    <section className="panel panel--agent" aria-labelledby="rec-h">
      <div className="panel__head">
        <h3 id="rec-h">AI recommendation</h3>
        <span className={`tag ${result ? "" : "tag--pending"}`}>
          {result
            ? fromPaste
              ? "Hand-supplied"
              : "Live"
            : "Not connected"}
        </span>
      </div>

      {result && (
        <>
          {fromPaste && (
            <div className="panel__body panel__body--flush">
              <div className="notice notice--info" role="note">
                <strong>Hand-supplied result.</strong> Validated against the
                contract, but not produced by a running agent. Not for the demo.
              </div>
            </div>
          )}
          <AgentResultView data={result} />
          <div className="panel__body panel__body--flush">
            <button
              type="button"
              className="btn btn--ghost"
              onClick={() => {
                setResult(null);
                setFromPaste(false);
              }}
            >
              Clear
            </button>
          </div>
        </>
      )}

      {!result && (
        <div className="panel__body">
          {state === "idle" && (
            <>
              <p className="agent-await">
                &gt; awaiting_reasoning_layer
                <span className="caret" aria-hidden="true" />
              </p>
              <p className="hint">
                Retrieval is complete and the full case context is ready to hand
                to the agent. The output contract is agreed
                (OperationsCopilotResult); no agent process is running yet.
              </p>
              <div className="action-choices">
                <button type="button" className="btn" onClick={run}>
                  Request recommendation
                </button>
                <button
                  type="button"
                  className="btn btn--ghost"
                  onClick={() => setShowPaste((v) => !v)}
                  aria-expanded={showPaste}
                >
                  {showPaste ? "Hide" : "Paste agent output"}
                </button>
              </div>
            </>
          )}

          {state === "running" && (
            <p className="agent-await">&gt; contacting_agent…</p>
          )}

          {state === "unavailable" && (
            <div className="notice notice--info" role="status">
              <strong>Agent not connected.</strong>
              <p>{message}</p>
              <div className="action-choices">
                <button
                  type="button"
                  className="btn btn--ghost"
                  onClick={() => setState("idle")}
                >
                  Dismiss
                </button>
                <button
                  type="button"
                  className="btn btn--ghost"
                  onClick={() => {
                    setState("idle");
                    setShowPaste(true);
                  }}
                >
                  Paste agent output
                </button>
              </div>
            </div>
          )}

          {showPaste && state !== "running" && (
            <div className="draft">
              <label className="field">
                <span className="label">
                  Integration test &mdash; OperationsCopilotResult JSON
                </span>
                <textarea
                  rows={8}
                  value={raw}
                  onChange={(e) => setRaw(e.target.value)}
                  placeholder='{"case_id": "18492", "status": "ok", ...}'
                  spellCheck={false}
                />
              </label>
              {pasteErr && (
                <div className="notice notice--err" role="alert">
                  <strong>Rejected.</strong> <span>{pasteErr}</span>
                </div>
              )}
              <div className="action-choices">
                <button type="button" className="btn" onClick={checkPasted}>
                  Validate &amp; render
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
