
import { useEffect, useMemo, useState } from "react";
import { SystemService } from "@/api/services/SystemService";
import { useProfileStore, type Friend, type XPLogEntry } from "@/stores/profileStore";

function initials(name: string) {
  return (name || "").split("_").map(w => w[0]?.toUpperCase() ?? "").slice(0, 2).join("");
}

function sourceLabel(source: string) {
  const map: Record<string, string> = {
    LEARN_PASS: "Lesson",
    CHALLENGE_CORRECT: "Challenge",
    REVIEW_CORRECT: "Review",
    FRIEND_ACCEPTED: "Friend",
    BATTLE_PLAYED: "Battle",
    BATTLE_WIN: "Battle Win",
  };
  return map[source] ?? source;
}

function timeAgo(iso: string) {
  const diff = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

function fmtSec(seconds: number) {
  if (!seconds) return "0m";
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return m ? `${m}m ${s}s` : `${s}s`;
}

function ProfileHero({ username, xp, level }: { username: string; xp: number; level: number }) {
  return (
    <div className="profile-hero">
      <div className="profile-hero__avatar">{initials(username)}</div>
      <div className="profile-hero__info">
        <h2 className="profile-hero__name">{username}</h2>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <span className="page__badge page__badge--accent">{xp} XP</span>
          <span className="page__badge">Level {level}</span>
        </div>
      </div>
    </div>
  );
}

function XPFeed({ logs }: { logs: XPLogEntry[] }) {
  if (!logs.length) return <div className="page__empty">No XP activity yet.</div>;
  return (
    <ul className="xp-feed">
      {logs.map(log => (
        <li key={log.id} className="xp-feed__item">
          <span className="xp-feed__reason">{sourceLabel(log.source_type)}</span>
          <span className="xp-feed__xp">+{log.final_xp} XP</span>
          <span className="xp-feed__time">{timeAgo(log.created_at)}</span>
        </li>
      ))}
    </ul>
  );
}

function FriendList({ friends, onAccept, onDecline, respondingFor }: { friends: Friend[]; onAccept: (u: string) => void; onDecline: (u: string) => void; respondingFor: string | null; }) {
  const accepted = friends.filter(f => f.status === "ACCEPTED");
  const pending = friends.filter(f => f.status === "PENDING");
  if (!accepted.length && !pending.length) return <div className="page__empty">No friends yet.</div>;
  return (
    <div>
      {!!accepted.length && <ul className="friend-list">{accepted.map(f => <li key={f.id} className="friend-list__item"><div className="friend-list__avatar">{initials(f.username)}</div><span className="friend-list__name">{f.username}</span><span className="page__badge">Friends</span></li>)}</ul>}
      {!!pending.length && <><p className="page__section-title" style={{ marginTop: accepted.length ? 20 : 0 }}>Pending requests</p><ul className="friend-list">{pending.map(f => <li key={f.id} className="friend-list__item"><div className="friend-list__avatar friend-list__avatar--pending">{initials(f.username)}</div><span className="friend-list__name">{f.username}</span><div className="friend-list__actions"><button className="friend-list__btn friend-list__btn--accept" onClick={() => onAccept(f.username)} disabled={respondingFor === f.username}>{respondingFor === f.username ? "…" : "Accept"}</button><button className="friend-list__btn friend-list__btn--decline" onClick={() => onDecline(f.username)} disabled={respondingFor === f.username}>Decline</button></div></li>)}</ul></>}
    </div>
  );
}

function AddFriendForm({ onSent }: { onSent: () => void }) {
  const [value, setValue] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  async function submit() {
    const username = value.trim();
    if (!username) return;
    setLoading(true); setError(null); setSuccess(false);
    try {
      await SystemService.sendFriendRequestApiProfileMeFriendsRequestPost({ username });
      setSuccess(true); setValue(""); onSent();
    } catch (err: any) {
      setError(err?.body?.detail ?? "Could not send request.");
    } finally { setLoading(false); }
  }
  return (
    <div className="add-friend-form">
      <div className="add-friend-form__row">
        <input className="add-friend-form__input" type="text" placeholder="Enter a username…" value={value} onChange={e => { setValue(e.target.value); setError(null); setSuccess(false); }} onKeyDown={e => e.key === "Enter" && submit()} disabled={loading} />
        <button className="add-friend-form__btn" onClick={submit} disabled={loading || !value.trim()}>{loading ? "Sending…" : "Send request"}</button>
      </div>
      {error && <p className="add-friend-form__msg add-friend-form__msg--error">{error}</p>}
      {success && <p className="add-friend-form__msg add-friend-form__msg--ok">Request sent!</p>}
    </div>
  );
}

export default function Profile() {
  const { profile, friends, xpLogs, goal, analytics, advancedAnalytics, recommendation, progress, loading, error, respondingFor, fetchAll, respondToFriend, updateGoal, recoverStreak } = useProfileStore();
  const [goalXp, setGoalXp] = useState(50);
  const [goalLessons, setGoalLessons] = useState(1);
  useEffect(() => { fetchAll(); }, [fetchAll]);
  useEffect(() => { if (goal) { setGoalXp(goal.xp_goal); setGoalLessons(goal.lessons_goal); } }, [goal]);
  const acceptedCount = useMemo(() => friends.filter(f => f.status === "ACCEPTED").length, [friends]);
  const pendingCount = useMemo(() => friends.filter(f => f.status === "PENDING").length, [friends]);

  if (loading) return <div className="page"><div className="page__container"><div className="page__header"><p className="page__eyebrow">Account</p><h1 className="page__title">Profile</h1></div><div className="page__empty" style={{ marginTop: 24 }}>Loading…</div></div></div>;
  if (error || !profile) return <div className="page"><div className="page__container"><div className="page__header"><p className="page__eyebrow">Account</p><h1 className="page__title">Profile</h1></div><div className="page__empty" style={{ marginTop: 24, borderColor: "rgba(192,57,43,0.3)", color: "#c0392b" }}>{error ?? "Could not load profile."}</div></div></div>;

  return (
    <div className="page">
      <div className="page__container">
        <div className="page__header"><p className="page__eyebrow">Account</p><h1 className="page__title">Profile</h1></div>
        <div className="page__section"><div className="page__card"><ProfileHero username={profile.username} xp={profile.total_xp} level={profile.level} /></div></div>
        <div className="page__section">
          <p className="page__section-title">Activity</p>
          <div className="page__grid page__grid--4">
            <div className="page__stat"><span className="page__stat-label">Total XP</span><span className="page__stat-value">{profile.total_xp}</span><span className="page__stat-sub">all time</span></div>
            <div className="page__stat"><span className="page__stat-label">Current streak</span><span className="page__stat-value">{profile.current_streak}</span><span className="page__stat-sub">freezes {profile.streak_freezes}</span></div>
            <div className="page__stat"><span className="page__stat-label">Level progress</span><span className="page__stat-value">{profile.xp_into_level}/{profile.xp_for_next_level}</span><span className="page__stat-sub">Level {profile.level}</span></div>
            <div className="page__stat"><span className="page__stat-label">Friends</span><span className="page__stat-value">{acceptedCount}</span><span className="page__stat-sub">{pendingCount} pending</span></div>
          </div>
        </div>
        <div className="page__section">
          <p className="page__section-title">Daily goal</p>
          <div className="page__card">
            <div className="page__grid page__grid--4">
              <div className="page__stat"><span className="page__stat-label">XP today</span><span className="page__stat-value">{goal?.xp_today ?? 0}</span><span className="page__stat-sub">goal {goal?.xp_goal ?? 50}</span></div>
              <div className="page__stat"><span className="page__stat-label">Lessons today</span><span className="page__stat-value">{goal?.lessons_today ?? 0}</span><span className="page__stat-sub">goal {goal?.lessons_goal ?? 1}</span></div>
              <div className="page__stat"><span className="page__stat-label">Status</span><span className="page__stat-value">{goal?.completed ? "Done" : "Open"}</span><span className="page__stat-sub">today</span></div>
              <div className="page__stat"><span className="page__stat-label">Recoveries</span><span className="page__stat-value">{profile.recoveries_used}</span><span className="page__stat-sub">used</span></div>
            </div>
            <div className="add-friend-form__row" style={{ marginTop: 16 }}>
              <input className="add-friend-form__input" type="number" value={goalXp} onChange={e => setGoalXp(Number(e.target.value || 0))} />
              <input className="add-friend-form__input" type="number" value={goalLessons} onChange={e => setGoalLessons(Number(e.target.value || 0))} />
              <button className="add-friend-form__btn" onClick={() => updateGoal(goalXp, goalLessons)}>Save goal</button>
              <button className="challenge-btn challenge-btn--ghost" onClick={() => recoverStreak()}>Recover streak</button>
            </div>
          </div>
        </div>
        <div className="page__section">
          <p className="page__section-title">Analytics</p>
          <div className="page__grid page__grid--4">
            <div className="page__stat"><span className="page__stat-label">Lessons passed</span><span className="page__stat-value">{analytics?.completed_lessons ?? 0}</span><span className="page__stat-sub">completed</span></div>
            <div className="page__stat"><span className="page__stat-label">Challenges done</span><span className="page__stat-value">{analytics?.completed_challenges ?? 0}</span><span className="page__stat-sub">completed</span></div>
            <div className="page__stat"><span className="page__stat-label">Avg lesson time</span><span className="page__stat-value">{fmtSec(analytics?.avg_lesson_seconds ?? 0)}</span><span className="page__stat-sub">per lesson</span></div>
            <div className="page__stat"><span className="page__stat-label">Active days</span><span className="page__stat-value">{analytics?.active_days_last_30 ?? 0}</span><span className="page__stat-sub">last 30 days</span></div>
          </div>
        </div>
        <div className="page__section">
          <p className="page__section-title">Recommended next action</p>
          <div className="page__card">
            <strong>{recommendation?.recommended_activity ?? "learn"}</strong>
            <p style={{ marginTop: 8 }}>{recommendation?.reason ?? "Continue with the next lesson."}</p>
          </div>
        </div>
        <div className="page__section">
          <p className="page__section-title">Mastery</p>
          <div className="page__card">
            {advancedAnalytics?.mastery?.length ? (
              <ul className="xp-feed">
                {advancedAnalytics.mastery.slice(0, 8).map((m: any, idx: number) => (
                  <li key={idx} className="xp-feed__item">
                    <span className="xp-feed__reason">{m.language} / {m.topic}</span>
                    <span className="xp-feed__xp">{Math.round((m.mastery ?? 0) * 100)}%</span>
                    <span className="xp-feed__time">{m.current_difficulty}</span>
                  </li>
                ))}
              </ul>
            ) : <div className="page__empty">No mastery data yet.</div>}
          </div>
        </div>
        <div className="page__section">
          <p className="page__section-title">Lesson progression</p>
          <div className="page__card"><div className="page__grid page__grid--4">{Object.entries(progress).filter(([language]) => !!language).map(([language, nextLesson]) => <div key={language} className="page__stat"><span className="page__stat-label">{language}</span><span className="page__stat-value">{nextLesson}</span><span className="page__stat-sub">next lesson</span></div>)}</div></div>
        </div>
        <div className="page__section">
          <p className="page__section-title">XP breakdown</p>
          <div className="page__card"><ul className="xp-feed">{profile.xp_breakdown.map((item, idx) => <li key={idx} className="xp-feed__item"><span className="xp-feed__reason">{sourceLabel(item.source_type)}</span><span className="xp-feed__xp">{item.xp} XP</span><span className="xp-feed__time">source</span></li>)}</ul></div>
        </div>
        <div className="page__section"><p className="page__section-title">Recent XP</p><div className="page__card" style={{ padding: xpLogs.length ? "0" : undefined }}><XPFeed logs={xpLogs} /></div></div>
        <div className="page__section"><p className="page__section-title">Friends</p><FriendList friends={friends} onAccept={u => respondToFriend(u, true)} onDecline={u => respondToFriend(u, false)} respondingFor={respondingFor} /></div>
        <div className="page__section"><p className="page__section-title">Add a friend</p><div className="page__card"><AddFriendForm onSent={fetchAll} /></div></div>
      </div>
    </div>
  );
}
