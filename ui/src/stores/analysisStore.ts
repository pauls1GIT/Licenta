// stores/analysisStore.ts
// Owns the last successful sentence analysis result.
// Keeping it here means the visualisation is still visible if the user
// briefly switches to another page and comes back — no need to re-analyse.

import { create } from "zustand";

export type AnalysisToken = {
    id:     number;
    word:   string;
    lemma?: string;
    tr:     string;
    pos:    string;
    col:    string;
};

export type AnalysisPhrase = {
    id:    string;
    label: string;
    tids:  number[];
    level: number;
};

export type SentenceData = {
    sentence:     string;
    romanization: string;
    tokens:       AnalysisToken[];
    phrases:      AnalysisPhrase[];
};

//  Store

interface AnalysisState {
    data: SentenceData | null;

    setData:   (data: SentenceData) => void;
    clearData: () => void;
}

export const useAnalysisStore = create<AnalysisState>()((set) => ({
    data: null,

    setData:   (data) => set({ data }),
    clearData: ()     => set({ data: null }),
}));
