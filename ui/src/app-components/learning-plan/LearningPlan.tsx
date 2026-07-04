import { useEffect, useMemo, useState, useCallback } from "react";
import {
  ArrowLeft, BookOpen, CheckCircle2, Circle, Clock,
  Lock, RefreshCw, RotateCcw, Sparkles, XCircle, ChevronDown,
  Search, X as XIcon, Maximize2, Trophy, Target, GraduationCap, Layers,
  BookMarked,
} from "lucide-react";
import ReactFlow, {
  Background,
  BackgroundVariant,
  Controls,
  MiniMap,
  Handle,
  Position,
  MarkerType,
  ReactFlowProvider,
  useReactFlow,
  type Node,
  type Edge,
  type NodeProps,
} from "reactflow";
import "reactflow/dist/style.css";

import { useConfigStore } from "@/stores/configStore";
import {
  useLearningPlanStore,
  type ExerciseData,
  type ModuleNode,
  type ModuleStatus,
  type SessionData,
} from "@/stores/learningPlanStore";
import { buildLayout, STATUS_LABELS } from "./graphLayout";
import { ModuleHistoryDialog } from "./HistoryDialogs";
import { LessonDialog } from "./LessonDialog";

// ------------------------------------------------------------------------------
// Small utilities
// ------------------------------------------------------------------------------
function cap(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
}

/**
 * Pick which side handles to connect based on the relative position
 * of two nodes. Works whether the buildLayout is horizontal or vertical.
 */
function pickHandles(
    from: { x: number; y: number; w: number; h: number },
    to: { x: number; y: number; w: number; h: number },
) {
  const dx = (to.x + to.w / 2) - (from.x + from.w / 2);
  const dy = (to.y + to.h / 2) - (from.y + from.h / 2);
  if (Math.abs(dx) > Math.abs(dy)) {
    return {
      sourceHandle: dx > 0 ? "right" : "left",
      targetHandle: dx > 0 ? "left"  : "right",
    };
  }
  return {
    sourceHandle: dy > 0 ? "bottom" : "top",
    targetHandle: dy > 0 ? "top"    : "bottom",
  };
}

// Status → color (kept in sync with _learning_plan.scss)
const STATUS_COLOR: Record<ModuleStatus, string> = {
  LOCKED:      "#8099b0",
  AVAILABLE:   "#1c5fa8",
  IN_PROGRESS: "#e07b2a",
  COMPLETED:   "#3d9e72",
};

// ------------------------------------------------------------------------------
// ExerciseCard — renders the LLM-generated exercise
// ------------------------------------------------------------------------------
function ExerciseCard({
                        exercise,
                        answer,
                        setAnswer,
                        disabled,
                        onSubmit,
                      }: {
  exercise: ExerciseData;
  answer: string;
  setAnswer: (v: string) => void;
  disabled: boolean;
  onSubmit?: () => void;
}) {
  const type = exercise.type ?? "FREE_TEXT";

  return (
      <div className="lp-exercise">
        <div className="lp-exercise__prompt">{exercise.prompt ?? exercise.raw}</div>

        {exercise.hint && (
            <div className="lp-exercise__hint">
              <Sparkles size={12} /> {exercise.hint}
            </div>
        )}

        {type === "MCQ" && exercise.options ? (
            <div className="lp-exercise__options">
              {exercise.options.map((opt) => (
                  <button
                      key={opt}
                      className={`lp-exercise__option${answer === opt ? " lp-exercise__option--selected" : ""}`}
                      onClick={() => !disabled && setAnswer(opt)}
                      disabled={disabled}
                  >
                    <span className={`lp-exercise__radio${answer === opt ? " lp-exercise__radio--filled" : ""}`} />
                    {opt}
                  </button>
              ))}
            </div>
        ) : type === "TRUE_FALSE" ? (
            <div className="lp-exercise__tf">
              {(["true", "false"] as const).map((v) => (
                  <button
                      key={v}
                      className={`lp-exercise__tf-btn${answer === v ? " lp-exercise__tf-btn--selected" : ""}`}
                      onClick={() => !disabled && setAnswer(v)}
                      disabled={disabled}
                  >
                    {v === "true" ? "True" : "False"}
                  </button>
              ))}
            </div>
        ) : (
            <input
                className="lp-exercise__input"
                type="text"
                placeholder="Type your answer…"
                value={answer}
                onChange={(e) => !disabled && setAnswer(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !disabled && answer.trim()) {
                    onSubmit?.();
                  }
                }}
                disabled={disabled}
                autoFocus
            />
        )}
      </div>
  );
}

// ------------------------------------------------------------------------------
// CriteriaProgress — compact list of criteria inside the session view
// ------------------------------------------------------------------------------
function CriteriaProgress({
                            criteria,
                            activeCriterionId,
                            onPractice,
                            disabled,
                          }: {
  criteria: SessionData["criteria"];
  activeCriterionId: string | null;
  onPractice?: (criterionId: string) => void;
  disabled?: boolean;
}) {
  return (
      <div className="lp-criteria">
        {criteria.map((c) => {
          const required = c.required ?? 1;
          const correct  = c.correct_count ?? 0;
          const pct      = c.passed ? 100 : Math.min(100, Math.round((correct / required) * 100));
          const isActive = activeCriterionId === c.id;
          return (
              <div
                  key={c.id}
                  className={`lp-criteria__item${c.passed ? " lp-criteria__item--passed" : ""}${isActive ? " lp-criteria__item--active" : ""}${onPractice && !disabled ? " lp-criteria__item--clickable" : ""}`}
                  onClick={() => onPractice && !disabled && onPractice(c.id)}
                  title={onPractice && !disabled ? `Practice: ${c.description}` : undefined}
                  role={onPractice && !disabled ? "button" : undefined}
                  tabIndex={onPractice && !disabled ? 0 : undefined}
                  onKeyDown={(e) => {
                    if ((e.key === "Enter" || e.key === " ") && onPractice && !disabled) {
                      e.preventDefault();
                      onPractice(c.id);
                    }
                  }}
              >
            <span className="lp-criteria__icon">
              {c.passed ? <CheckCircle2 size={14} /> : <Circle size={14} />}
            </span>
                <div className="lp-criteria__body">
                  <span className="lp-criteria__desc">{c.description}</span>
                  {required > 1 && (
                      <div className="lp-criteria__bar-row">
                        <div className="lp-criteria__mini-bar">
                          <div
                              className={`lp-criteria__mini-fill${c.passed ? " lp-criteria__mini-fill--done" : ""}`}
                              style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="lp-criteria__bar-label">
                    {c.passed ? `${required}/${required}` : `${correct}/${required}`}
                  </span>
                      </div>
                  )}
                </div>
                {c.attempts > 0 && (
                    <span className="lp-criteria__attempts">{c.attempts}×</span>
                )}
              </div>
          );
        })}
      </div>
  );
}

// ------------------------------------------------------------------------------
// ExerciseView — full learning session screen (UNCHANGED)
// ------------------------------------------------------------------------------
function ExerciseView({ onExit }: { onExit: () => void }) {
  const {
    attemptId, session, sessionLoading,
    lastResult, submitting,
    fetchSession, submitAnswer, refreshPlan, exitSession,
  } = useLearningPlanStore();

  const [answer, setAnswer] = useState("");
  const [error, setError]   = useState("");
  const [exerciseStartedAt, setExerciseStartedAt] = useState<number>(() => Date.now());
  const [showCompleted, setShowCompleted] = useState(false);
  const [targetedCriterionId, setTargetedCriterionId] = useState<string | null>(null);

  useEffect(() => {
    if (attemptId && !session) {
      fetchSession(attemptId).then(() => setExerciseStartedAt(Date.now()));
    }
  }, [attemptId, session, fetchSession]);

  async function loadNextExercise(criterionId?: string) {
    if (!attemptId) return;
    setAnswer("");
    setError("");
    setTargetedCriterionId(criterionId ?? null);
    try {
      await fetchSession(attemptId, criterionId);
      setExerciseStartedAt(Date.now());
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to load next exercise.");
    }
  }

  async function handlePracticeCriterion(criterionId: string) {
    if (submitting || sessionLoading) return;
    if (!lastResult && session?.exercise.criterion_id === criterionId) return;
    await loadNextExercise(criterionId);
  }

  async function handleSubmit() {
    if (!session || !answer.trim()) return;
    const ms = Date.now() - exerciseStartedAt;
    setError("");
    try {
      const result = await submitAnswer(
          session.exercise.criterion_id,
          answer.trim(),
          ms,
      );
      if (result.module_completed) {
        await refreshPlan();
        setShowCompleted(true);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to submit.");
    }
  }

  function handleExit() {
    exitSession();
    onExit();
  }

  if (showCompleted && session) {
    const totalXp = lastResult?.xp_awarded ?? 0;
    return (
        <div className="page">
          <div className="page__container">
            <div className="lp-completed">
              <div className="lp-completed__icon">🎉</div>
              <h2 className="lp-completed__title">Module Complete!</h2>
              <p className="lp-completed__sub">
                You finished <strong>{session.module_title}</strong>
              </p>
              {totalXp > 0 && (
                  <div className="lp-completed__xp">+{totalXp} XP earned</div>
              )}
              <div className="lp-completed__criteria">
                {session.criteria.map((c) => (
                    <div key={c.id} className="lp-completed__criterion">
                      <CheckCircle2 size={15} className="lp-completed__check" />
                      <span>{c.description}</span>
                    </div>
                ))}
              </div>
              <button className="lp-btn lp-btn--primary" onClick={handleExit}>
                Back to Plan
              </button>
            </div>
          </div>
        </div>
    );
  }

  if (sessionLoading || !session) {
    return (
        <div className="page">
          <div className="page__container">
            <div className="lp-loading">
              <RefreshCw size={20} className="lp-loading__spin" />
              Generating exercise…
            </div>
          </div>
        </div>
    );
  }

  const exercise = session.exercise;
  const resultShown = !!lastResult && lastResult.criterion_id === exercise.criterion_id && !showCompleted;

  return (
      <div className="page">
        <div className="page__container">
          <div className="page__header">
            <button className="lp-back-btn" onClick={handleExit}>
              <ArrowLeft size={14} /> Back to Plan
            </button>
            <p className="page__eyebrow">
              {session.mode === "REVISION" ? "Revision" : "Learning"} · {session.language}
            </p>
            <h1 className="page__title">{session.module_title}</h1>
          </div>

          <div className="page__section">
            <p className="page__section-title">
              Criteria Progress
              <span className="lp-criteria-hint">click any criterion to practice it</span>
            </p>
            <div className="page__card">
              <CriteriaProgress
                  criteria={session.criteria}
                  activeCriterionId={resultShown ? null : exercise.criterion_id}
                  onPractice={handlePracticeCriterion}
                  disabled={submitting || sessionLoading}
              />
            </div>
          </div>

          <div className="page__section">
            <p className="page__section-title">
              Exercise
              <span className="lp-criterion-tag">
              {exercise.criterion_id.replace(/_/g, " ")}
            </span>
              {targetedCriterionId && (
                  <span className="lp-criterion-tag lp-criterion-tag--targeted">
                📌 Focused practice
              </span>
              )}
            </p>
            <div className="page__card">
              <ExerciseCard
                  exercise={exercise}
                  answer={answer}
                  setAnswer={setAnswer}
                  disabled={submitting || resultShown}
                  onSubmit={handleSubmit}
              />

              {resultShown && lastResult && (
                  <div className={`lp-feedback lp-feedback--${lastResult.correct ? "correct" : "wrong"}`}>
                <span className="lp-feedback__icon">
                  {lastResult.correct ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                </span>
                    <div className="lp-feedback__body">
                      <p className="lp-feedback__verdict">
                        {!lastResult.correct
                            ? "Not quite."
                            : lastResult.passed
                                ? "Criterion mastered! 🎯"
                                : `Correct! (${lastResult.correct_count}/${lastResult.required})`}
                      </p>
                      {lastResult.feedback && (
                          <p className="lp-feedback__text">{lastResult.feedback}</p>
                      )}
                      {!lastResult.correct && lastResult.correct_example && (
                          <p className="lp-feedback__example">
                            Example: <em>{lastResult.correct_example}</em>
                          </p>
                      )}
                      {lastResult.correct && !lastResult.passed && lastResult.required > 1 && (
                          <div className="lp-feedback__progress">
                            <div className="lp-criteria__mini-bar">
                              <div
                                  className="lp-criteria__mini-fill"
                                  style={{ width: `${Math.round((lastResult.correct_count / lastResult.required) * 100)}%` }}
                              />
                            </div>
                            <span className="lp-criteria__bar-label">
                        {lastResult.correct_count}/{lastResult.required} correct
                      </span>
                          </div>
                      )}
                      {lastResult.xp_awarded > 0 && (
                          <span className="quiz__xp-badge">+{lastResult.xp_awarded} XP</span>
                      )}
                    </div>
                  </div>
              )}

              {error && <div className="challenge-error" style={{ marginTop: 12 }}>{error}</div>}

              <div className="lp-exercise__actions">
                {!resultShown ? (
                    <button
                        className="lp-btn lp-btn--primary"
                        onClick={handleSubmit}
                        disabled={submitting || !answer.trim()}
                    >
                      {submitting ? (
                          <><RefreshCw size={13} className="challenge-btn__spin" /> Evaluating…</>
                      ) : (
                          "Submit Answer"
                      )}
                    </button>
                ) : (
                    <div className="lp-exercise__next-actions">
                      <button className="lp-btn lp-btn--primary" onClick={() => loadNextExercise(targetedCriterionId ?? undefined)}>
                        {targetedCriterionId ? "Next (same criterion) →" : "Next Exercise →"}
                      </button>
                      {targetedCriterionId && (
                          <button className="lp-btn lp-btn--ghost" onClick={() => loadNextExercise()}>
                            Let the system choose
                          </button>
                      )}
                    </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
  );
}

// ------------------------------------------------------------------------------
// ModuleDetailPanel — slides in from right when a node is selected
// ------------------------------------------------------------------------------
function ModuleDetailPanel({
                             module,
                             onStart,
                             onContinue,
                             onRevise,
                             onHistory,
                             onLesson,
                             onCriterionLesson,
                             onClose,
                             starting,
                           }: {
  module: ModuleNode;
  onStart: () => void;
  onContinue: () => void;
  onRevise: () => void;
  onHistory: () => void;
  onLesson: () => void;
  onCriterionLesson: (criterionId: string) => void;
  onClose: () => void;
  starting: boolean;
}) {
  const passedCount = module.criteria.filter((c) => c.passed).length;

  return (
      <div className="lp-panel">
        <div className="lp-panel__header">
          <div className="lp-panel__titles">
            <div className="lp-panel__badges">
            <span className={`lp-badge lp-badge--${module.status.toLowerCase()}`}>
              {STATUS_LABELS[module.status]}
            </span>
              <span className="lp-badge lp-badge--level">{module.level}</span>
            </div>
            <h2 className="lp-panel__title">{module.title}</h2>
            <p className="lp-panel__subject">{module.subject}</p>
          </div>
          <button className="lp-panel__close" onClick={onClose} aria-label="Close">
            <XIcon size={16} />
          </button>
        </div>

        <div className="lp-panel__progress-bar">
          <div
              className="lp-panel__progress-fill"
              style={{ width: `${module.criteria.length > 0 ? (passedCount / module.criteria.length) * 100 : 0}%` }}
          />
        </div>
        <p className="lp-panel__progress-label">
          {passedCount} / {module.criteria.length} criteria passed
        </p>

        <div className="lp-panel__criteria">
          {module.criteria.map((c) => {
            const required = c.required ?? 1;
            const correct  = c.correct_count ?? (c.passed ? required : 0);
            const pct      = c.passed ? 100 : Math.min(100, Math.round((correct / required) * 100));
            return (
                <div key={c.id} className={`lp-panel__criterion${c.passed ? " lp-panel__criterion--passed" : ""}`}>
              <span className="lp-panel__crit-icon">
                {c.passed ? <CheckCircle2 size={15} /> : <Circle size={15} />}
              </span>
                  <div className="lp-panel__crit-body">
                    <span className="lp-panel__crit-desc">{c.description}</span>
                    {required > 1 && (
                        <div className="lp-criteria__bar-row">
                          <div className="lp-criteria__mini-bar">
                            <div
                                className={`lp-criteria__mini-fill${c.passed ? " lp-criteria__mini-fill--done" : ""}`}
                                style={{ width: `${pct}%` }}
                            />
                          </div>
                          <span className="lp-criteria__bar-label">
                      {c.passed ? `${required}/${required}` : `${correct}/${required}`}
                    </span>
                        </div>
                    )}
                  </div>
                  {module.status !== "LOCKED" && (
                    <button
                      className="lp-panel__crit-lesson-btn"
                      onClick={() => onCriterionLesson(c.id)}
                      title={`View lesson: ${c.description}`}
                      aria-label={`View lesson for ${c.description}`}
                    >
                      <BookMarked size={13} />
                    </button>
                  )}
                </div>
            );
          })}
        </div>

        {module.prerequisites.length > 0 && (
            <p className="lp-panel__prereq-note">
              Requires: {module.prerequisites.join(", ").replace(/_/g, " ")}
            </p>
        )}

        <div className="lp-panel__actions">
          {module.status === "LOCKED" && (
              <button className="lp-btn lp-btn--ghost" disabled>
                <Lock size={14} /> Complete prerequisites first
              </button>
          )}
          {module.status === "AVAILABLE" && (
              <button className="lp-btn lp-btn--primary" onClick={onStart} disabled={starting}>
                {starting ? <><RefreshCw size={13} className="challenge-btn__spin" /> Starting…</> : <><BookOpen size={14} /> Start Learning</>}
              </button>
          )}
          {module.status === "IN_PROGRESS" && (
              <button className="lp-btn lp-btn--primary" onClick={onContinue} disabled={starting}>
                {starting ? <><RefreshCw size={13} className="challenge-btn__spin" /> Loading…</> : <><BookOpen size={14} /> Continue</>}
              </button>
          )}
          {module.status === "COMPLETED" && (
              <button className="lp-btn lp-btn--ghost" onClick={onRevise} disabled={starting}>
                {starting ? <><RefreshCw size={13} className="challenge-btn__spin" /> Starting…</> : <><RotateCcw size={14} /> Revise</>}
              </button>
          )}
          {module.status !== "LOCKED" && module.status !== "AVAILABLE" && (
              <button className="lp-btn lp-btn--ghost" onClick={onHistory}>
                <Clock size={14} /> History
              </button>
          )}
          {module.status !== "LOCKED" && (
              <button className="lp-btn lp-btn--ghost lp-btn--lessons" onClick={onLesson}>
                <BookMarked size={14} /> Lessons
              </button>
          )}
        </div>
      </div>
  );
}

// ------------------------------------------------------------------------------
// PlanStatsBar — overview stats above the graph
// ------------------------------------------------------------------------------
function PlanStatsBar({
  modules,
  language,
  languages,
  onLanguageChange,
}: {
  modules: ModuleNode[];
  language: string;
  languages: string[];
  onLanguageChange: (l: string) => void;
}) {
  const stats = useMemo(() => {
    const completed   = modules.filter(m => m.status === "COMPLETED").length;
    const inProgress  = modules.filter(m => m.status === "IN_PROGRESS").length;
    const available   = modules.filter(m => m.status === "AVAILABLE").length;
    const locked      = modules.filter(m => m.status === "LOCKED").length;
    const total       = modules.length;
    const totalCrit   = modules.reduce((s, m) => s + m.criteria.length, 0);
    const passedCrit  = modules.reduce(
        (s, m) => s + m.criteria.filter(c => c.passed).length, 0
    );
    const overallPct  = total > 0 ? Math.round((completed / total) * 100) : 0;
    return { completed, inProgress, available, locked, total, totalCrit, passedCrit, overallPct };
  }, [modules]);

  return (
      <div className="lp-stats">
        <div className="lp-stats__main">
          <div className="lp-stats__ring" style={{ "--pct": stats.overallPct } as React.CSSProperties}>
            <span className="lp-stats__ring-num">{stats.overallPct}%</span>
          </div>
          <div className="lp-stats__main-meta">
            <span className="lp-stats__main-label">Overall progress</span>
            <span className="lp-stats__main-value">
            {stats.completed} of {stats.total} modules complete
          </span>
          </div>
        </div>

        <div className="lp-stats__grid">
          <div className="lp-stats__cell">
            <Trophy size={14} className="lp-stats__icon lp-stats__icon--green" />
            <div>
              <div className="lp-stats__num">{stats.completed}</div>
              <div className="lp-stats__lbl">Completed</div>
            </div>
          </div>
          <div className="lp-stats__cell">
            <BookOpen size={14} className="lp-stats__icon lp-stats__icon--orange" />
            <div>
              <div className="lp-stats__num">{stats.inProgress}</div>
              <div className="lp-stats__lbl">In progress</div>
            </div>
          </div>
          <div className="lp-stats__cell">
            <GraduationCap size={14} className="lp-stats__icon lp-stats__icon--blue" />
            <div>
              <div className="lp-stats__num">{stats.available}</div>
              <div className="lp-stats__lbl">Available</div>
            </div>
          </div>
          <div className="lp-stats__cell">
            <Target size={14} className="lp-stats__icon lp-stats__icon--blue" />
            <div>
              <div className="lp-stats__num">{stats.passedCrit}<span className="lp-stats__num-tot">/{stats.totalCrit}</span></div>
              <div className="lp-stats__lbl">Criteria mastered</div>
            </div>
          </div>
        </div>

        {languages.length > 0 && (
          <div className="lp-stats__lang">
            <div className="challenge-select__wrapper">
              <select
                className="challenge-select__input"
                value={language}
                onChange={(e) => onLanguageChange(e.target.value)}
              >
                {languages.map((l) => (
                  <option key={l} value={l}>{cap(l)}</option>
                ))}
              </select>
              <ChevronDown size={14} className="challenge-select__icon" />
            </div>
          </div>
        )}
      </div>
  );
}

// ------------------------------------------------------------------------------
// PlanFilters — search + status chips
// ------------------------------------------------------------------------------
type StatusFilter = "ALL" | ModuleStatus;

function PlanFilters({
                       modules,
                       statusFilter, setStatusFilter,
                       search, setSearch,
                     }: {
  modules: ModuleNode[];
  statusFilter: StatusFilter;
  setStatusFilter: (s: StatusFilter) => void;
  search: string;
  setSearch: (q: string) => void;
}) {
  const counts = useMemo(() => {
    const c: Record<StatusFilter, number> = {
      ALL: modules.length,
      LOCKED: 0, AVAILABLE: 0, IN_PROGRESS: 0, COMPLETED: 0,
    };
    modules.forEach(m => { c[m.status] += 1; });
    return c;
  }, [modules]);

  const chips: { key: StatusFilter; label: string }[] = [
    { key: "ALL",         label: "All" },
    { key: "AVAILABLE",   label: "Available" },
    { key: "IN_PROGRESS", label: "In progress" },
    { key: "COMPLETED",   label: "Completed" },
    { key: "LOCKED",      label: "Locked" },
  ];

  return (
      <div className="lp-filters">
        <div className="lp-filters__search">
          <Search size={14} className="lp-filters__search-icon" />
          <input
              type="text"
              className="lp-filters__search-input"
              placeholder="Search modules…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
          />
          {search && (
              <button
                  className="lp-filters__search-clear"
                  onClick={() => setSearch("")}
                  aria-label="Clear search"
              >
                <XIcon size={12} />
              </button>
          )}
        </div>

        <div className="lp-filters__chips">
          {chips.map((c) => (
              <button
                  key={c.key}
                  className={`lp-chip lp-chip--${c.key.toLowerCase()}${statusFilter === c.key ? " lp-chip--active" : ""}`}
                  onClick={() => setStatusFilter(c.key)}
              >
                {c.label}
                <span className="lp-chip__count">{counts[c.key]}</span>
              </button>
          ))}
        </div>
      </div>
  );
}

// ------------------------------------------------------------------------------
// ModuleFlowNode — custom React Flow node
// ------------------------------------------------------------------------------
interface ModuleFlowNodeData {
  module: ModuleNode;
  w: number;
  h: number;
  dimmed: boolean;
  highlighted: boolean;
}

function ModuleFlowNode({ data, selected }: NodeProps<ModuleFlowNodeData>) {
  const mod = data.module;
  const passedCount = mod.criteria.filter((c) => c.passed).length;
  const totalCount  = mod.criteria.length;

  // Hidden handles on every side — we pick which one to use per-edge
  const handleStyle: React.CSSProperties = {
    opacity: 0,
    width: 1,
    height: 1,
    background: "transparent",
    border: 0,
    pointerEvents: "none",
  };

  return (
      <>
        <Handle id="top"    type="target" position={Position.Top}    style={handleStyle} />
        <Handle id="left"   type="target" position={Position.Left}   style={handleStyle} />
        <Handle id="bottom" type="source" position={Position.Bottom} style={handleStyle} />
        <Handle id="right"  type="source" position={Position.Right}  style={handleStyle} />

        <div
            className={[
              "lp-node",
              `lp-node--${mod.status.toLowerCase()}`,
              selected ? "lp-node--selected" : "",
              data.dimmed ? "lp-node--dimmed" : "",
              data.highlighted ? "lp-node--highlighted" : "",
            ].filter(Boolean).join(" ")}
            style={{ width: data.w, height: data.h }}
        >
          <div className="lp-node__status-dot" />
          <span className="lp-node__level">{mod.level}</span>
          <p className="lp-node__title">{mod.title}</p>
          {mod.status !== "LOCKED" && totalCount > 0 && (
              <div className="lp-node__bar">
                <div
                    className="lp-node__bar-fill"
                    style={{ width: `${(passedCount / totalCount) * 100}%` }}
                />
              </div>
          )}
          {mod.status === "LOCKED" && (
              <span className="lp-node__lock">
            <Lock size={12} />
          </span>
          )}
        </div>
      </>
  );
}

const NODE_TYPES = { module: ModuleFlowNode };

// ------------------------------------------------------------------------------
// PlanFlowGraph — React Flow rendering of the DAG
// ------------------------------------------------------------------------------
function PlanFlowGraphInner({
                              modules,
                              selectedId,
                              onSelect,
                            }: {
  modules: ModuleNode[];
  selectedId: string | null;
  onSelect: (id: string | null) => void;
}) {
  const { fitView } = useReactFlow();

  // Compute the set of prerequisite ancestors of the selected module
  // so we can highlight the path leading to it.
  const ancestorIds = useMemo(() => {
    if (!selectedId) return new Set<string>();
    const byId: Record<string, ModuleNode> = {};
    modules.forEach((m) => { byId[m.id] = m; });
    const set = new Set<string>();
    const visit = (id: string) => {
      const m = byId[id];
      if (!m) return;
      m.prerequisites.forEach((p) => {
        if (!set.has(p)) {
          set.add(p);
          visit(p);
        }
      });
    };
    visit(selectedId);
    return set;
  }, [selectedId, modules]);

  // Build nodes & edges from buildLayout
  const { nodes, edges, canvasW, canvasH } = useMemo(() => {
    const layout = buildLayout(modules);
    const moduleById: Record<string, ModuleNode> = {};
    modules.forEach((m) => { moduleById[m.id] = m; });

    const someHighlight = selectedId !== null;

    const nodes: Node<ModuleFlowNodeData>[] = modules
        .map((mod) => {
          const pos = layout.nodes[mod.id];
          if (!pos) return null;
          const isSelected   = selectedId === mod.id;
          const isAncestor   = ancestorIds.has(mod.id);
          const dimmed       = someHighlight && !isSelected && !isAncestor;
          return {
            id: mod.id,
            type: "module",
            position: { x: pos.x, y: pos.y },
            data: {
              module: mod,
              w: pos.w,
              h: pos.h,
              dimmed,
              highlighted: isAncestor,
            },
            // Tell React Flow the size up front so connections route correctly
            width: pos.w,
            height: pos.h,
            selected: isSelected,
            draggable: false,
            connectable: false,
            selectable: true,
          } as Node<ModuleFlowNodeData>;
        })
        .filter(Boolean) as Node<ModuleFlowNodeData>[];

    const edges: Edge[] = layout.edges
        .filter(({ from, to }) => moduleById[from] && moduleById[to])
        .map(({ from, to }) => {
          const fromMod = moduleById[from];
          const isActive = fromMod.status === "COMPLETED" || fromMod.status === "IN_PROGRESS";
          const isOnPath = ancestorIds.has(from) && (to === selectedId || ancestorIds.has(to));
          const fromPos = layout.nodes[from];
          const toPos   = layout.nodes[to];
          const handles = pickHandles(fromPos, toPos);

          const stroke = isOnPath
              ? "#1c5fa8"
              : isActive
                  ? "#1c5fa8"
                  : "#c8d4e2";

          return {
            id: `${from}__${to}`,
            source: from,
            target: to,
            ...handles,
            type: "smoothstep",
            animated: fromMod.status === "IN_PROGRESS" || isOnPath,
            style: {
              stroke,
              strokeWidth: isOnPath ? 2.5 : (isActive ? 2 : 1.5),
              strokeDasharray: isActive || isOnPath ? undefined : "5 4",
              opacity: someHighlight && !isOnPath ? 0.18 : (isActive ? 0.6 : 0.55),
            },
            markerEnd: {
              type: MarkerType.ArrowClosed,
              color: stroke,
              width: 14,
              height: 14,
            },
          } as Edge;
        });

    return {
      nodes,
      edges,
      canvasW: layout.canvasW,
      canvasH: layout.canvasH,
    };
  }, [modules, selectedId, ancestorIds]);

  // Auto-fit view when the visible module set changes
  useEffect(() => {
    const id = setTimeout(() => fitView({ padding: 0.18, duration: 350 }), 0);
    return () => clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [modules.length]);

  const handleNodeClick = useCallback((_e: React.MouseEvent, n: Node) => {
    onSelect(n.id === selectedId ? null : n.id);
  }, [onSelect, selectedId]);

  const handlePaneClick = useCallback(() => onSelect(null), [onSelect]);

  if (nodes.length === 0) {
    return (
        <div className="lp-flow-empty">
          <Layers size={28} />
          <p>No modules match your filters</p>
        </div>
    );
  }

  return (
      <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={NODE_TYPES}
          fitView
          fitViewOptions={{ padding: 0.18 }}
          minZoom={0.25}
          maxZoom={1.5}
          nodesDraggable={false}
          nodesConnectable={false}
          elementsSelectable
          onNodeClick={handleNodeClick}
          onPaneClick={handlePaneClick}
          proOptions={{ hideAttribution: true }}
          // Ensure the canvas can fit comfortably even with large layouts
          defaultViewport={{ x: 0, y: 0, zoom: 0.8 }}
          // Pass the computed canvas size as a hint (informational)
          data-canvas-w={canvasW}
          data-canvas-h={canvasH}
      >
        <Background variant={BackgroundVariant.Dots} gap={18} size={1.2} color="#c8d4e2" />
        <Controls
            showInteractive={false}
            position="bottom-right"
            className="lp-flow-controls"
        />

      </ReactFlow>
  );
}

function PlanFlowGraph(props: {
  modules: ModuleNode[];
  selectedId: string | null;
  onSelect: (id: string | null) => void;
}) {
  return (
      <ReactFlowProvider>
        <PlanFlowGraphInner {...props} />
      </ReactFlowProvider>
  );
}

// ------------------------------------------------------------------------------
// LearningPlan — root component
// ------------------------------------------------------------------------------
export default function LearningPlan() {
  const {
    plan, planLoading, planError,
    startModule, continueModule, exitSession, fetchPlan,
  } = useLearningPlanStore();

  const { config, fetchConfig, selectedLanguage: language, setLanguage } = useConfigStore();

  const [selectedModuleId, setSelectedModuleId] = useState<string | null>(null);
  const [inSession, setInSession] = useState(false);
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState("");
  const [historyModuleId, setHistoryModuleId] = useState<string | null>(null);
  const [lessonState, setLessonState] = useState<{ moduleId: string; criterionId?: string } | null>(null);

  const [statusFilter, setStatusFilter] = useState<StatusFilter>("ALL");
  const [search, setSearch] = useState("");

  useEffect(() => { fetchConfig(); }, [fetchConfig]);

  useEffect(() => {
    if (language) fetchPlan(language);
  }, [language, fetchPlan]);

  // Reset view when language changes
  useEffect(() => {
    setSelectedModuleId(null);
    setStatusFilter("ALL");
    setSearch("");
  }, [language]);

  // Filtered modules used to drive the graph
  const visibleModules = useMemo(() => {
    if (!plan) return [];
    return plan.modules.filter((m) => {
      if (statusFilter !== "ALL" && m.status !== statusFilter) return false;
      if (search) {
        const q = search.toLowerCase();
        if (
            !m.title.toLowerCase().includes(q) &&
            !m.subject.toLowerCase().includes(q)
        ) return false;
      }
      return true;
    });
  }, [plan, statusFilter, search]);

  // Always look up the selected module from the full module list,
  // so the panel still works for items hidden by the filter
  const selectedModule = plan?.modules.find((m) => m.id === selectedModuleId) ?? null;

  async function handleStart(mode: "LEARN" | "REVISION" = "LEARN") {
    if (!selectedModule || !language) return;
    setStarting(true);
    setStartError("");
    try {
      await startModule(selectedModule.id, language, mode);
      setInSession(true);
    } catch (e: unknown) {
      setStartError(e instanceof Error ? e.message : "Failed to start module.");
    } finally {
      setStarting(false);
    }
  }

  function handleContinue() {
    if (!selectedModule || !language) return;
    const attemptId = selectedModule.active_attempt_id;
    if (!attemptId) {
      // Fallback: start a new session if no active attempt ID is available
      handleStart("LEARN");
      return;
    }
    continueModule(selectedModule.id, attemptId);
    setInSession(true);
  }

  function handleExitSession() {
    exitSession();
    setInSession(false);
    if (language) fetchPlan(language);
  }

  // -- In-session view ----------------------------------------------------
  if (inSession) {
    return <ExerciseView onExit={handleExitSession} />;
  }

  // -- Plan view ----------------------------------------------------------
  return (
      <div className="page page--full">
        <div className="page__container lp-page__container">


          {planError && (
              <div className="challenge-error" style={{ marginTop: 24 }}>{planError}</div>
          )}

          {planLoading && (
              <div className="lp-loading">
                <RefreshCw size={18} className="lp-loading__spin" />
                Loading plan…
              </div>
          )}

          {plan && !planLoading && (
              <>
                <PlanStatsBar
                    modules={plan.modules}
                    language={language ?? ""}
                    languages={config?.languages ?? []}
                    onLanguageChange={setLanguage}
                />
                <PlanFilters
                    modules={plan.modules}
                    statusFilter={statusFilter}
                    setStatusFilter={setStatusFilter}
                    search={search}
                    setSearch={setSearch}
                />

                <div className={`lp-workspace${selectedModule ? " lp-workspace--panel-open" : ""}`}>
                  {/* React Flow viewport */}
                  <div className="lp-flow-wrapper">
                    <PlanFlowGraph
                        modules={visibleModules}
                        selectedId={selectedModuleId}
                        onSelect={(id) => setSelectedModuleId(id)}
                    />
                  </div>

                  {selectedModule && (
                      <ModuleDetailPanel
                          module={selectedModule}
                          onStart={() => handleStart("LEARN")}
                          onContinue={handleContinue}
                          onRevise={() => handleStart("REVISION")}
                          onHistory={() => setHistoryModuleId(selectedModule.id)}
                          onLesson={() => setLessonState({ moduleId: selectedModule.id })}
                          onCriterionLesson={(cid) => setLessonState({ moduleId: selectedModule.id, criterionId: cid })}
                          onClose={() => setSelectedModuleId(null)}
                          starting={starting}
                      />
                  )}
                </div>
              </>
          )}

          {startError && (
              <div className="challenge-error" style={{ marginTop: 12 }}>{startError}</div>
          )}
        </div>

        {historyModuleId && language && (
            <ModuleHistoryDialog
                language={language}
                moduleId={historyModuleId}
                onClose={() => setHistoryModuleId(null)}
                onContinueAttempt={(attemptId) => {
                  const mod = plan?.modules.find((m) => m.id === historyModuleId);
                  if (mod) {
                    continueModule(mod.id, attemptId);
                    setHistoryModuleId(null);
                    setInSession(true);
                  }
                }}
            />
        )}

        {lessonState && language && (() => {
          const mod = plan?.modules.find((m) => m.id === lessonState.moduleId);
          if (!mod) return null;
          return (
            <LessonDialog
              language={language}
              moduleId={mod.id}
              moduleTitle={mod.title}
              criteria={mod.criteria}
              initialCriterionId={lessonState.criterionId}
              onClose={() => setLessonState(null)}
            />
          );
        })()}
      </div>
  );
}