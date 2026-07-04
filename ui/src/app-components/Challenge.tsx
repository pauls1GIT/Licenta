
import { useEffect, useState } from "react";
import { SystemService } from "@/api/services/SystemService";
import { Zap, RefreshCw, CheckCircle, XCircle, ChevronDown } from "lucide-react";
import { useConfigStore } from "@/stores/configStore";
import {PracticeService} from "@/api";

type ChallengePhase = "setup" | "answering" | "result";
interface ActiveChallenge { challenge_id: string; type: "TRUE_FALSE" | "TRANSLATE"; prompt: string; difficulty: string; }
interface ChallengeResult { correct: boolean; xp_awarded: number; answer: string; }
function capitalise(s: string) { return s.charAt(0).toUpperCase() + s.slice(1).toLowerCase(); }
function topicLabel(t: string) { return t.split("_").map(capitalise).join(" "); }

function SelectField({ label, value, options, onChange, disabled }: { label: string; value: string; options: string[]; onChange: (v: string) => void; disabled?: boolean; }) {
  return <div className="challenge-select"><label className="challenge-select__label">{label}</label><div className="challenge-select__wrapper"><select className="challenge-select__input" value={value} onChange={e => onChange(e.target.value)} disabled={disabled}><option value="" disabled>Choose…</option>{options.map(o => <option key={o} value={o}>{topicLabel(o)}</option>)}</select><ChevronDown size={14} className="challenge-select__icon" /></div></div>;
}

export default function Challenge() {
  const { config, selectedLanguage, selectedTopic, loading: configLoading, fetchConfig, setLanguage, setTopic } = useConfigStore();
  const [difficulty, setDifficulty] = useState("medium");
  const [phase, setPhase] = useState<ChallengePhase>("setup");
  const [challenge, setChallenge] = useState<ActiveChallenge | null>(null);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState<ChallengeResult | null>(null);
  const [generating, setGenerating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { fetchConfig(); }, [fetchConfig]);

  async function generate() {
    if (!selectedLanguage || !selectedTopic) return;
    setGenerating(true); setError(null);
    try {
      const res = await PracticeService.challengeGenerateApiChallengeGeneratePost({ language: selectedLanguage, topic: selectedTopic, difficulty } as any);
      setChallenge({ challenge_id: res.challenge_id, type: res.type.toUpperCase() as any, prompt: res.prompt, difficulty: (res as any).difficulty ?? difficulty });
      setAnswer(""); setResult(null); setPhase("answering");
    } catch (err: any) {
      setError(err?.body?.detail ?? "Failed to generate challenge.");
    } finally { setGenerating(false); }
  }

  async function submit() {
    if (!challenge) return;
    const trimmed = answer.trim();
    if (!trimmed) { setError("Please provide an answer."); return; }
    setSubmitting(true); setError(null);
    try {
      const res = await PracticeService.challengeSubmitApiChallengeSubmitPost({ challenge_id: challenge.challenge_id, answer: trimmed });
      setResult({ correct: res.correct, xp_awarded: res.xp_awarded, answer: res.answer });
      setPhase("result");
    } catch (err: any) {
      setError(err?.body?.detail ?? "Failed to submit answer.");
    } finally { setSubmitting(false); }
  }

  function reset() { setPhase("setup"); setChallenge(null); setResult(null); setAnswer(""); setError(null); }

  return <div className="page"><div className="page__container"><div className="page__header"><p className="page__eyebrow">Practice</p><h1 className="page__title">Challenge</h1><p className="page__subtitle">Test your knowledge with AI-generated exercises.</p></div>{phase === "setup" && <div className="page__section"><p className="page__section-title">Configure</p><div className="page__card challenge-setup">{config ? <><div className="challenge-setup__selectors"><SelectField label="Language" value={selectedLanguage} options={config.languages} onChange={setLanguage} disabled={generating} /><SelectField label="Topic" value={selectedTopic} options={config.topics} onChange={setTopic} disabled={generating} /><SelectField label="Difficulty" value={difficulty} options={config.difficulties ?? ["easy", "medium", "hard"]} onChange={setDifficulty} disabled={generating} /></div>{error && <div className="challenge-error">{error}</div>}<button className="challenge-btn challenge-btn--primary" onClick={generate} disabled={generating || !selectedLanguage || !selectedTopic}>{generating ? <><RefreshCw size={15} className="challenge-btn__spin" />Generating…</> : <><Zap size={15} />Generate challenge</>}</button></> : <div className="challenge-loading">{configLoading ? "Loading options…" : "Failed to load options."}</div>}</div></div>}{phase === "answering" && challenge && <><div className="page__section"><div className="page__card challenge-prompt"><span className={`challenge-type-badge challenge-type-badge--${challenge.type === "TRUE_FALSE" ? "tf" : "tr"}`}>{challenge.type === "TRUE_FALSE" ? "True / False" : "Translate"}</span><p className="challenge-prompt__text">{challenge.prompt}</p><div className="challenge-prompt__meta"><span className="page__badge">{topicLabel(selectedLanguage)}</span><span className="page__badge">{topicLabel(selectedTopic)}</span><span className="page__badge">{topicLabel(challenge.difficulty)}</span></div></div></div><div className="page__section"><p className="page__section-title">Your answer</p><div className="page__card challenge-answer-card">{challenge.type === "TRUE_FALSE" ? <div className="challenge-tf"><button className={`challenge-tf__btn ${answer === "true" ? "challenge-tf__btn--selected" : ""}`} onClick={() => setAnswer("true")}>True</button><button className={`challenge-tf__btn ${answer === "false" ? "challenge-tf__btn--selected" : ""}`} onClick={() => setAnswer("false")}>False</button></div> : <textarea className="challenge-textarea" value={answer} onChange={e => setAnswer(e.target.value)} placeholder="Type your translation here…" rows={4} />}{error && <div className="challenge-error">{error}</div>}<div className="challenge-actions"><button className="challenge-btn challenge-btn--ghost" onClick={reset}>Back</button><button className="challenge-btn challenge-btn--primary" onClick={submit} disabled={submitting || !answer.trim()}>{submitting ? <><RefreshCw size={15} className="challenge-btn__spin" />Submitting…</> : "Submit answer"}</button></div></div></div></>}{phase === "result" && challenge && result && <div className="page__section"><div className="page__card challenge-result"><div className={`challenge-result__icon challenge-result__icon--${result.correct ? "correct" : "wrong"}`}>{result.correct ? <CheckCircle size={26} /> : <XCircle size={26} />}</div><h3 className="challenge-result__title">{result.correct ? "Correct" : "Not quite"}</h3><p className="challenge-result__text">{result.correct ? `You earned ${result.xp_awarded} XP for this challenge.` : `Correct answer: ${result.answer}`}</p>{result.correct && result.xp_awarded > 0 && <span className="quiz__xp-badge">+{result.xp_awarded} XP</span>}<div className="challenge-actions" style={{ marginTop: 18 }}><button className="challenge-btn challenge-btn--ghost" onClick={reset}>New challenge</button></div></div></div>}</div></div>;
}
