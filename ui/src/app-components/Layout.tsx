import {useEffect, useState} from "react";
import { ScanText, User, ChevronRight, BookAIcon, Zap, Trophy, LogOut, Swords, Mic2, Map } from "lucide-react";
import { useAppStore, type Page } from "@/stores/appStore";
import { useAuthStore } from "@/stores/authStore";
import {useProfileStore} from "@/stores/profileStore.ts";

const NAV_ITEMS: {
    id:          Page;
    label:       string;
    icon:        React.ReactNode;
    description: string;
}[] = [
    {
        id:          "sentence-analyzer",
        label:       "Sentence Analyzer",
        icon:        <ScanText size={18} />,
        description: "Parse & visualise syntax",
    },
    {
        id:          "learn",
        label:       "Learn",
        icon:        <BookAIcon size={18} />,
        description: "Lessons & challenges",
    },
    {
        id:          "learning-plan",
        label:       "Learning Plan",
        icon:        <Map size={18} />,
        description: "Structured curriculum",
    },
    {
        id:          "challenge",
        label:       "Challenge",
        icon:        <Zap size={18} />,
        description: "Test your knowledge",
    },
    {
        id:          "battle",
        label:       "Battle",
        icon:        <Swords size={18} />,
        description: "Real-time quiz duels",
    },
    {
        id:          "speaking",
        label:       "Speaking",
        icon:        <Mic2 size={18} />,
        description: "Live audio practice",
    },
    {
        id:          "leaderboard",
        label:       "Leaderboard",
        icon:        <Trophy size={18} />,
        description: "Top learners by XP",
    },
    {
        id:          "profile",
        label:       "Profile",
        icon:        <User size={18} />,
        description: "Your learning progress",
    },
];

interface LayoutProps {
    children: React.ReactNode;
}

export default function Layout({ children }: LayoutProps) {
    const [expanded, setExpanded] = useState(false);

    const currentPage = useAppStore((s) => s.currentPage);
    const navigate    = useAppStore((s) => s.navigate);
    const logout      = useAuthStore((s) => s.logout);
    const profile       = useProfileStore((s) => s.profile);
    const fetchProfile       = useProfileStore((s) => s.fetchAll);

    useEffect(() => {
        fetchProfile();
    }, [fetchProfile]);

    return (
        <div className="app-layout">
            {/*  Left Sidebar  */}
            <aside
                className={`app-sidebar ${expanded ? "app-sidebar--expanded" : ""}`}
                onMouseEnter={() => setExpanded(true)}
                onMouseLeave={() => setExpanded(false)}
            >
                {/* Brand */}
                <div className="app-sidebar__brand">
                    <span className="app-sidebar__brand-icon">L</span>
                    <span className="app-sidebar__brand-name">Lingua Nostra</span>
                </div>

                {/* Nav */}
                <nav className="app-sidebar__nav">
                    <span className="app-sidebar__section-label">Pages</span>
                    {NAV_ITEMS.map((item) => {
                        const isActive = currentPage === item.id;
                        return (
                            <button
                                key={item.id}
                                className={`app-sidebar__nav-item ${isActive ? "app-sidebar__nav-item--active" : ""}`}
                                onClick={() => navigate(item.id)}
                                title={item.label}
                            >
                                <span className="app-sidebar__nav-icon">{item.icon}</span>
                                <span className="app-sidebar__nav-text">
                                    <span className="app-sidebar__nav-label">{item.label}</span>
                                    <span className="app-sidebar__nav-desc">{item.description}</span>
                                </span>
                                {isActive && (
                                    <ChevronRight size={13} className="app-sidebar__nav-arrow" />
                                )}
                            </button>
                        );
                    })}
                </nav>

                {/* Footer */}
                <div className="app-sidebar__footer">
                    <button className="app-sidebar__nav-item" title="Sign out" onClick={logout}>
                        <span className="app-sidebar__nav-icon">
                            <LogOut size={18} />
                        </span>
                        <span className="app-sidebar__nav-text">
                            <span className="app-sidebar__nav-label">Sign out</span>
                            <span className="app-sidebar__nav-desc">Log out of account</span>
                        </span>
                    </button>
                </div>
            </aside>

            {/*  Right: Navbar + Content  */}
            <div className="app-content">
                <header className="app-navbar">
                    <div className="app-navbar__left">
                        <span className="app-navbar__breadcrumb">
                            {NAV_ITEMS.find((i) => i.id === currentPage)?.label}
                        </span>
                    </div>


                    <div className="app-navbar__right" onClick={() => navigate("profile")}>
                        {
                            profile && (
                                <span className="app-navbar__username">
                                    {profile.username}
                                </span>
                            )
                        }
                        <button
                            className="app-navbar__avatar"
                            aria-label="Profile"
                        >
                            <User size={14} />
                        </button>
                    </div>
                </header>

                <main className="app-main">{children}</main>
            </div>
        </div>
    );
}
