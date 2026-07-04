import { useState, useEffect } from "react";
import {PracticeService, SystemService} from "@/api";

//  Types

interface LeaderboardEntry {
    user_id: number;
    username: string;
    xp: number;
}

interface LeaderboardResponse {
    range_days: number;
    results: LeaderboardEntry[];
}

//  Helpers

function initials(name: string) {
    return name
        .split("_")
        .map(w => w[0]?.toUpperCase() ?? "")
        .slice(0, 2)
        .join("");
}

function medalLabel(rank: number) {
    if (rank === 1) return "🥇";
    if (rank === 2) return "🥈";
    if (rank === 3) return "🥉";
    return null;
}

//  Podium (top 3)

function Podium({ entries }: { entries: LeaderboardEntry[] }) {
    // Reorder for visual podium: 2nd · 1st · 3rd
    const order = [1, 0, 2].map(i => entries[i]).filter(Boolean);

    return (
        <div className="lb-podium">
            {order.map((entry) => {
                const rank = entries.indexOf(entry) + 1;
                return (
                    <div
                        key={entry.user_id}
                        className={`lb-podium__place lb-podium__place--${rank}`}
                    >
                        <div className={`lb-podium__avatar lb-podium__avatar--${rank}`}>
                            {initials(entry.username)}
                        </div>
                        <p className="lb-podium__name">{entry.username}</p>
                        <p className="lb-podium__xp">{entry.xp.toLocaleString()} XP</p>
                        <div className={`lb-podium__block lb-podium__block--${rank}`}>
                            <span className="lb-podium__medal">{medalLabel(rank)}</span>
                        </div>
                    </div>
                );
            })}
        </div>
    );
}

//  Rest of the list (rank 4+)

function RankList({ entries }: { entries: LeaderboardEntry[] }) {
    if (entries.length === 0) return null;
    return (
        <ul className="lb-list">
            {entries.map((entry, i) => {
                const rank = i + 4;
                return (
                    <li key={entry.user_id} className="lb-list__item">
                        <span className="lb-list__rank">#{rank}</span>
                        <div className="lb-list__avatar">{initials(entry.username)}</div>
                        <span className="lb-list__name">{entry.username}</span>
                        <span className="lb-list__xp">{entry.xp.toLocaleString()} XP</span>
                    </li>
                );
            })}
        </ul>
    );
}

//  Main export

export default function Leaderboard() {
    const [data, setData]       = useState<LeaderboardResponse | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError]     = useState<string | null>(null);

    useEffect(() => {
        PracticeService.leaderboardApiLeaderboardGet()
            .then((res: any) => setData(res as LeaderboardResponse))
            .catch((e: any) => setError(e?.message ?? "Failed to load leaderboard."))
            .finally(() => setLoading(false));
    }, []);

    //  Loading

    if (loading) {
        return (
            <div className="page">
                <div className="page__container">
                    <div className="page__header">
                        <p className="page__eyebrow">Rankings</p>
                        <h1 className="page__title">Leaderboard</h1>
                    </div>
                    <div className="page__section">
                        <div className="page__card">
                            <p className="page__empty">Loading leaderboard…</p>
                        </div>
                    </div>
                </div>
            </div>
        );
    }

    //  Error

    if (error || !data) {
        return (
            <div className="page">
                <div className="page__container">
                    <div className="page__header">
                        <p className="page__eyebrow">Rankings</p>
                        <h1 className="page__title">Leaderboard</h1>
                    </div>
                    <div className="page__section">
                        <div className="page__card">
                            <p className="page__empty">{error ?? "Something went wrong."}</p>
                        </div>
                    </div>
                </div>
            </div>
        );
    }

    //  Empty

    if (data.results.length === 0) {
        return (
            <div className="page">
                <div className="page__container">
                    <div className="page__header">
                        <p className="page__eyebrow">Rankings</p>
                        <h1 className="page__title">Leaderboard</h1>
                    </div>
                    <div className="page__section">
                        <div className="page__card">
                            <p className="page__empty">No activity in the last {data.range_days} days yet.</p>
                        </div>
                    </div>
                </div>
            </div>
        );
    }

    const top3 = data.results.slice(0, 3);
    const rest = data.results.slice(3);

    return (
        <div className="page">
            <div className="page__container">

                {/*  Header  */}
                <div className="page__header">
                    <p className="page__eyebrow">Rankings</p>
                    <h1 className="page__title">Leaderboard</h1>
                    <p className="page__subtitle">
                        Top learners by XP earned in the last{" "}
                        <span className="lb-header__range">{data.range_days} days</span>.
                    </p>
                </div>

                {/*  Podium  */}
                {top3.length > 0 && (
                    <div className="page__section">
                        <Podium entries={top3} />
                    </div>
                )}

                {/*  Rest of the list  */}
                {rest.length > 0 && (
                    <div className="page__section">
                        <p className="page__section-title">Rankings</p>
                        <div className="page__card" style={{ padding: 0 }}>
                            <RankList entries={rest} />
                        </div>
                    </div>
                )}

            </div>
        </div>
    );
}