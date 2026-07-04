/**
 * LessonDialog.tsx
 *
 * Full-screen dialog that shows the AI-generated lesson for each criterion
 * in a module.  The lesson is fetched lazily (generated on first request).
 *
 * UX:
 *   - Left sidebar lists all criteria — click one to view its lesson.
 *   - Right pane renders the markdown lesson content.
 *   - First load shows a spinner with a "generating lesson…" note.
 *   - Subsequent loads are instant (served from DB cache).
 */
import { useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  X, BookOpen, CheckCircle2, Circle, RefreshCw, Sparkles, ChevronRight,
} from "lucide-react";
import { LearningPlanService } from "@/api/services/LearningPlanService";
import type { CriterionStatus } from "@/stores/learningPlanStore";

// ------------------------------------------------------------------------------
// Types
// ------------------------------------------------------------------------------

interface LessonData {
  module_id: string;
  module_title: string;
  language: string;
  criterion_id: string;
  description: string;
  content: string;
}

// ------------------------------------------------------------------------------
// Props
// ------------------------------------------------------------------------------

export interface LessonDialogProps {
  language: string;
  moduleId: string;
  moduleTitle: string;
  criteria: CriterionStatus[];
  /** Which criterion to open initially (defaults to first) */
  initialCriterionId?: string;
  onClose: () => void;
}

// ------------------------------------------------------------------------------
// LessonPane — fetches and renders one criterion lesson
// ------------------------------------------------------------------------------

function LessonPane({
  language,
  moduleId,
  criterion,
}: {
  language: string;
  moduleId: string;
  criterion: CriterionStatus;
}) {
  const [state, setState] = useState<{
    data: LessonData | null;
    loading: boolean;
    error: string;
  }>({ data: null, loading: true, error: "" });

  useEffect(() => {
    let cancelled = false;

    LearningPlanService.getCriterionLessonApiLearningPlanLanguageModuleIdLessonsCriterionIdGet(
      language,
      moduleId,
      criterion.id,
    )
      .then((res) => {
        if (!cancelled) setState({ data: res as LessonData, loading: false, error: "" });
      })
      .catch((e: unknown) => {
        if (!cancelled)
          setState({
            data: null,
            loading: false,
            error: (e instanceof Error ? e.message : null) ?? "Failed to load lesson.",
          });
      });

    return () => { cancelled = true; };
  }, [language, moduleId, criterion.id]);

  if (state.loading) {
    return (
      <div className="lp-lesson__loading">
        <RefreshCw size={20} className="lp-loading__spin" />
        <div>
          <p className="lp-lesson__loading-title">Generating lesson…</p>
          <p className="lp-lesson__loading-sub">
            This may take a few seconds on the first visit. The lesson will be cached afterwards.
          </p>
        </div>
      </div>
    );
  }

  if (state.error) {
    return <div className="lp-dialog__error">{state.error}</div>;
  }

  if (!state.data) return null;

  return (
    <div className="lp-lesson__content">
      <div className="lp-lesson__content-header">
        <h3 className="lp-lesson__criterion-title">{state.data.description}</h3>
        <span className="lp-lesson__ai-badge">
          <Sparkles size={11} /> AI-generated lesson
        </span>
      </div>
      <div className="lp-lesson__markdown markdown-body">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{state.data.content}</ReactMarkdown>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------------------
// LessonDialog — main export
// ------------------------------------------------------------------------------

export function LessonDialog({
  language,
  moduleId,
  moduleTitle,
  criteria,
  initialCriterionId,
  onClose,
}: LessonDialogProps) {
  const [activeCriterionId, setActiveCriterionId] = useState<string>(
    initialCriterionId ?? criteria[0]?.id ?? "",
  );
  const overlayRef = useRef<HTMLDivElement>(null);

  // Close on Escape
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const activeCriterion = criteria.find((c) => c.id === activeCriterionId) ?? criteria[0];

  const handleSelect = useCallback((id: string) => {
    setActiveCriterionId(id);
  }, []);

  return (
    <div
      className="lp-dialog-overlay lp-lesson-overlay"
      ref={overlayRef}
      onClick={(e) => e.target === overlayRef.current && onClose()}
    >
      <div className="lp-dialog lp-dialog--lesson">
        {/* -- Header -- */}
        <div className="lp-dialog__header">
          <div className="lp-dialog__titles">
            <span className="lp-dialog__eyebrow">
              <BookOpen size={11} style={{ display: "inline", marginRight: 4 }} />
              Lessons · {moduleTitle}
            </span>
            <h2 className="lp-dialog__title">{activeCriterion?.description ?? "Select a criterion"}</h2>
          </div>
          <button className="lp-dialog__close" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        {/* -- Body: sidebar + content -- */}
        <div className="lp-lesson__body">
          {/* Criteria sidebar */}
          <nav className="lp-lesson__sidebar">
            <p className="lp-lesson__sidebar-label">Criteria</p>
            <ul className="lp-lesson__sidebar-list">
              {criteria.map((c) => (
                <li key={c.id}>
                  <button
                    className={[
                      "lp-lesson__sidebar-item",
                      c.id === activeCriterionId ? "lp-lesson__sidebar-item--active" : "",
                    ].filter(Boolean).join(" ")}
                    onClick={() => handleSelect(c.id)}
                  >
                    <span className="lp-lesson__sidebar-icon">
                      {c.passed
                        ? <CheckCircle2 size={14} className="lp-lesson__icon--passed" />
                        : <Circle size={14} className="lp-lesson__icon--pending" />}
                    </span>
                    <span className="lp-lesson__sidebar-text">{c.description}</span>
                    <ChevronRight size={12} className="lp-lesson__sidebar-arrow" />
                  </button>
                </li>
              ))}
            </ul>
          </nav>

          {/* Lesson pane */}
          <div className="lp-lesson__pane">
            {activeCriterion && (
              <LessonPane
                key={activeCriterionId}
                language={language}
                moduleId={moduleId}
                criterion={activeCriterion}
              />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}


