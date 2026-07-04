
import { create } from "zustand";
import { ProfileService } from "@/api/services/ProfileService";
import { AnalyticsService } from "@/api/services/AnalyticsService";
import { LearningService } from "@/api/services/LearningService";

export interface ApiProfile {
  id: number;
  username: string;
  total_xp: number;
  friends: string[];
  current_streak: number;
  streak_freezes: number;
  used_freezes: number;
  recoveries_used: number;
  level: number;
  xp_into_level: number;
  xp_for_next_level: number;
  xp_breakdown: { source_type: string; xp: number }[];
}

export interface Friend {
  id: number;
  username: string;
  status: "ACCEPTED" | "PENDING";
}

export interface XPLogEntry {
  id: number;
  source_type: string;
  source_id: string | null;
  base_xp: number;
  bonus_xp: number;
  multiplier: number;
  final_xp: number;
  streak_day: number;
  metadata_json: string;
  created_at: string;
}

export interface DailyGoalData {
  xp_goal: number;
  lessons_goal: number;
  xp_today: number;
  lessons_today: number;
  completed: boolean;
}

export interface AnalyticsData {
  completed_lessons: number;
  completed_challenges: number;
  avg_lesson_seconds: number;
  avg_challenge_seconds: number;
  active_days_last_30: number;
}

interface ProfileState {
  profile: ApiProfile | null;
  friends: Friend[];
  xpLogs: XPLogEntry[];
  goal: DailyGoalData | null;
  analytics: AnalyticsData | null;
  progress: Record<string, number>;
  advancedAnalytics: any | null;
  recommendation: any | null;
  loading: boolean;
  error: string | null;
  respondingFor: string | null;
  fetchAll: () => Promise<void>;
  respondToFriend: (username: string, accept: boolean) => Promise<void>;
  updateGoal: (xpGoal: number, lessonsGoal: number) => Promise<void>;
  recoverStreak: () => Promise<void>;
  reset: () => void;
}

export const useProfileStore = create<ProfileState>()((set, get) => ({
  profile: null,
  friends: [],
  xpLogs: [],
  goal: null,
  analytics: null,
  progress: {},
  advancedAnalytics: null,
  recommendation: null,
  loading: false,
  error: null,
  respondingFor: null,

  fetchAll: async () => {
    set({ loading: true, error: null });
    try {
      const [me, requestsRes, logsResponse, goal, analytics, progressRes, advancedAnalytics, recommendation] = await Promise.all([
        ProfileService.profileMeApiProfileMeGet() as unknown as Promise<ApiProfile>,
        ProfileService.incomingFriendRequestsApiProfileMeFriendsRequestsGet(),
        ProfileService.xpLogsApiProfileMeXpLogsGet(),
        ProfileService.goalApiGoalGet(),
        AnalyticsService.analyticsSummaryApiAnalyticsSummaryGet(),
        LearningService.progressMeApiProgressMeGet(),
        AnalyticsService.analyticsAdvancedApiAnalyticsAdvancedGet(),
        AnalyticsService.analyticsRecommendationApiAnalyticsRecommendationGet(),
      ]);

      const accepted: Friend[] = me.friends.map((username, i) => ({ id: i + 1, username, status: "ACCEPTED" }));
      const incoming: string[] = (requestsRes as any)?.incoming ?? [];
      const pending: Friend[] = incoming.map((username, i) => ({ id: 1000 + i, username, status: "PENDING" }));
      const progress: Record<string, number> = {};
      for (const item of progressRes.languages) progress[item.language] = item.next_lesson_order;

      set({
        profile: me,
        friends: [...accepted, ...pending],
        xpLogs: (logsResponse as any).logs ?? [],
        goal,
        analytics,
        progress,
        advancedAnalytics,
        recommendation,
        loading: false,
      });
    } catch (err: any) {
      set({ error: err?.detail ?? err?.body?.detail ?? err?.message ?? "Failed to load profile.", loading: false });
    }
  },

  respondToFriend: async (username, accept) => {
    set({ respondingFor: username });
    try {
      await ProfileService.respondFriendRequestApiProfileMeFriendsRespondPost({ username, accept });
      await get().fetchAll();
    } finally {
      set({ respondingFor: null });
    }
  },

  updateGoal: async (xpGoal, lessonsGoal) => {
    await ProfileService.updateGoalApiGoalPut({ xp_goal: xpGoal, lessons_goal: lessonsGoal });
    await get().fetchAll();
  },

  recoverStreak: async () => {
    await ProfileService.recoverStreakApiStreakRecoverPost();
    await get().fetchAll();
  },

  reset: () => set({ profile: null, friends: [], xpLogs: [], goal: null, analytics: null, progress: {}, advancedAnalytics: null, recommendation: null, error: null, loading: false }),
}));
