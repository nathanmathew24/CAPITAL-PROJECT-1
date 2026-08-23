import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  ApiFailure,
  fetchAudit,
  fetchCaseContext,
  fetchCaseQueue,
} from "./api";
import { REDUCED, riseIn, staggerPanels } from "./motion";
import type { AuditEntry, Case, CaseContext } from "./types";
import { ActionPanel } from "./components/ActionPanel";
import { AuditTrail } from "./components/AuditTrail";
import { CaseQueue } from "./components/CaseQueue";
import { DocumentTable } from "./components/DocumentTable";
import { MaskedHeading } from "./components/MaskedHeading";
import { PolicyPanel } from "./components/PolicyPanel";
import { RecommendationPanel } from "./components/RecommendationPanel";
import { RetrievalPipeline } from "./components/RetrievalPipeline";
import { StatusDot } from "./components/StatusDot";
import "./styles/tokens.css";
import "./styles/app.css";

const OPERATOR = "ops.nathan";

export default function App() {

  const [queue, setQueue] = useState<Case[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [ctx, setCtx] = useState<CaseContext | null>(null);
  const [audit, setAudit] = useState<AuditEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loadingCtx, setLoadingCtx] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const drawerRef = useRef<HTMLDivElement | null>(null);

  /* sticky header elevation */
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 16);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  /* lock background scroll while the mobile drawer is open */
  useEffect(() => {
    if (!drawerOpen) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setDrawerOpen(false);
    };
    window.addEventListener("keydown", onKey);
    drawerRef.current?.focus();
    return () => {
      document.body.style.overflow = prev;
      window.removeEventListener("keydown", onKey);
    };
  }, [drawerOpen]);

  const loadQueue = useCallback(async () => {
    try {
      const cases = await fetchCaseQueue();
      setQueue(cases);
      setError(null);
      setSelectedId((cur) => cur ?? cases[0]?.case_id ?? null);
    } catch (e) {
      setError(
        e instanceof ApiFailure ? e.message : "Could not load the case queue.",
      );
    }
  }, []);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  const refreshAudit = useCallback(async (id: string) => {
    try {
      setAudit(await fetchAudit(id));
    } catch {
      setAudit([]);
    }
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    let cancelled = false;
    setLoadingCtx(true);
    setCtx(null);
    fetchCaseContext(selectedId)
      .then((c) => {
        if (!cancelled) {
          setCtx(c);
          setError(null);
        }
      })
      .catch((e) => {
        if (!cancelled)
          setError(
            e instanceof ApiFailure ? e.message : "Could not load this case.",
          );
      })
      .finally(() => !cancelled && setLoadingCtx(false));
    void refreshAudit(selectedId);
    return () => {
      cancelled = true;
    };
  }, [selectedId, refreshAudit]);

  function select(id: string) {
    setSelectedId(id);
    setDrawerOpen(false);
  }

  const afterAction = useCallback(() => {
    if (selectedId) {
      void refreshAudit(selectedId);
      void fetchCaseContext(selectedId).then(setCtx).catch(() => {});
      void loadQueue();
    }
  }, [selectedId, refreshAudit, loadQueue]);

  return (
    <div className="app">
      <header className={`topbar ${scrolled ? "topbar--scrolled" : ""}`}>
        <div className="topbar__left">
          <button
            type="button"
            className={`burger ${drawerOpen ? "burger--open" : ""}`}
            aria-label={drawerOpen ? "Close case queue" : "Open case queue"}
            aria-expanded={drawerOpen}
            onClick={() => setDrawerOpen((v) => !v)}
          >
            <span /><span /><span />
          </button>
          <h1 className="brand">
            Operations<span>_</span>Copilot
          </h1>
        </div>
        <div className="topbar__right">
          <span className="sim-badge">
            <StatusDot tone="active" live label="Simulated environment" />
            Simulated data
          </span>
          <span className="operator mono">{OPERATOR}</span>
        </div>
      </header>

      {error && (
        <div className="notice notice--err notice--banner" role="alert">
          <strong>Backend unavailable.</strong> <span>{error}</span>
          <button type="button" className="btn btn--ghost" onClick={loadQueue}>
            Retry
          </button>
        </div>
      )}

      <div className="layout">
        <aside className="sidebar" aria-label="Case queue">
          <div className="sidebar__head">
            <h2 className="label">Active queue</h2>
            <span className="label">{queue.length}</span>
          </div>
          <CaseQueue cases={queue} selectedId={selectedId} onSelect={select} />
        </aside>

        {/* mobile drawer */}
        <AnimatePresence>
          {drawerOpen && (
            <motion.div
              className="drawer"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: REDUCED ? 0.01 : 0.25 }}
            >
              <div
                className="drawer__panel"
                role="dialog"
                aria-modal="true"
                aria-label="Case queue"
                tabIndex={-1}
                ref={drawerRef}
              >
                <div className="sidebar__head">
                  <h2 className="label">Active queue</h2>
                  <button
                    type="button"
                    className="btn btn--ghost"
                    onClick={() => setDrawerOpen(false)}
                  >
                    Close
                  </button>
                </div>
                <CaseQueue
                  cases={queue}
                  selectedId={selectedId}
                  onSelect={select}
                />
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        <main className="main">
          {loadingCtx && !ctx && (
            <div className="skeletons" aria-busy="true" aria-label="Loading case">
              <div className="sk sk--title" />
              <div className="sk sk--block" />
              <div className="sk sk--block" />
            </div>
          )}

          {ctx && (
            <motion.div
              key={ctx.case.case_id}
              variants={staggerPanels}
              initial="hidden"
              animate="visible"
            >
              <div className="case-head">
                <MaskedHeading
                  key={`h-${ctx.case.case_id}`}
                  eyebrow={`Case ${ctx.case.case_id} / ${ctx.case.case_type.replace(/_/g, " ")}`}
                  title={ctx.case.subject}
                />
              </div>

              {/* Dense metric strip — the fastest read on the screen. */}
              <motion.div className="metrics" variants={riseIn}>
                <div className="metric">
                  <span className="label">Customer</span>
                  <span className="metric__v">{ctx.customer.name}</span>
                </div>
                <div className="metric">
                  <span className="label">ID</span>
                  <span className="metric__v metric__v--gold">
                    {ctx.customer.customer_id}
                  </span>
                </div>
                <div className="metric">
                  <span className="label">Account</span>
                  <span
                    className={`metric__v ${
                      ctx.customer.account_status === "active"
                        ? ""
                        : "metric__v--warn"
                    }`}
                  >
                    {ctx.customer.account_status.replace(/_/g, " ")}
                  </span>
                </div>
                <div className="metric">
                  <span className="label">Owner</span>
                  <span className="metric__v">
                    {ctx.case.assigned_team.replace(/_/g, " ")}
                  </span>
                </div>
                <div className="metric">
                  <span className="label">Issues</span>
                  <span
                    className={`metric__v ${
                      ctx.document_issues.length ? "metric__v--err" : ""
                    }`}
                  >
                    {ctx.document_issues.length}
                  </span>
                </div>
              </motion.div>

              <motion.section
                className="panel"
                variants={riseIn}
                aria-labelledby="ret-h"
              >
                <div className="panel__head">
                  <h3 id="ret-h">Retrieved context</h3>
                  <span className="tag">Deterministic</span>
                </div>
                <RetrievalPipelineWrapper ctx={ctx} />
              </motion.section>

              <motion.section
                className="panel"
                variants={riseIn}
                aria-labelledby="case-h"
              >
                <div className="panel__head">
                  <h3 id="case-h">Case detail</h3>
                </div>
                <div className="panel__body">
                  <p className="case-desc">{ctx.case.description}</p>
                </div>
              </motion.section>

              <motion.section
                className="panel"
                variants={riseIn}
                aria-labelledby="doc-h"
              >
                <div className="panel__head">
                  <h3 id="doc-h">Documents</h3>
                  <span className="tag">{ctx.documents.length} on file</span>
                </div>
                <DocumentTable documents={ctx.documents} />
              </motion.section>

              <motion.section
                className="panel"
                variants={riseIn}
                aria-labelledby="pol-h"
              >
                <div className="panel__head">
                  <h3 id="pol-h">Policy evidence</h3>
                  <span className="tag">Retrieved</span>
                </div>
                <PolicyPanel policies={ctx.policies} />
              </motion.section>

              <motion.div variants={riseIn}>
                <RecommendationPanel caseId={ctx.case.case_id} />
              </motion.div>

              <motion.div variants={riseIn}>
                <ActionPanel
                  ctx={ctx}
                  operator={OPERATOR}
                  onDone={afterAction}
                />
              </motion.div>

              <motion.section
                className="panel"
                variants={riseIn}
                aria-labelledby="aud-h"
              >
                <div className="panel__head">
                  <h3 id="aud-h">Audit trail</h3>
                </div>
                <AuditTrail entries={audit} />
              </motion.section>
            </motion.div>
          )}

          {!ctx && !loadingCtx && !error && (
            <p className="empty">Select a case from the queue to begin.</p>
          )}
        </main>
      </div>
    </div>
  );
}

/* Split out so the pipeline replays its stagger whenever the case changes. */
function RetrievalPipelineWrapper({ ctx }: { ctx: CaseContext }) {
  return <RetrievalPipeline key={ctx.case.case_id} ctx={ctx} />;
}
