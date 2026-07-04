import { Trophy, RefreshCw } from "lucide-react";
import { useBattleStore } from "@/stores/battleStore";
import { useProfileStore } from "@/stores/profileStore";

export default function BattleGameOver() {
  const { gameOver, reset } = useBattleStore();
  const profile = useProfileStore((s) => s.profile);
  const myUsername = profile?.username ?? "";

  if (!gameOver) return null;

  const { winner, scores, xpAwarded } = gameOver;
  const iWon = winner === myUsername;
  const isTie = winner === null;

  const sorted = Object.entries(scores).sort(([, a], [, b]) => b - a);

  return (
    <div className="page">
      <div className="page__container">
        {/* Result headline */}
        <div className="battle-gameover-hero">
          <div
            className={`battle-gameover-hero__icon ${
              isTie
                ? "battle-gameover-hero__icon--tie"
                : iWon
                ? "battle-gameover-hero__icon--win"
                : "battle-gameover-hero__icon--lose"
            }`}
          >
            <Trophy size={36} />
          </div>
          <h2 className="battle-gameover-hero__title">
            {isTie ? "It's a tie!" : iWon ? "Victory!" : "Better luck next time!"}
          </h2>
          {!isTie && (
            <p className="battle-gameover-hero__sub">
              {iWon ? "You outscored your opponent." : `${winner} won this round.`}
            </p>
          )}
        </div>

        {/* Scores */}
        <div className="page__section">
          <p className="page__section-title">Final scores</p>
          <div className="page__card battle-final-scores">
            {sorted.map(([username, pts], i) => {
              const isMe = username === myUsername;
              const xp = xpAwarded[username] ?? 0;
              return (
                <div
                  key={username}
                  className={`battle-final-score-row ${isMe ? "battle-final-score-row--me" : ""}`}
                >
                  <span className="battle-final-score-row__rank">#{i + 1}</span>
                  <div className="battle-player__avatar">{username[0]?.toUpperCase()}</div>
                  <span className="battle-final-score-row__name">
                    {username}
                    {isMe && <span className="battle-player__badge">You</span>}
                    {username === winner && (
                      <span className="battle-player__badge battle-player__badge--winner">
                        <Trophy size={11} /> Winner
                      </span>
                    )}
                  </span>
                  <div className="battle-final-score-row__right">
                    <span className="battle-final-score-row__pts">{pts} pts</span>
                    {xp > 0 && (
                      <span className="quiz__xp-badge">+{xp} XP</span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Actions */}
        <div className="challenge-actions">
          <button className="challenge-btn challenge-btn--primary" onClick={reset}>
            <RefreshCw size={15} />
            Play again
          </button>
        </div>
      </div>
    </div>
  );
}
