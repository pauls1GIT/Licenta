import { useState, useEffect } from "react";
import { Swords, Plus, Hash, ChevronDown, RefreshCw, Users } from "lucide-react";
import { useBattleStore } from "@/stores/battleStore";
import { useConfigStore } from "@/stores/configStore";

function capitalise(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
}
function labelOf(s: string) {
  return s.split("_").map(capitalise).join(" ");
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
              {labelOf(o)}
            </option>
          ))}
        </select>
        <ChevronDown size={14} className="challenge-select__icon" />
      </div>
    </div>
  );
}

export default function BattleEntry() {
  const { config, selectedLanguage, selectedTopic, fetchConfig, setLanguage, setTopic } =
    useConfigStore();
  const { createLobby, joinLobby, loading, error } = useBattleStore();

  const [tab, setTab] = useState<"create" | "join">("create");
  const [difficulty, setDifficulty] = useState("medium");
  const [numQuestions, setNumQuestions] = useState(5);
  const [maxPlayers, setMaxPlayers] = useState(2);
  const [joinCode, setJoinCode] = useState("");

  useEffect(() => {
    fetchConfig();
  }, []);

  async function handleCreate() {
    if (!selectedLanguage || !selectedTopic) return;
    await createLobby({
      language: selectedLanguage,
      topic: selectedTopic,
      difficulty,
      num_questions: numQuestions,
      max_players: maxPlayers,
    });
  }

  async function handleJoin() {
    if (!joinCode.trim()) return;
    await joinLobby(joinCode);
  }

  return (
    <div className="page">
      <div className="page__container">
        <div className="page__header">
          <p className="page__eyebrow">Multiplayer</p>
          <h1 className="page__title">Battle</h1>
          <p className="page__subtitle">
            Challenge friends to a real-time quiz duel. First to answer correctly wins the round.
          </p>
        </div>

        {/* Tab switcher */}
        <div className="battle-tabs">
          <button
            className={`battle-tabs__tab ${tab === "create" ? "battle-tabs__tab--active" : ""}`}
            onClick={() => setTab("create")}
          >
            <Plus size={15} />
            Create match
          </button>
          <button
            className={`battle-tabs__tab ${tab === "join" ? "battle-tabs__tab--active" : ""}`}
            onClick={() => setTab("join")}
          >
            <Hash size={15} />
            Join with code
          </button>
        </div>

        {/* Create panel */}
        {tab === "create" && (
          <div className="page__section">
            <p className="page__section-title">Match settings</p>
            <div className="page__card challenge-setup">
              {config ? (
                <>
                  <div className="challenge-setup__selectors">
                    <SelectField
                      label="Language"
                      value={selectedLanguage}
                      options={config.languages}
                      onChange={setLanguage}
                      disabled={loading}
                    />
                    <SelectField
                      label="Topic"
                      value={selectedTopic}
                      options={config.topics}
                      onChange={setTopic}
                      disabled={loading}
                    />
                    <SelectField
                      label="Difficulty"
                      value={difficulty}
                      options={config.difficulties ?? ["easy", "medium", "hard"]}
                      onChange={setDifficulty}
                      disabled={loading}
                    />
                    <div className="challenge-select">
                      <label className="challenge-select__label">Questions</label>
                      <div className="challenge-select__wrapper">
                        <select
                          className="challenge-select__input"
                          value={numQuestions}
                          onChange={(e) => setNumQuestions(Number(e.target.value))}
                          disabled={loading}
                        >
                          {[3, 5, 7, 10].map((n) => (
                            <option key={n} value={n}>
                              {n} questions
                            </option>
                          ))}
                        </select>
                        <ChevronDown size={14} className="challenge-select__icon" />
                      </div>
                    </div>
                    <div className="challenge-select">
                      <label className="challenge-select__label">Players</label>
                      <div className="challenge-select__wrapper">
                        <select
                          className="challenge-select__input"
                          value={maxPlayers}
                          onChange={(e) => setMaxPlayers(Number(e.target.value))}
                          disabled={loading}
                        >
                          {[2, 3, 4, 5, 6, 7, 8].map((n) => (
                            <option key={n} value={n}>
                              {n} players
                            </option>
                          ))}
                        </select>
                        <ChevronDown size={14} className="challenge-select__icon" />
                      </div>
                    </div>
                  </div>

                  {error && <div className="challenge-error">{error}</div>}

                  <button
                    className="challenge-btn challenge-btn--primary"
                    onClick={handleCreate}
                    disabled={loading || !selectedLanguage || !selectedTopic}
                  >
                    {loading ? (
                      <>
                        <RefreshCw size={15} className="challenge-btn__spin" />
                        Creating…
                      </>
                    ) : (
                      <>
                        <Swords size={15} />
                        Create lobby
                      </>
                    )}
                  </button>
                </>
              ) : (
                <div className="challenge-loading">Loading options…</div>
              )}
            </div>
          </div>
        )}

        {/* Join panel */}
        {tab === "join" && (
          <div className="page__section">
            <p className="page__section-title">Enter lobby code</p>
            <div className="page__card">
              <div className="battle-join">
                <p className="battle-join__hint">
                  Ask the host to share their 6-character lobby code.
                </p>
                <div className="battle-join__row">
                  <input
                    className="battle-join__input"
                    type="text"
                    maxLength={8}
                    placeholder="e.g. A3KF9Z"
                    value={joinCode}
                    onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
                    onKeyDown={(e) => e.key === "Enter" && handleJoin()}
                    disabled={loading}
                  />
                  <button
                    className="challenge-btn challenge-btn--primary"
                    onClick={handleJoin}
                    disabled={loading || !joinCode.trim()}
                  >
                    {loading ? (
                      <>
                        <RefreshCw size={15} className="challenge-btn__spin" />
                        Joining…
                      </>
                    ) : (
                      "Join"
                    )}
                  </button>
                </div>
                {error && <div className="challenge-error">{error}</div>}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
