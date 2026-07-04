// stores/authStore.ts
// Owns the JWT token. Persists to localStorage via the `persist` middleware
// (replaces the manual localStorage.setItem calls in Login.tsx).
// Any component that needs to know "is the user logged in?" can subscribe here.

import {create} from "zustand";
import {persist} from "zustand/middleware";
import {OpenAPI} from "@/api/core/OpenAPI";

interface AuthState {
    token: string | null;

    /** Called after a successful login or register. */
    setToken: (token: string) => void;

    /** Clears the token everywhere (store + OpenAPI client + persisted storage). */
    logout: () => void;
}

export const useAuthStore = create<AuthState>()(
    persist(
        (set) => ({
            token: null,

            setToken: (token) => {
                OpenAPI.TOKEN = token;
                set({token});
            },

            logout: () => {
                OpenAPI.TOKEN = undefined as any;
                set({token: null});
            },
        }),
        {
            name: "ln_auth", // key in localStorage (was "ln_token")
            // Re-hydrate the OpenAPI client whenever the store is reloaded from storage
            onRehydrateStorage: () => (state) => {
                if (state?.token) OpenAPI.TOKEN = state.token;
            },
        }
    )
);
