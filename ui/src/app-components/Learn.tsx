
import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ChevronDown, RefreshCw, BookAIcon } from "lucide-react";
import { OpenAPI } from "@/api/core/OpenAPI";
import { useConfigStore } from "@/stores/configStore";

type QType = "MCQ" | "TRUE_FALSE" | "FREE_TEXT";

type Question = {
  q_index: number;
  type: QType;
  question: string;
  options: string[] | null;
  explanation?: string;
};

type Explanations = {
  grammar_notes: string[];
  vocabulary: { term: string; meaning_en: string; notes: string | null }[];
  patterns: { pattern: string; meaning_en: string; example: string }[];
};

type LessonInfo = {
  language: string;
  category: "GENERAL_NOTIONS" | "REAL_SCENARIOS";
  scenario: string | null;
  theme: string;
  difficulty: string;
  text_target: string;
  translation_en: string;
  explanations: Explanations;
};

type LessonAttempt = {
  attempt_id: string;
  template_id: string;
  status: string;
  current_index: number;
  correct_count: number;
  total_questions: number;
  attempt_number: number;
  passed: boolean;
  xp_awarded: number;
  lesson: LessonInfo;
  next_question: Question | null;
};

type AnswerResponse = {
  attempt_id: string;
  question_index: number;
  correct: boolean;
  feedback: string;
  correct_answer: string;
  progress: { current: number; total: number };
  next_question: Question | null;
  completed: boolean;
  score: number;
  passed: boolean;
  min_required: number;
  xp_awarded: number;
  status: string;
  attempt_number: number;
};

function apiHeaders() {
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${OpenAPI.TOKEN}`,
  };
}

async function apiPost<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(url, {
    method: "POST",
    headers: apiHeaders(),
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    let detail = "Request failed.";
    try {
      const data = await res.json();
      detail = data.detail ?? detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }

  return res.json();
}

function categoryLabel(c: string) {
  return c === "GENERAL_NOTIONS" ? "General Notions" : "Real Scenario";
}

function capitalise(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
}

function SelectField({
  label,
  value,
  options,
  onChange,
  disabled,
}: {
  label: string;
  value: string;
  options: string[];
  onChange: (v: string) => void;
  disabled?: boolean;
}) {
  return (
    <div className="challenge-select">
      <label className="challenge-select__label">{label}</label>
      <div className="challenge-select__wrapper">
        <select
          className="challenge-select__input"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={disabled}
        >
          <option value="" disabled>
            Choose…
          </option>
          {options.map((o) => (
            <option key={o} value={o}>
              {o.split("_").map(capitalise).join(" ")}
            </option>
          ))}
        </select>
        <ChevronDown size={14} className="challenge-select__icon" />
      </div>
    </div>
  );
}

function ExplanationsPanel({ data }: { data: Explanations }) {
  const [tab, setTab] = useState<"grammar" | "vocabulary" | "patterns">("grammar");

  return (
    <div>
      <div className="explain-tabs">
        {(["grammar", "vocabulary", "patterns"] as const).map((t) => (
          <button
            key={t}
            className={`explain-tabs__btn${tab === t ? " explain-tabs__btn--active" : ""}`}
            onClick={() => setTab(t)}
          >
            {t === "grammar" ? "Grammar" : t === "vocabulary" ? "Vocabulary" : "Patterns"}
          </button>
        ))}
      </div>

      {tab === "grammar" && (
        <div className="grammar-notes">
          {(data.grammar_notes ?? []).map((note, i) => (
            <div key={i} className="grammar-notes__item">
              <div className="grammar-notes__bullet" />
              <div className="markdown-inline">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{note}</ReactMarkdown>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "vocabulary" && (
        <div className="vocab-list">
          {(data.vocabulary ?? []).map((v, i) => (
            <div key={i} className="vocab-list__row">
              <span className="vocab-list__term">{v.term}</span>
              <span className="vocab-list__meaning">{v.meaning_en}</span>
              <span className="vocab-list__note">{v.notes ?? ""}</span>
            </div>
          ))}
        </div>
      )}

      {tab === "patterns" && (
        <div className="pattern-list">
          {(data.patterns ?? []).map((p, i) => (
            <div key={i} className="pattern-list__item">
              <p className="pattern-list__pattern">{p.pattern}</p>
              <p className="pattern-list__meaning">{p.meaning_en}</p>
              <p className="pattern-list__example">{p.example}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function QuestionStep({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: Question;
  answer: string;
  setAnswer: (value: string) => void;
  disabled: boolean;
}) {
  return (
    <div className="qcard">
      <div className="qcard__head">
        <span className="qcard__number">{question.q_index + 1}</span>
        <span className="qcard__type">{question.type.replace("_", " / ")}</span>
      </div>
      <div className="qcard__body">
        <p className="qcard__question">{question.question}</p>

        {question.type === "MCQ" && question.options ? (
          <div className="qcard__options">
            {question.options.map((opt, i) => (
              <button
                key={i}
                type="button"
                className={`qcard__option${answer === opt ? " qcard__option--selected" : ""}`}
                onClick={() => !disabled && setAnswer(opt)}
                disabled={disabled}
              >
                {opt}
              </button>
            ))}
          </div>
        ) : question.type === "TRUE_FALSE" ? (
          <div className="qcard__options">
            <button
              type="button"
              className={`qcard__option${answer === "true" ? " qcard__option--selected" : ""}`}
              onClick={() => !disabled && setAnswer("true")}
              disabled={disabled}
            >
              True
            </button>
            <button
              type="button"
              className={`qcard__option${answer === "false" ? " qcard__option--selected" : ""}`}
              onClick={() => !disabled && setAnswer("false")}
              disabled={disabled}
            >
              False
            </button>
          </div>
        ) : (
          <input
            className="challenge-text-input"
            type="text"
            placeholder="Type your answer…"
            value={answer}
            onChange={(e) => !disabled && setAnswer(e.target.value)}
            disabled={disabled}
          />
        )}
      </div>
    </div>
  );
}

function LearnSetup({ onStarted }: { onStarted: (attempt: LessonAttempt) => void }) {
  const { config, selectedLanguage, loading: configLoading, fetchConfig, setLanguage } = useConfigStore();
  const [category, setCategory] = useState<"GENERAL_NOTIONS" | "REAL_SCENARIOS">("GENERAL_NOTIONS");
  const [scenario, setScenario] = useState("");
  const [difficulty, setDifficulty] = useState("adaptive");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchConfig();
  }, [fetchConfig]);

  async function startLesson() {
    if (!selectedLanguage) return;
    if (category === "REAL_SCENARIOS" && !scenario.trim()) {
      setError("Please choose a scenario.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const attempt = await apiPost<LessonAttempt>("/api/learn/start", {
        language: selectedLanguage,
        category,
        scenario: category === "REAL_SCENARIOS" ? scenario.trim() : undefined,
        difficulty,
      });
      onStarted(attempt);
    } catch (e: any) {
      setError(e.message ?? "Failed to start lesson.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page">
      <div className="page__container">
        <div className="page__header">
          <p className="page__eyebrow">Learning Engine</p>
          <h1 className="page__title">Start Lesson</h1>
          <p className="page__subtitle">
            Lessons now run as stateful attempts: read the material, answer one question at a time, and retry the same lesson if you fail.
          </p>
        </div>

        <div className="page__section">
          <p className="page__section-title">Configure</p>
          <div className="page__card challenge-setup">
            {config ? (
              <>
                <div className="challenge-setup__selectors">
                  <SelectField label="Language" value={selectedLanguage} options={config.languages} onChange={setLanguage} disabled={loading} />
                  <SelectField label="Category" value={category} options={["GENERAL_NOTIONS", "REAL_SCENARIOS"]} onChange={(v) => setCategory(v as any)} disabled={loading} />
                  <SelectField label="Difficulty" value={difficulty} options={["adaptive", ...(config.difficulties ?? ["easy", "medium", "hard"])]} onChange={setDifficulty} disabled={loading} />
                </div>

                {category === "REAL_SCENARIOS" && (
                  <div style={{ marginTop: 4 }}>
                    <label className="challenge-select__label">Scenario</label>
                    <input
                      className="challenge-text-input"
                      type="text"
                      placeholder="hotel or restaurant"
                      value={scenario}
                      onChange={(e) => {
                        setScenario(e.target.value);
                        setError("");
                      }}
                      disabled={loading}
                    />
                  </div>
                )}

                {error && <div className="challenge-error">{error}</div>}

                <button className="challenge-btn challenge-btn--primary" onClick={startLesson} disabled={loading || !selectedLanguage}>
                  {loading ? (
                    <>
                      <RefreshCw size={14} className="challenge-btn__spin" />
                      Creating lesson…
                    </>
                  ) : (
                    <>
                      <BookAIcon size={15} />
                      Start Lesson
                    </>
                  )}
                </button>
              </>
            ) : (
              <div className="challenge-loading">{configLoading ? "Loading options…" : "Failed to load options."}</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function LessonEngineView({ initialAttempt, onReset }: { initialAttempt: LessonAttempt; onReset: () => void }) {
  const [attempt, setAttempt] = useState<LessonAttempt>(initialAttempt);
  const [showTranslation, setShowTranslation] = useState(false);
  const [answer, setAnswer] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [lastResult, setLastResult] = useState<AnswerResponse | null>(null);
  const [error, setError] = useState("");

  async function submitAnswer() {
    if (!attempt.next_question || !answer.trim()) return;

    setSubmitting(true);
    setError("");

    try {
      const res = await apiPost<AnswerResponse>("/api/learn/answer", {
        attempt_id: attempt.attempt_id,
        question_index: attempt.next_question.q_index,
        answer,
      });

      setLastResult(res);
      setAnswer("");

      setAttempt((prev) => ({
        ...prev,
        status: res.status,
        current_index: res.next_question ? res.next_question.q_index : prev.total_questions,
        correct_count: res.score,
        passed: res.passed,
        xp_awarded: res.xp_awarded || prev.xp_awarded,
        attempt_number: res.attempt_number,
        next_question: res.next_question,
      }));
    } catch (e: any) {
      setError(e.message ?? "Failed to submit answer.");
    } finally {
      setSubmitting(false);
    }
  }

  async function retryLesson() {
    setSubmitting(true);
    setError("");
    try {
      const res = await apiPost<LessonAttempt>("/api/learn/retry", { attempt_id: attempt.attempt_id });
      setAttempt(res);
      setAnswer("");
      setLastResult(null);
    } catch (e: any) {
      setError(e.message ?? "Failed to retry lesson.");
    } finally {
      setSubmitting(false);
    }
  }

  const completed = attempt.status === "PASSED" || attempt.status === "FAILED";

  return (
    <div className="page">
      <div className="page__container">
        <div className="page__header">
          <p className="page__eyebrow">
            {attempt.lesson.language} · {categoryLabel(attempt.lesson.category)} · {attempt.lesson.difficulty}
          </p>
          <h1 className="page__title">{attempt.lesson.theme.split("_").map(capitalise).join(" ")}</h1>
          <p className="page__subtitle">
            Attempt {attempt.attempt_number} · Score {attempt.correct_count}/{attempt.total_questions}
          </p>
        </div>

        <div className="page__section">
          <div className="page__card">
            <div className="passage">
              <div className="passage__header">
                <div className="passage__meta">
                  <span className="page__badge page__badge--accent">{attempt.lesson.language}</span>
                  {attempt.lesson.scenario && <span className="page__badge">{attempt.lesson.scenario}</span>}
                  <span className="page__badge">{attempt.lesson.difficulty}</span>
                </div>
                <button className={`passage__toggle${showTranslation ? " passage__toggle--active" : ""}`} onClick={() => setShowTranslation((v) => !v)}>
                  <span>EN</span>
                  {showTranslation ? "Hide" : "Show"} translation
                </button>
              </div>
              <div className="passage__body">
                <div className="passage__text markdown-body">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{attempt.lesson.text_target}</ReactMarkdown>
                </div>
                {showTranslation && (
                  <>
                    <hr className="passage__divider" />
                    <div className="passage__text passage__text--translation markdown-body">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>{attempt.lesson.translation_en}</ReactMarkdown>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="page__section">
          <p className="page__section-title">Explanations</p>
          <div className="page__card">
            <ExplanationsPanel data={attempt.lesson.explanations} />
          </div>
        </div>

        <div className="page__section">
          <p className="page__section-title">Question flow</p>
          <div className="quiz">
            {!completed && attempt.next_question && (
              <>
                <div className="page__badge" style={{ marginBottom: 12 }}>
                  Question {attempt.next_question.q_index + 1} / {attempt.total_questions}
                </div>

                <QuestionStep question={attempt.next_question} answer={answer} setAnswer={setAnswer} disabled={submitting} />

                {lastResult && (
                  <div className={`qcard__feedback qcard__feedback--${lastResult.correct ? "correct" : "wrong"}`} style={{ marginBottom: 12 }}>
                    <span className="qcard__feedback-icon">{lastResult.correct ? "✓" : "✕"}</span>
                    <div className="markdown-inline">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {(lastResult.correct ? "Correct." : `Incorrect. Correct answer: ${lastResult.correct_answer}`) + (lastResult.feedback ? ` ${lastResult.feedback}` : "")}
                      </ReactMarkdown>
                    </div>
                  </div>
                )}

                {error && <div className="challenge-error" style={{ marginBottom: 12 }}>{error}</div>}

                <button className="quiz__submit" onClick={submitAnswer} disabled={submitting || !answer.trim()}>
                  {submitting ? "Submitting…" : "Submit answer"}
                </button>
              </>
            )}

            {completed && (
              <div className="quiz__result">
                <div className="quiz__score-block">
                  <span className="quiz__score">{attempt.correct_count} / {attempt.total_questions}</span>
                  <span className="quiz__score-sub">
                    {attempt.passed ? "Passed! Great job." : "Failed. You need at least 7 correct answers."}
                  </span>
                  {attempt.xp_awarded > 0 && <span className="quiz__xp-badge">+{attempt.xp_awarded} XP earned</span>}
                  <span className="page__badge">{attempt.status}</span>
                </div>

                <div className="quiz__result-actions">
                  <button className="challenge-btn challenge-btn--ghost" onClick={onReset}>← New lesson</button>
                  {!attempt.passed && (
                    <button className="challenge-btn challenge-btn--primary" onClick={retryLesson} disabled={submitting}>
                      <RefreshCw size={14} />
                      Retry same lesson
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Learn() {
  const [attempt, setAttempt] = useState<LessonAttempt | null>(null);

  if (attempt) {
    return <LessonEngineView initialAttempt={attempt} onReset={() => setAttempt(null)} />;
  }

  return <LearnSetup onStarted={setAttempt} />;
}
