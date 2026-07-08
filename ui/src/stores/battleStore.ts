// stores/battleStore.ts
// Owns all battle state: lobby info, WebSocket connection, and live game state.
// The WebSocket instance lives outside Zustand (no reactive proxy needed).

import { create } from "zustand";
import { BattleService } from "@/api/services/BattleService";
import type { LobbyResponse, JoinLobbyResponse, CreateLobbyRequest } from "@/api";

//  WebSocket URL helper
function buildWsUrl(lobbyId: string, token: string): string {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const host = (import.meta.env.VITE_API_HOST as string | undefined) ?? "localhost:8000";
  return `${protocol}//${host}/api/battle/ws/${lobbyId}?token=${encodeURIComponent(token)}`;
}

//  Types
export type BattlePhase = "entry" | "lobby" | "game" | "gameover";

export interface QuestionData {
  index: number;
  total: number;
  type: "TRUE_FALSE" | "TRANSLATE";
  prompt: string;
  timeLimit: number;
}

export interface PlayerRoundScore {
  correct: boolean;
  points_this_round: number;
  total: number;
  answer_given: string;
}

export interface RoundResult {
  index: number;
  correctAnswer: string;
  scores: Record<string, PlayerRoundScore>; // keyed by username
  isLast: boolean;
}

export interface GameOverData {
  winner: string | null;
  scores: Record<string, number>;
  xpAwarded: Record<string, number>;
}

export interface LobbySnapshot {
  players: string[];
  host: string;
  maxPlayers: number;
  readyToStart: boolean;
}

//  WebSocket singleton (outside store so no proxy wrapping)
let _ws: WebSocket | null = null;
let _countdownTimer: ReturnType<typeof setInterval> | null = null;

//  Store
interface BattleState {
  phase: BattlePhase;
  lobby: LobbyResponse | JoinLobbyResponse | null;
  lobbySnapshot: LobbySnapshot | null;

  // Live game
  question: QuestionData | null;
  timeLeft: number;
  hasAnswered: boolean;
  roundResult: RoundResult | null;
  showingResult: boolean;

  // End
  gameOver: GameOverData | null;

  // Connection
  wsConnected: boolean;
  wsError: string | null;

  // Loading / errors
  loading: boolean;
  error: string | null;

  // Actions
  createLobby: (settings: CreateLobbyRequest) => Promise<void>;
  joinLobby: (code: string) => Promise<void>;
  connectWs: (lobbyId: string, token: string) => void;
  sendReady: () => void;
  sendAnswer: (index: number, answer: string) => void;
  reset: () => void;
}

const INITIAL: Omit<BattleState, "createLobby" | "joinLobby" | "connectWs" | "sendReady" | "sendAnswer" | "reset"> = {
  phase: "entry",
  lobby: null,
  lobbySnapshot: null,
  question: null,
  timeLeft: 0,
  hasAnswered: false,
  roundResult: null,
  showingResult: false,
  gameOver: null,
  wsConnected: false,
  wsError: null,
  loading: false,
  error: null,
};

export const useBattleStore = create<BattleState>()((set, get) => ({
  ...INITIAL,

  //  Create lobby
  createLobby: async (settings) => {
    set({ loading: true, error: null });
    try {
      const lobby = await BattleService.createLobbyApiBattleLobbyPost(settings);
      set({ lobby, phase: "lobby", loading: false });
    } catch (err: any) {
      set({ error: err?.body?.detail ?? "Failed to create lobby.", loading: false });
    }
  },

  //  Join lobby
  joinLobby: async (code) => {
    set({ loading: true, error: null });
    try {
      const lobby = await BattleService.joinLobbyApiBattleLobbyCodeJoinPost(code.trim().toUpperCase());
      set({ lobby, phase: "lobby", loading: false });
    } catch (err: any) {
      set({ error: err?.body?.detail ?? "Lobby not found or already started.", loading: false });
    }
  },

  //  WebSocket connection
  connectWs: (lobbyId, token) => {
    // Prevent duplicate connections
    if (_ws && _ws.readyState < 2) return;

    const url = buildWsUrl(lobbyId, token);
    _ws = new WebSocket(url);

    _ws.onopen = () => set({ wsConnected: true, wsError: null });

    _ws.onerror = () => set({ wsError: "Connection error. Please try again." });

    _ws.onclose = () => {
      set({ wsConnected: false });
      _stopCountdown();
    };

    _ws.onmessage = (ev) => {
      let msg: { event: string; data: any };
      try {
        msg = JSON.parse(ev.data);
      } catch {
        return;
      }
      _handleServerEvent(msg.event, msg.data, set, get);
    };
  },

  //  Send actions
  sendReady: () => {
    _wsSend({ action: "ready" });
  },

  sendAnswer: (index, answer) => {
    if (get().hasAnswered) return;
    set({ hasAnswered: true });
    _wsSend({ action: "answer", data: { index, answer } });
  },

  //  Reset
  reset: () => {
    _stopCountdown();
    if (_ws) {
      _ws.onclose = null; // prevent double-trigger
      _ws.close();
      _ws = null;
    }
    set({ ...INITIAL });
  },
}));

//  Helpers

function _wsSend(msg: object) {
  if (_ws && _ws.readyState === WebSocket.OPEN) {
    _ws.send(JSON.stringify(msg));
  }
}

function _stopCountdown() {
  if (_countdownTimer !== null) {
    clearInterval(_countdownTimer);
    _countdownTimer = null;
  }
}

function _startCountdown(seconds: number, set: any) {
  _stopCountdown();
  set({ timeLeft: seconds });
  _countdownTimer = setInterval(() => {
    const { timeLeft } = useBattleStore.getState();
    if (timeLeft <= 1) {
      _stopCountdown();
      set({ timeLeft: 0 });
    } else {
      set({ timeLeft: timeLeft - 1 });
    }
  }, 1000);
}

//  Server → Client event dispatcher
function _handleServerEvent(event: string, data: any, set: any, get: () => BattleState) {
  switch (event) {
    case "lobby_update":
      set({
        lobbySnapshot: {
          players: data.players ?? [],
          host: data.host ?? "",
          maxPlayers: data.max_players ?? 2,
          readyToStart: data.ready_to_start ?? false,
        },
      });
      break;

    case "game_starting":
      // Server is generating questions; show countdown
      set({ phase: "game", question: null, showingResult: false, roundResult: null });
      break;

    case "question": {
      _stopCountdown();

      const q = data.question ?? {};
      const timeLimit = Number(data.time_limit ?? 15);
      const questionType = String(q.type ?? "TRANSLATE").toUpperCase();

      set({
        question: {
          index: Number(q.index ?? 0),
          total: Number(q.total ?? 0),
          type:
              questionType === "TRUE_FALSE"
                  ? "TRUE_FALSE"
                  : "TRANSLATE",
          prompt: String(q.prompt ?? q.question ?? ""),
          timeLimit,
        },
        hasAnswered: false,
        roundResult: null,
        showingResult: false,
      });

      _startCountdown(timeLimit, set);
      break;
    }

    case "answer_ack":
      // Already set hasAnswered in sendAnswer; nothing extra needed
      break;

    case "round_result": {
      _stopCountdown();

      const rawResults = (data.results ?? {}) as Record<string, any>;
      const runningTotals = (data.scores ?? {}) as Record<string, number>;

      const scores = Object.fromEntries(
          Object.entries(rawResults).map(([username, result]) => [
            username,
            {
              correct: Boolean(result.correct),
              points_this_round: Number(result.points ?? 0),
              total: Number(
                  result.score ??
                  runningTotals[username] ??
                  0
              ),
              answer_given:
                  result.answer === null || result.answer === undefined
                      ? ""
                      : String(result.answer),
            },
          ])
      ) as Record<string, PlayerRoundScore>;

      const totalQuestions = get().question?.total ?? 0;

      set({
        showingResult: true,
        roundResult: {
          index: Number(data.index ?? 0),
          correctAnswer: String(data.correct_answer ?? ""),
          scores,
          isLast:
              data.is_last ??
              (
                  totalQuestions > 0 &&
                  Number(data.index ?? 0) + 1 >= totalQuestions
              ),
        },
      });

      break;
    }


    case "game_over":
      _stopCountdown();
      set({
        phase: "gameover",
        gameOver: {
          winner: data.winner ?? null,
          scores: data.scores ?? {},
          xpAwarded: data.xp_awarded ?? {},
        },
      });
      break;

    case "opponent_left":
      set({ wsError: `${data.username || "A player"} disconnected.` });
      break;

    case "error":
      set({ wsError: data.message ?? "An error occurred." });
      break;
  }
}
