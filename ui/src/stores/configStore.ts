// stores/configStore.ts
import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import {SystemService} from "@/api";

interface Config {
    languages: string[];
    topics: string[];
    difficulties?: string[];
}

interface ConfigState {
    config: Config | null;
    selectedLanguage: string;
    selectedTopic: string;
    loading: boolean;

    fetchConfig: () => Promise<void>;
    setLanguage: (lang: string) => void;
    setTopic: (topic: string) => void;
}

const FALLBACK: Config = {
    languages: ["dutch", "romanian"],
    topics: ["grammar", "pronouns", "nouns"],
    difficulties: ["easy", "medium", "hard"],
};

export const useConfigStore = create<ConfigState>()(
    persist(
        (set, get) => ({
            config: null,
            selectedLanguage: "",
            selectedTopic: "",
            loading: false,

            fetchConfig: async () => {
                if (get().config) return;

                set({ loading: true });
                try {
                    const cfg = (await SystemService.getConfigApiConfigGet()) as Config;
                    set({
                        config: cfg,
                        selectedLanguage: get().selectedLanguage || (cfg.languages[0] ?? ""),
                        selectedTopic: get().selectedTopic || (cfg.topics[0] ?? ""),
                        loading: false,
                    });
                } catch {
                    set({
                        config: FALLBACK,
                        selectedLanguage: get().selectedLanguage || FALLBACK.languages[0],
                        selectedTopic: get().selectedTopic || FALLBACK.topics[0],
                        loading: false,
                    });
                }
            },

            setLanguage: (lang) => set({ selectedLanguage: lang }),
            setTopic: (topic) => set({ selectedTopic: topic }),
        }),
        {
            name: "config-store",
            storage: createJSONStorage(() => localStorage),
            partialize: (state) => ({
                selectedLanguage: state.selectedLanguage,
                selectedTopic: state.selectedTopic,
            }),
        }
    )
);