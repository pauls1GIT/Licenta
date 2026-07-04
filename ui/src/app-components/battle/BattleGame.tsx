import { CheckCircle, XCircle, Clock } from "lucide-react";
import { useBattleStore } from "@/stores/battleStore";
import { useProfileStore } from "@/stores/profileStore";
import { useState, useEffect } from "react";

export default function BattleGame() {
  const {
    question,
    timeLeft,
    hasAnswered,
    roundResult,
    showingResult,
    sendAnswer,
    wsError,
  } = useBattleStore();
  const profile = useProfileStore((s) => s.profile);
  const myUsername = profile?.username ?? "";

  const [input, setInput] = useState("");
  const [selected, setSelected] = useState<"true" | "false" | "">("");

  // Reset local input when question changes
  const questionKey = question?.index ?? -1;
  useEffect(() => {
    setInput("");
    setSelected("");
  }, [questionKey]);

  function handleAnswer(answer: string) {
    if (hasAnswered || !question) return;
    sendAnswer(question.index, answer);
  }

  function handleTF(val: "true" | "false") {
    setSelected(val);
    handleAnswer(val);
  }

  function handleSubmitText() {
    if (!input.trim() || hasAnswered) return;
    handleAnswer(input.trim());
  }

  // Waiting for questions to be generated (game_starting received)
  if (!question && !showingResult) {
    return (
      <div className="page">
        <div className="page__container">
          <div className="battle-generating">
            <div className="battle-generating__spinner" />
            <p className="battle-generating__label">Generating questions…</p>
            <p className="battle-generating__sub">Get ready!</p>
          </div>
        </div>
      </div>
    );
  }

  const timerPct = question ? (timeLeft / question.timeLimit) * 100 : 0;
  const timerDanger = timeLeft <= 5;
  const isLastRound = roundResult
    ? roundResult.index + 1 >= (question?.total ?? roundResult.index + 1)
    : false;

  return (
    <div className="page">
      <div className="page__container">
        {/* Progress header */}
        {question && (
          <div className="battle-progress">
            <div className="battle-progress__label">
              Question {question.index + 1} of {question.total}
            </div>
            <div className="battle-progress__bar-wrap">
              <div
                className="battle-progress__bar"
                style={{ width: `${((question.index + 1) / question.total) * 100}%` }}
              />
            </div>
          </div>
        )}

        {/* Timer */}
        {question && !showingResult && (
          <div className={`battle-timer ${timerDanger ? "battle-timer--danger" : ""}`}>
            <Clock size={15} />
            <span className="battle-timer__seconds">{timeLeft}s</span>
            <div className="battle-timer__track">
              <div
                className="battle-timer__fill"
                style={{ width: `${timerPct}%` }}
              />
            </div>
          </div>
        )}

        {/* Question card */}
        {question && !showingResult && (
          <div className="page__section">
            <div className="page__card battle-question-card">
              <span
                className={`challenge-type-badge challenge-type-badge--${
                  question.type === "TRUE_FALSE" ? "tf" : "tr"
                }`}
              >
                {question.type === "TRUE_FALSE" ? "True / False" : "Translate"}
              </span>
              <p className="battle-question__prompt">{question.prompt}</p>

              {hasAnswered && (
                <div className="battle-answered">
                  <CheckCircle size={16} />
                  Answer submitted — waiting for others…
                </div>
              )}
            </div>
          </div>
        )}

        {/* Answer area */}
        {question && !showingResult && !hasAnswered && (
          <div className="page__section">
            {question.type === "TRUE_FALSE" ? (
              <div className="challenge-tf">
                <button
                  className={`challenge-tf__btn ${selected === "true" ? "challenge-tf__btn--selected" : ""}`}
                  onClick={() => handleTF("true")}
                >
                  True
                </button>
                <button
                  className={`challenge-tf__btn ${selected === "false" ? "challenge-tf__btn--selected" : ""}`}
                  onClick={() => handleTF("false")}
                >
                  False
                </button>
              </div>
            ) : (
              <div className="page__card">
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  <input
                    key={questionKey}
                    className="challenge-text-input"
                    type="text"
                    placeholder="Type your translation…"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleSubmitText()}
                    autoFocus
                  />
                  <button
                    className="challenge-btn challenge-btn--primary"
                    onClick={handleSubmitText}
                    disabled={!input.trim()}
                  >
                    Submit answer
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Round result overlay */}
        {showingResult && roundResult && (
          <div className="page__section">
            <div className="page__card battle-round-result">
              <p className="battle-round-result__answer">
                Correct answer: <strong>{roundResult.correctAnswer}</strong>
              </p>

              <div className="battle-scoreboard">
                {Object.entries(roundResult.scores).map(([username, s]) => {
                  const isMe = username === myUsername;
                  return (
                    <div
                      key={username}
                      className={`battle-scoreboard__row ${isMe ? "battle-scoreboard__row--me" : ""}`}
                    >
                      <div className="battle-scoreboard__player">
                        <div className="battle-player__avatar battle-player__avatar--sm">
                          {username[0]?.toUpperCase()}
                        </div>
                        <span>{username}</span>
                        {isMe && <span className="battle-player__badge">You</span>}
                      </div>
                      <div className="battle-scoreboard__right">
                        <span
                          className={`battle-scoreboard__correct ${
                            s.correct ? "battle-scoreboard__correct--yes" : "battle-scoreboard__correct--no"
                          }`}
                        >
                          {s.correct ? <CheckCircle size={14} /> : <XCircle size={14} />}
                          {s.correct ? `+${s.points_this_round} pts` : "0 pts"}
                        </span>
                        <span className="battle-scoreboard__total">{s.total} total</span>
                      </div>
                    </div>
                  );
                })}
              </div>

              <p className="battle-round-result__next">
                {isLastRound
                  ? "Calculating final scores…"
                  : "Next question in a moment…"}
              </p>
            </div>
          </div>
        )}

        {wsError && <div className="challenge-error">{wsError}</div>}
      </div>
    </div>
  );
}
