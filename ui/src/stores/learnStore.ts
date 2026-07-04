// stores/learnStore.ts
// Owns the active lesson so it survives if the user briefly navigates away
// and comes back (instead of losing all progress on every page switch).

import {create} from "zustand";

interface VocabItem {
    term: string;
    meaning_en: string;
    notes: string | null;
}

interface PatternItem {
    pattern: string;
    meaning_en: string;
    example: string;
}

interface Explanations {
    grammar_notes: string[];
    vocabulary: VocabItem[];
    patterns: PatternItem[];
}

type QType = "MCQ" | "TRUE_FALSE" | "FREE_TEXT";

interface Question {
    type: QType;
    question: string;
    options: string[] | null;
    answer: string | boolean;
    explanation: string;
}

export interface LearnData {
    language: string;
    category: "GENERAL_NOTIONS" | "REAL_SCENARIOS";
    scenario: string | null;
    text_target: string;
    translation_en: string;
    explanations: Explanations;
    questions: Question[];
}

//  Store

interface LearnState {
    lessonId: string | null;
    data: LearnData | null;

    setLesson: (id: string, data: LearnData) => void;
    resetLesson: () => void;
}

export const useLearnStore = create<LearnState>()((set) => ({
    lessonId: null,
    data: null,

    setLesson: (id, data) => set({lessonId: id, data}),
    resetLesson: () => set({lessonId: null, data: null}),
}));
