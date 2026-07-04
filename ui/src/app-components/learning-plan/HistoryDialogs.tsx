/**
 * HistoryDialogs.tsx
 *
 * Two layered dialogs for the Learning Plan history feature:
 *
 *  1. ModuleHistoryDialog  — full attempt timeline + per-criterion lifetime stats
 *  2. CriterionHistoryDialog — exercise-by-exercise drill-down for one criterion
 *
 * UX flow:
 *   Module panel → "History" button → ModuleHistoryDialog
 *     → click a criterion row → CriterionHistoryDialog (stacks on top)
 */
import { useEffect, useRef, useState } from "react";
import {
  X, CheckCircle2, XCircle, Clock, Target, TrendingUp,
  ChevronRight, RefreshCw, BookOpen, RotateCcw, Play,
} from "lucide-react";
import { LearningPlanService } from "@/api/services/LearningPlanService";

// ------------------------------------------------------------------------------
// Types (matching backend response shapes)
// ------------------------------------------------------------------------------

export interface AttemptSummary {
  attempt_id: string;
  mode: "LEARN" | "REVISION";
  status: "IN_PROGRESS" | "COMPLETED" | "ABANDONED";
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
  exercises_total: number;
  exercises_correct: number;
  criteria_passed_in_attempt: number;
  criteria_total: number;
}

export interface CriterionProgressSummary {
  id: string;
  description: string;
  weight: number;
  required: number;
  passed: boolean;
  attempts: number;
  lifetime_correct: number;
  first_passed_at: string | null;
  last_attempted_at: string | null;
}

export interface ModuleHistory {
  module_id: string;
  module_title: string;
  language: string;
  total_attempts: number;
  attempts: AttemptSummary[];
  criterion_progress: CriterionProgressSummary[];
}

export interface ExerciseRecord {
  attempt_id: string;
  attempt_mode: "LEARN" | "REVISION";
  attempt_started_at: string | null;
  exercise_type: string;
  prompt: string;
  user_answer: string;
  correct_answer: string;
  is_correct: boolean;
  response_time_ms: number | null;
  answered_at: string | null;
}

export interface CriterionHistory {
  module_id: string;
  module_title: string;
  language: string;
  criterion_id: string;
  description: string;
  required: number;
  passed: boolean;
  total_attempts: number;
  lifetime_correct: number;
  lifetime_total: number;
  accuracy_pct: number;
  first_passed_at: string | null;
  last_attempted_at: string | null;
  exercises: ExerciseRecord[];
}

// ------------------------------------------------------------------------------
// Helpers
// ------------------------------------------------------------------------------

function fmtDate(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString(undefined, {
    day: "2-digit", month: "short", year: "numeric",
  });
}

function fmtTime(iso: string | null): string {
  if (!iso) return "";
  return new Date(iso).toLocaleTimeString(undefined, {
    hour: "2-digit", minute: "2-digit",
  });
}

function fmtDuration(secs: number | null): string {
  if (secs == null) return "—";
  if (secs < 60) return `${secs}s`;
  const m = Math.floor(secs / 60);
  const s = secs % 60;
  return s > 0 ? `${m}m ${s}s` : `${m}m`;
}

function fmtMs(ms: number | null): string {
  if (ms == null) return "—";
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

// ------------------------------------------------------------------------------
// Base Dialog shell
// ------------------------------------------------------------------------------

function Dialog({
  onClose,
  children,
  wide,
}: {
  onClose: () => void;
  children: React.ReactNode;
  wide?: boolean;
}) {
  const overlayRef = useRef<HTMLDivElement>(null);

  // Close on Escape
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div
      className="lp-dialog-overlay"
      ref={overlayRef}
      onClick={(e) => e.target === overlayRef.current && onClose()}
    >
      <div className={`lp-dialog${wide ? " lp-dialog--wide" : ""}`}>
        {children}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------------------
// Criterion History Dialog (drill-down)
// ------------------------------------------------------------------------------

export function CriterionHistoryDialog({
  language,
  moduleId,
  criterionId,
  onClose,
}: {
  language: string;
  moduleId: string;
  criterionId: string;
  onClose: () => void;
}) {
  const [state, setState] = useState<{
    data: CriterionHistory | null;
    loading: boolean;
    error: string;
  }>({ data: null, loading: true, error: "" });

  useEffect(() => {
    let cancelled = false;
    LearningPlanService
      .getCriterionHistoryApiLearningPlanLanguageModuleIdHistoryCriterionIdGet(
        language, moduleId, criterionId,
      )
      .then((res) => {
        if (!cancelled) setState({ data: res as CriterionHistory, loading: false, error: "" });
      })
      .catch((e) => {
        if (!cancelled) setState({ data: null, loading: false, error: e?.message ?? "Failed to load" });
      });
    return () => { cancelled = true; };
  }, [language, moduleId, criterionId]);

  const { data, loading, error } = state;

  // Group exercises by attempt_id
  const grouped: { attempt_id: string; mode: string; started: string | null; rows: ExerciseRecord[] }[] = [];
  if (data) {
    const map = new Map<string, typeof grouped[0]>();
    for (const ex of data.exercises) {
      if (!map.has(ex.attempt_id)) {
        map.set(ex.attempt_id, {
          attempt_id: ex.attempt_id,
          mode: ex.attempt_mode,
          started: ex.attempt_started_at,
          rows: [],
        });
        grouped.push(map.get(ex.attempt_id)!);
      }
      map.get(ex.attempt_id)!.rows.push(ex);
    }
  }

  return (
    <Dialog onClose={onClose} wide>
      <div className="lp-dialog__header">
        <div className="lp-dialog__titles">
          <span className="lp-dialog__eyebrow">Criterion History</span>
          <h2 className="lp-dialog__title">{data?.description ?? criterionId.replace(/_/g, " ")}</h2>
        </div>
        <button className="lp-dialog__close" onClick={onClose} aria-label="Close">
          <X size={16} />
        </button>
      </div>

      {loading && (
        <div className="lp-dialog__loading">
          <RefreshCw size={18} className="lp-loading__spin" /> Loading history…
        </div>
      )}
      {error && <div className="lp-dialog__error">{error}</div>}

      {data && !loading && (
        <>
          {/* Stats bar */}
          <div className="lp-ch-stats">
            <div className="lp-ch-stat">
              <span className="lp-ch-stat__val">{data.lifetime_total}</span>
              <span className="lp-ch-stat__lbl">Exercises</span>
            </div>
            <div className="lp-ch-stat">
              <span className="lp-ch-stat__val lp-ch-stat__val--green">{data.lifetime_correct}</span>
              <span className="lp-ch-stat__lbl">Correct</span>
            </div>
            <div className="lp-ch-stat">
              <span className="lp-ch-stat__val">{data.accuracy_pct}%</span>
              <span className="lp-ch-stat__lbl">Accuracy</span>
            </div>
            <div className="lp-ch-stat">
              <span className="lp-ch-stat__val">{data.lifetime_correct}/{data.required}</span>
              <span className="lp-ch-stat__lbl">Threshold</span>
            </div>
            <div className={`lp-ch-stat lp-ch-stat--${data.passed ? "passed" : "pending"}`}>
              <span className="lp-ch-stat__val">
                {data.passed ? <CheckCircle2 size={18} /> : <Target size={18} />}
              </span>
              <span className="lp-ch-stat__lbl">{data.passed ? "Passed" : "In progress"}</span>
            </div>
          </div>

          {data.exercises.length === 0 ? (
            <p className="lp-dialog__empty">No exercises recorded yet for this criterion.</p>
          ) : (
            <div className="lp-ch-groups">
              {grouped.map((g) => {
                const correct = g.rows.filter((r) => r.is_correct).length;
                return (
                  <div key={g.attempt_id} className="lp-ch-group">
                    <div className="lp-ch-group__header">
                      <span className={`lp-ch-group__mode lp-ch-group__mode--${g.mode.toLowerCase()}`}>
                        {g.mode === "LEARN" ? <BookOpen size={11} /> : <RotateCcw size={11} />}
                        {g.mode}
                      </span>
                      <span className="lp-ch-group__date">{fmtDate(g.started)}</span>
                      <span className="lp-ch-group__score">{correct}/{g.rows.length} correct</span>
                    </div>

                    <div className="lp-ch-exercises">
                      {g.rows.map((ex, i) => (
                        <div
                          key={i}
                          className={`lp-ch-exercise lp-ch-exercise--${ex.is_correct ? "correct" : "wrong"}`}
                        >
                          <span className="lp-ch-exercise__icon">
                            {ex.is_correct
                              ? <CheckCircle2 size={13} />
                              : <XCircle size={13} />}
                          </span>
                          <div className="lp-ch-exercise__body">
                            <p className="lp-ch-exercise__prompt">{ex.prompt}</p>
                            <div className="lp-ch-exercise__answers">
                              <span className="lp-ch-exercise__answer lp-ch-exercise__answer--given">
                                You: <em>{ex.user_answer || "—"}</em>
                              </span>
                              {!ex.is_correct && ex.correct_answer && (
                                <span className="lp-ch-exercise__answer lp-ch-exercise__answer--correct">
                                  Correct: <em>{ex.correct_answer}</em>
                                </span>
                              )}
                            </div>
                          </div>
                          <div className="lp-ch-exercise__meta">
                            <span className="lp-ch-exercise__type">{ex.exercise_type}</span>
                            {ex.response_time_ms != null && (
                              <span className="lp-ch-exercise__time">
                                <Clock size={10} /> {fmtMs(ex.response_time_ms)}
                              </span>
                            )}
                            <span className="lp-ch-exercise__at">{fmtTime(ex.answered_at)}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}
    </Dialog>
  );
}

// ------------------------------------------------------------------------------
// Module History Dialog (top-level)
// ------------------------------------------------------------------------------

export function ModuleHistoryDialog({
  language,
  moduleId,
  onClose,
  onContinueAttempt,
}: {
  language: string;
  moduleId: string;
  onClose: () => void;
  onContinueAttempt?: (attemptId: string) => void;
}) {
  const [state, setState] = useState<{
    data: ModuleHistory | null;
    loading: boolean;
    error: string;
  }>({ data: null, loading: true, error: "" });
  const [drillCriterionId, setDrillCriterionId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    LearningPlanService
      .getModuleHistoryApiLearningPlanLanguageModuleIdHistoryGet(language, moduleId)
      .then((res) => {
        if (!cancelled) setState({ data: res as ModuleHistory, loading: false, error: "" });
      })
      .catch((e) => {
        if (!cancelled) setState({ data: null, loading: false, error: e?.message ?? "Failed to load" });
      });
    return () => { cancelled = true; };
  }, [language, moduleId]);

  const { data, loading, error } = state;

  return (
    <>
      <Dialog onClose={onClose} wide>
        <div className="lp-dialog__header">
          <div className="lp-dialog__titles">
            <span className="lp-dialog__eyebrow">Module History</span>
            <h2 className="lp-dialog__title">{data?.module_title ?? moduleId.replace(/_/g, " ")}</h2>
          </div>
          <button className="lp-dialog__close" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        {loading && (
          <div className="lp-dialog__loading">
            <RefreshCw size={18} className="lp-loading__spin" /> Loading history…
          </div>
        )}
        {error && <div className="lp-dialog__error">{error}</div>}

        {data && !loading && (
          <div className="lp-mh-body">
            {/* -- Attempt timeline -- */}
            <section className="lp-mh-section">
              <h3 className="lp-mh-section__title">
                <TrendingUp size={14} /> Attempts ({data.total_attempts})
              </h3>

              {data.attempts.length === 0 ? (
                <p className="lp-dialog__empty">No attempts yet.</p>
              ) : (
                <div className="lp-mh-attempts">
                  {data.attempts.map((a) => {
                    const acc = a.exercises_total > 0
                      ? Math.round((a.exercises_correct / a.exercises_total) * 100)
                      : null;
                    return (
                      <div
                        key={a.attempt_id}
                        className={`lp-mh-attempt lp-mh-attempt--${a.status.toLowerCase()}`}
                      >
                        <div className="lp-mh-attempt__left">
                          <span className={`lp-mh-attempt__mode lp-mh-attempt__mode--${a.mode.toLowerCase()}`}>
                            {a.mode === "LEARN" ? <BookOpen size={11} /> : <RotateCcw size={11} />}
                            {a.mode}
                          </span>
                          <div className="lp-mh-attempt__dates">
                            <span>{fmtDate(a.started_at)}</span>
                            {a.completed_at && (
                              <span className="lp-mh-attempt__completed">
                                → {fmtDate(a.completed_at)}
                              </span>
                            )}
                          </div>
                        </div>
                        <div className="lp-mh-attempt__stats">
                          {a.exercises_total > 0 && (
                            <span className="lp-mh-attempt__stat">
                              {a.exercises_correct}/{a.exercises_total}
                              {acc != null && <span className="lp-mh-attempt__acc"> ({acc}%)</span>}
                            </span>
                          )}
                          {a.duration_seconds != null && (
                            <span className="lp-mh-attempt__stat">
                              <Clock size={11} /> {fmtDuration(a.duration_seconds)}
                            </span>
                          )}
                          <span className="lp-mh-attempt__crit">
                            {a.criteria_passed_in_attempt}/{a.criteria_total} criteria
                          </span>
                        </div>
                        <span className={`lp-mh-attempt__status lp-mh-attempt__status--${a.status.toLowerCase()}`}>
                          {a.status}
                        </span>
                        {a.status === "IN_PROGRESS" && onContinueAttempt && (
                          <button
                            className="lp-btn lp-btn--primary lp-mh-attempt__continue"
                            onClick={() => { onContinueAttempt(a.attempt_id); onClose(); }}
                            title="Continue this session"
                          >
                            <Play size={12} /> Continue
                          </button>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </section>

            {/* -- Criterion breakdown -- */}
            <section className="lp-mh-section">
              <h3 className="lp-mh-section__title">
                <Target size={14} /> Criteria — click to see full history
              </h3>
              <div className="lp-mh-criteria">
                {data.criterion_progress.map((c) => {
                  const pct = c.passed
                    ? 100
                    : Math.min(100, Math.round((c.lifetime_correct / c.required) * 100));
                  return (
                    <button
                      key={c.id}
                      className={`lp-mh-criterion${c.passed ? " lp-mh-criterion--passed" : ""}`}
                      onClick={() => setDrillCriterionId(c.id)}
                    >
                      <span className="lp-mh-criterion__icon">
                        {c.passed ? <CheckCircle2 size={15} /> : <Target size={15} />}
                      </span>
                      <div className="lp-mh-criterion__body">
                        <span className="lp-mh-criterion__desc">{c.description}</span>
                        <div className="lp-criteria__bar-row">
                          <div className="lp-criteria__mini-bar">
                            <div
                              className={`lp-criteria__mini-fill${c.passed ? " lp-criteria__mini-fill--done" : ""}`}
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                          <span className="lp-criteria__bar-label">
                            {c.lifetime_correct}/{c.required}
                          </span>
                        </div>
                        {c.first_passed_at && (
                          <span className="lp-mh-criterion__date">
                            Passed {fmtDate(c.first_passed_at)}
                          </span>
                        )}
                      </div>
                      <div className="lp-mh-criterion__right">
                        <span className="lp-mh-criterion__attempts">{c.attempts}×</span>
                        <ChevronRight size={14} className="lp-mh-criterion__arrow" />
                      </div>
                    </button>
                  );
                })}
              </div>
            </section>
          </div>
        )}
      </Dialog>

      {/* Stacked drill-down dialog */}
      {drillCriterionId && (
        <CriterionHistoryDialog
          language={language}
          moduleId={moduleId}
          criterionId={drillCriterionId}
          onClose={() => setDrillCriterionId(null)}
        />
      )}
    </>
  );
}





