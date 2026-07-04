import { useEffect } from "react";
import { Users, Copy, Check, Play, Wifi, WifiOff, RefreshCw } from "lucide-react";
import { useBattleStore } from "@/stores/battleStore";
import { useAuthStore } from "@/stores/authStore";
import { useState } from "react";

export default function BattleLobby() {
  const { lobby, lobbySnapshot, wsConnected, wsError, connectWs, sendReady, reset } =
    useBattleStore();
  const token = useAuthStore((s) => s.token);
  const [copied, setCopied] = useState(false);

  const lobbyId = (lobby as any)?.lobby_id ?? "";
  const code = (lobby as any)?.code ?? "";
  const hostUsername = (lobby as any)?.host_username ?? "";
  const numQuestions = (lobby as any)?.num_questions ?? 0;
  const maxPlayers = (lobby as any)?.max_players ?? 2;
  const language = (lobby as any)?.language ?? "";
  const topic = (lobby as any)?.topic ?? "";
  const difficulty = (lobby as any)?.difficulty ?? "";

  const players = lobbySnapshot?.players ?? (hostUsername ? [hostUsername] : []);
  const effectiveMax = lobbySnapshot?.maxPlayers ?? maxPlayers;
  const isHost = lobbySnapshot?.host === players[0] || !lobbySnapshot;
  const readyToStart = (lobbySnapshot?.readyToStart ?? false) && wsConnected;
  const waiting = players.length < effectiveMax;
  const hasEnoughPlayers = players.length >= 2;

  useEffect(() => {
    if (lobbyId && token && !wsConnected) {
      connectWs(lobbyId, token);
    }
  }, [lobbyId, token]);

  function copyCode() {
    navigator.clipboard.writeText(code).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  function capitalise(s: string) {
    return s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
  }

  return (
    <div className="page">
      <div className="page__container">
        <div className="page__header">
          <p className="page__eyebrow">Multiplayer · Waiting Room</p>
          <h1 className="page__title">Lobby</h1>
          <p className="page__subtitle">
            Share the code below with your opponents, then start when ready.
          </p>
        </div>

        {/* Connection status */}
        <div className="page__section">
          <div
            className={`battle-connection ${wsConnected ? "battle-connection--ok" : "battle-connection--pending"}`}
          >
            {wsConnected ? (
              <>
                <Wifi size={14} />
                Connected
              </>
            ) : (
              <>
                <WifiOff size={14} />
                Connecting…
              </>
            )}
          </div>
          {wsError && <div className="challenge-error" style={{ marginTop: 10 }}>{wsError}</div>}
        </div>

        {/* Lobby code */}
        <div className="page__section">
          <p className="page__section-title">Lobby code</p>
          <div className="page__card battle-code-card">
            <span className="battle-code">{code}</span>
            <button className="battle-code-copy" onClick={copyCode} title="Copy code">
              {copied ? <Check size={16} /> : <Copy size={16} />}
            </button>
          </div>
        </div>

        {/* Players */}
        <div className="page__section">
          <p className="page__section-title">Players ({players.length} / {effectiveMax})</p>
          <div className="page__card battle-players">
            {players.map((p, i) => (
              <div key={p} className="battle-player">
                <div className="battle-player__avatar">{p[0]?.toUpperCase()}</div>
                <span className="battle-player__name">{p}</span>
                {i === 0 && (
                  <span className="battle-player__badge">Host</span>
                )}
              </div>
            ))}
            {waiting && (
              <div className="battle-player battle-player--waiting">
                <div className="battle-player__avatar battle-player__avatar--ghost">?</div>
                <span className="battle-player__name battle-player__name--ghost">
                  Waiting for {effectiveMax - players.length} more player{effectiveMax - players.length !== 1 ? "s" : ""}…
                </span>
              </div>
            )}
          </div>
        </div>

        {/* Match settings recap */}
        <div className="page__section">
          <p className="page__section-title">Match settings</p>
          <div className="page__card challenge-recap" style={{ padding: 0 }}>
            {[
              ["Language", capitalise(language)],
              ["Topic", capitalise(topic)],
              ["Difficulty", capitalise(difficulty)],
              ["Questions", String(numQuestions)],
              ["Max players", String(effectiveMax)],
            ].map(([k, v]) => (
              <div key={k} className="challenge-recap__row">
                <span className="challenge-recap__key">{k}</span>
                <span className="challenge-recap__val">{v}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Actions */}
        <div className="battle-lobby-actions">
          <button className="challenge-btn challenge-btn--ghost" onClick={reset}>
            Leave lobby
          </button>
          {readyToStart ? (
            <button className="challenge-btn challenge-btn--primary" onClick={sendReady}>
              <Play size={15} />
              Start match
            </button>
          ) : (
            <button className="challenge-btn challenge-btn--primary" disabled>
              <RefreshCw size={15} className={!hasEnoughPlayers ? "challenge-btn__spin" : ""} />
              {!hasEnoughPlayers
                ? "Waiting for players…"
                : !wsConnected
                ? "Waiting for connection…"
                : "Waiting…"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
