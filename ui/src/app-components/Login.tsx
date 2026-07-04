import { useState } from "react";
import { SystemService } from "@/api/services/SystemService";
import { useAuthStore } from "@/stores/authStore";
import {AuthService} from "@/api";

type Tab = "login" | "register";

export default function Login() {
    const setToken = useAuthStore((s) => s.setToken);

    const [tab,      setTab]      = useState<Tab>("login");
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [loading,  setLoading]  = useState(false);
    const [error,    setError]    = useState<string | null>(null);

    async function handleSubmit() {
        if (!username.trim() || !password.trim()) {
            setError("Please fill in all fields.");
            return;
        }
        setLoading(true);
        setError(null);
        try {
            const res =
                tab === "login"
                    ? await AuthService.loginApiAuthLoginPost({
                          username: username.trim(),
                          password: password.trim(),
                      })
                    : await AuthService.registerApiAuthRegisterPost({
                          username: username.trim(),
                          password: password.trim(),
                      });

            // Persist token + attach it to every future OpenAPI request
            setToken(res.access_token);
        } catch (err: any) {
            const detail = err?.body?.detail ?? err?.message ?? "Something went wrong.";
            setError(typeof detail === "string" ? detail : JSON.stringify(detail));
        } finally {
            setLoading(false);
        }
    }

    function handleKey(e: React.KeyboardEvent) {
        if (e.key === "Enter") handleSubmit();
    }

    return (
        <div className="auth-screen">
            {/* Decorative background tiles */}
            <div className="auth-screen__bg" aria-hidden />

            <div className="auth-card">
                {/* Brand mark */}
                <div className="auth-card__brand">
                    <span className="auth-card__brand-icon">L</span>
                    <span className="auth-card__brand-name">Lingua Nostra</span>
                </div>

                <p className="auth-card__tagline">
                    Learn Dutch &amp; Romanian with AI-powered lessons.
                </p>

                {/* Tab switcher */}
                <div className="auth-tabs">
                    <button
                        className={`auth-tabs__tab ${tab === "login" ? "auth-tabs__tab--active" : ""}`}
                        onClick={() => { setTab("login"); setError(null); }}
                    >
                        Sign in
                    </button>
                    <button
                        className={`auth-tabs__tab ${tab === "register" ? "auth-tabs__tab--active" : ""}`}
                        onClick={() => { setTab("register"); setError(null); }}
                    >
                        Create account
                    </button>
                </div>

                {/* Form */}
                <div className="auth-form">
                    <div className="auth-form__field">
                        <label className="auth-form__label" htmlFor="auth-username">
                            Username
                        </label>
                        <input
                            id="auth-username"
                            className="auth-form__input"
                            type="text"
                            autoComplete="username"
                            placeholder="username"
                            value={username}
                            onChange={e => setUsername(e.target.value)}
                            onKeyDown={handleKey}
                            disabled={loading}
                        />
                    </div>

                    <div className="auth-form__field">
                        <label className="auth-form__label" htmlFor="auth-password">
                            Password
                        </label>
                        <input
                            id="auth-password"
                            className="auth-form__input"
                            type="password"
                            autoComplete={tab === "login" ? "current-password" : "new-password"}
                            placeholder="••••••••"
                            value={password}
                            onChange={e => setPassword(e.target.value)}
                            onKeyDown={handleKey}
                            disabled={loading}
                        />
                    </div>

                    {error && (
                        <div className="auth-form__error" role="alert">
                            {error}
                        </div>
                    )}

                    <button
                        className="auth-form__submit"
                        onClick={handleSubmit}
                        disabled={loading}
                    >
                        {loading
                            ? "Please wait…"
                            : tab === "login"
                                ? "Sign in"
                                : "Create account"}
                    </button>
                </div>

                <p className="auth-card__footer">
                    {tab === "login" ? "New here? " : "Already have an account? "}
                    <button
                        className="auth-card__footer-link"
                        onClick={() => { setTab(tab === "login" ? "register" : "login"); setError(null); }}
                    >
                        {tab === "login" ? "Create an account" : "Sign in instead"}
                    </button>
                </p>
            </div>
        </div>
    );
}
