// stores/learningPlanStore.ts
import { create } from "zustand";
import { OpenAPI } from "@/api/core/OpenAPI";

export type ModuleStatus = "LOCKED" | "AVAILABLE" | "IN_PROGRESS" | "COMPLETED";

export interface CriterionStatus {
  id: string;
  description: string;
  weight: number;
  passed: boolean;
  attempts: number;
  correct_count?: number;  // correct answers this attempt
  required?: number;       // min_correct_exercises threshold
}

export interface ModuleNode {
  id: string;
  title: string;
  subject: string;
  level: string;
  language: string;
  schema_version: number;
  prerequisites: string[];
  status: ModuleStatus;
  criteria: CriterionStatus[];
  active_attempt_id?: string | null;
}

export interface PlanData {
  language: string;
  modules: ModuleNode[];
}

export interface ExerciseData {
  criterion_id: string;
  type: "MCQ" | "FILL_BLANK" | "TRANSLATE" | "TRUE_FALSE";
  prompt: string;
  options: string[] | null;
  hint: string | null;
  raw?: string; // fallback if unparseable
}

export interface SessionData {
  attempt_id: string;
  module_id: string;
  module_title: string;
  language: string;
  mode: "LEARN" | "REVISION";
  status: string;
  criteria: CriterionStatus[];
  exercise: ExerciseData;
  targeted_criterion_id: string | null;
}

export interface SubmitResult {
  attempt_id: string;
  criterion_id: string;
  correct: boolean;        // was THIS answer correct?
  passed: boolean;         // has the criterion threshold been reached?
  feedback: string;
  correct_example: string | null;
  criterion_attempts: number;
  correct_count: number;   // correct answers so far for this criterion
  required: number;        // threshold needed to pass
  module_completed: boolean;
  xp_awarded: number;
}

// -- helpers ------------------------------------------------------------------

function headers() {
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${OpenAPI.TOKEN}`,
  };
}

async function apiFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, { headers: headers(), ...init });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const d = await res.json();
      detail = d.detail ?? detail;
    } catch { /* ignore */ }
    throw new Error(detail);
  }
  return res.json();
}

// -- store ----------------------------------------------------------------------

interface LearningPlanState {
  // Plan
  language: string;
  plan: PlanData | null;
  planLoading: boolean;
  planError: string | null;

  // Active session
  attemptId: string | null;
  activeModuleId: string | null;
  session: SessionData | null;
  sessionLoading: boolean;

  // Last submit result
  lastResult: SubmitResult | null;
  submitting: boolean;

  // Actions
  setLanguage: (lang: string) => void;
  fetchPlan: (lang: string) => Promise<void>;
  startModule: (moduleId: string, lang: string, mode?: "LEARN" | "REVISION") => Promise<string>;
  continueModule: (moduleId: string, attemptId: string) => void;
  fetchSession: (attemptId: string, criterionId?: string) => Promise<void>;
  submitAnswer: (criterionId: string, answer: string, responseTimeMs?: number) => Promise<SubmitResult>;
  refreshPlan: () => Promise<void>;
  exitSession: () => void;
}

export const useLearningPlanStore = create<LearningPlanState>((set, get) => ({
  language: "",
  plan: null,
  planLoading: false,
  planError: null,

  attemptId: null,
  activeModuleId: null,
  session: null,
  sessionLoading: false,
  lastResult: null,
  submitting: false,

  setLanguage: (lang) => set({ language: lang }),

  fetchPlan: async (lang) => {
    set({ planLoading: true, planError: null });
    try {
      const plan = await apiFetch<PlanData>(`/api/learning-plan/${encodeURIComponent(lang)}`);
      set({ plan, planLoading: false });
    } catch (e: unknown) {
      set({ planError: e instanceof Error ? e.message : "Failed to fetch plan", planLoading: false });
    }
  },

  startModule: async (moduleId, lang, mode = "LEARN") => {
    const res = await apiFetch<{ attempt_id: string }>("/api/learning-plan/start", {
      method: "POST",
      body: JSON.stringify({ module_id: moduleId, language: lang, mode }),
    });
    set({
      attemptId: res.attempt_id,
      activeModuleId: moduleId,
      lastResult: null,
      session: null,
    });
    return res.attempt_id;
  },

  continueModule: (moduleId, attemptId) => {
    set({
      attemptId,
      activeModuleId: moduleId,
      lastResult: null,
      session: null,
    });
  },

  fetchSession: async (attemptId, criterionId) => {
    // Avoid redundant concurrent fetches
    if (get().sessionLoading) return;

    set({ sessionLoading: true, lastResult: null });
    try {
      const url = criterionId
        ? `/api/learning-plan/session/${encodeURIComponent(attemptId)}?criterion_id=${encodeURIComponent(criterionId)}`
        : `/api/learning-plan/session/${encodeURIComponent(attemptId)}`;
      const session = await apiFetch<SessionData>(url);
      set({ session, sessionLoading: false });
    } catch (e: unknown) {
      set({ sessionLoading: false });
      throw e;
    }
  },

  submitAnswer: async (criterionId, answer, responseTimeMs) => {
    const { attemptId } = get();
    if (!attemptId) throw new Error("No active attempt");
    set({ submitting: true });
    try {
      const result = await apiFetch<SubmitResult>(
        `/api/learning-plan/session/${encodeURIComponent(attemptId)}/submit`,
        {
          method: "POST",
          body: JSON.stringify({ criterion_id: criterionId, user_answer: answer, response_time_ms: responseTimeMs }),
        }
      );
      set({ lastResult: result, submitting: false });
      return result;
    } catch (e) {
      set({ submitting: false });
      throw e;
    }
  },

  refreshPlan: async () => {
    const { language } = get();
    if (language) await get().fetchPlan(language);
  },

  exitSession: () =>
    set({ attemptId: null, activeModuleId: null, session: null, lastResult: null }),
}));

