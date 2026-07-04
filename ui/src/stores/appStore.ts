// stores/appStore.ts
// Owns the current page. Replaces the `currentPage` useState + `onNavigate`
// prop that was threaded through App → Layout → every nav button.

import {create} from "zustand";

export type Page =
    | "sentence-analyzer"
    | "profile"
    | "learn"
    | "learning-plan"
    | "challenge"
    | "leaderboard"
    | "battle"
    | "speaking";

interface AppState {
    currentPage: Page;
    navigate: (page: Page) => void;
}

export const useAppStore = create<AppState>()((set) => ({
    currentPage: "sentence-analyzer",
    navigate: (page) => set({currentPage: page}),
}));
