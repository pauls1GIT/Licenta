// App.tsx  (example — adapt to match your actual entry point)
//
// With the stores in place, App.tsx becomes trivially thin:
//   - Auth gate: read token from useAuthStore
//   - Page routing: read currentPage from useAppStore
//   - No prop drilling whatsoever

import { useAuthStore } from "@/stores/authStore";
import { useAppStore }  from "@/stores/appStore";

import Login       from "@/app-components/Login";
import Layout      from "@/app-components/Layout";
import SentenceAnalyzer from "@/app-components/sentence-analyzer/SentenceAnalyzer";
import Learn       from "@/app-components/Learn";
import LearningPlan from "@/app-components/learning-plan/LearningPlan";
import Challenge   from "@/app-components/Challenge";
import Leaderboard from "@/app-components/Leaderboard";
import Profile     from "@/app-components/Profile";
import Battle      from "@/app-components/battle/Battle";
import Speaking    from "@/app-components/Speaking";

export default function App() {
    const token       = useAuthStore((s) => s.token);
    const currentPage = useAppStore((s)  => s.currentPage);

    if (!token) return <Login />;

    return (
        <Layout>
            {currentPage === "sentence-analyzer" && <SentenceAnalyzer />}
            {currentPage === "learn"             && <Learn />}
            {currentPage === "learning-plan"     && <LearningPlan />}
            {currentPage === "challenge"         && <Challenge />}
            {currentPage === "battle"            && <Battle />}
            {currentPage === "speaking"          && <Speaking />}
            {currentPage === "leaderboard"       && <Leaderboard />}
            {currentPage === "profile"           && <Profile />}
        </Layout>
    );
}
