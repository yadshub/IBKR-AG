import { create } from 'zustand';
import {
  AI_MODELS,
  DEFAULT_AI_MODEL,
  type AiInsightsResponse,
  type ChatMessage,
  type ConnectionStatus,
  type FxRatesResponse,
  type HistoryPoint,
  type NewsItem,
  type PortfolioData,
  type PortfolioEvaluationResponse,
  type ToastMessage,
} from '../types/portfolio';
import { FX_TO_CHF } from '../utils/format';

const STORAGE_KEYS = {
  aiInsights: 'ibkr_ai_insights_v1',
  evaluation: 'ibkr_ai_evaluation_v1',
  evalChat: 'ibkr_ai_eval_chat_v1',
  positionChat: 'ibkr_ai_position_chat_v1',
};

function loadJsonStorage<T>(key: string, fallback: T): T {
  if (typeof window === 'undefined') return fallback;
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function saveJsonStorage(key: string, value: unknown): void {
  if (typeof window === 'undefined') return;
  try {
    if (value === null || value === undefined) {
      localStorage.removeItem(key);
    } else {
      localStorage.setItem(key, JSON.stringify(value));
    }
  } catch {
    // Ignore storage quota or serialization errors
  }
}

const savedTheme = typeof window !== 'undefined' ? localStorage.getItem('theme') : null;
const initialTheme: 'light' | 'dark' = savedTheme === 'light' ? 'light' : 'dark';
const savedModel = typeof window !== 'undefined' ? localStorage.getItem('aiModel') : null;
const initialModel =
  savedModel && AI_MODELS.some((m) => m.value === savedModel) ? savedModel : DEFAULT_AI_MODEL;

interface PortfolioStoreState {
  themeMode: 'light' | 'dark';
  selectedAiModel: string;
  socketConnected: boolean;
  connectionStatus: ConnectionStatus;
  portfolioData: PortfolioData | null;
  history: HistoryPoint[];
  news: NewsItem[];
  newsLoading: boolean;
  lastUpdatedAt: string | null;
  fxRates: Record<string, number>;
  fxMeta: { source: string; is_live: boolean; updated_at: string } | null;

  aiInsights: AiInsightsResponse | null;
  aiLoading: boolean;

  evaluation: PortfolioEvaluationResponse | null;
  evaluationLoading: boolean;
  evalChatHistory: ChatMessage[];
  evalChatLoading: boolean;

  positionChatMap: Record<string, ChatMessage[]>;
  positionChatLoading: Record<string, boolean>;
  activePositionChatSymbol: string | null;

  pendingActionsCount: number;
  exportModalOpen: boolean;
  commandPaletteOpen: boolean;
  toasts: ToastMessage[];

  toggleTheme: () => void;
  setSelectedAiModel: (model: string) => void;
  setSocketConnected: (connected: boolean) => void;
  setConnectionStatus: (status: ConnectionStatus) => void;
  setPortfolioData: (data: PortfolioData) => void;
  setHistory: (points: HistoryPoint[]) => void;
  setNews: (items: NewsItem[]) => void;
  setNewsLoading: (loading: boolean) => void;
  setFxRates: (resp: FxRatesResponse) => void;

  setAiInsights: (data: AiInsightsResponse) => void;
  setAiLoading: (loading: boolean) => void;
  clearAiCache: () => void;

  setEvaluation: (data: PortfolioEvaluationResponse) => void;
  setEvaluationLoading: (loading: boolean) => void;
  appendEvalChat: (msg: ChatMessage) => void;
  clearEvalChat: () => void;
  setEvalChatLoading: (loading: boolean) => void;

  setActivePositionChatSymbol: (symbol: string | null) => void;
  appendPositionChat: (symbol: string, msg: ChatMessage) => void;
  clearPositionChat: (symbol: string) => void;
  setPositionChatLoading: (symbol: string, loading: boolean) => void;

  setPendingActionsCount: (count: number) => void;
  setExportModalOpen: (open: boolean) => void;
  setCommandPaletteOpen: (open: boolean) => void;
  showToast: (message: string, severity?: ToastMessage['severity']) => void;
  dismissToast: (id: string) => void;
}

export const usePortfolioStore = create<PortfolioStoreState>((set) => ({
  themeMode: initialTheme,
  selectedAiModel: initialModel,
  socketConnected: false,
  connectionStatus: { connected: false },
  portfolioData: null,
  history: [],
  news: [],
  newsLoading: false,
  lastUpdatedAt: null,
  fxRates: { ...FX_TO_CHF },
  fxMeta: null,

  aiInsights: loadJsonStorage<AiInsightsResponse | null>(STORAGE_KEYS.aiInsights, null),
  aiLoading: false,

  evaluation: loadJsonStorage<PortfolioEvaluationResponse | null>(STORAGE_KEYS.evaluation, null),
  evaluationLoading: false,
  evalChatHistory: loadJsonStorage<ChatMessage[]>(STORAGE_KEYS.evalChat, []),
  evalChatLoading: false,

  positionChatMap: loadJsonStorage<Record<string, ChatMessage[]>>(STORAGE_KEYS.positionChat, {}),
  positionChatLoading: {},
  activePositionChatSymbol: null,

  pendingActionsCount: 0,
  exportModalOpen: false,
  commandPaletteOpen: false,
  toasts: [],

  toggleTheme: () =>
    set((state) => {
      const next = state.themeMode === 'dark' ? 'light' : 'dark';
      localStorage.setItem('theme', next);
      return { themeMode: next };
    }),

  setSelectedAiModel: (model) => {
    localStorage.setItem('aiModel', model);
    set({ selectedAiModel: model });
  },

  setSocketConnected: (connected) => set({ socketConnected: connected }),

  setConnectionStatus: (status) => set({ connectionStatus: status }),

  setPortfolioData: (data) =>
    set({
      portfolioData: data,
      lastUpdatedAt: new Date().toLocaleTimeString('de-CH'),
    }),

  setHistory: (points) => set({ history: points }),
  setNews: (items) => set({ news: items, newsLoading: false }),
  setNewsLoading: (loading) => set({ newsLoading: loading }),
  setFxRates: (resp) =>
    set({
      fxRates: resp.rates,
      fxMeta: { source: resp.source, is_live: resp.is_live, updated_at: resp.updated_at },
    }),

  setAiInsights: (data) => {
    saveJsonStorage(STORAGE_KEYS.aiInsights, data);
    set({ aiInsights: data, aiLoading: false });
  },
  setAiLoading: (loading) => set({ aiLoading: loading }),

  setEvaluation: (data) => {
    saveJsonStorage(STORAGE_KEYS.evaluation, data);
    set({ evaluation: data, evaluationLoading: false });
  },
  setEvaluationLoading: (loading) => set({ evaluationLoading: loading }),
  appendEvalChat: (msg) =>
    set((s) => {
      const next = [...s.evalChatHistory, msg];
      saveJsonStorage(STORAGE_KEYS.evalChat, next);
      return { evalChatHistory: next };
    }),
  clearEvalChat: () => {
    saveJsonStorage(STORAGE_KEYS.evalChat, []);
    set({ evalChatHistory: [] });
  },
  setEvalChatLoading: (loading) => set({ evalChatLoading: loading }),

  setActivePositionChatSymbol: (symbol) => set({ activePositionChatSymbol: symbol }),
  appendPositionChat: (symbol, msg) =>
    set((s) => {
      const next = {
        ...s.positionChatMap,
        [symbol]: [...(s.positionChatMap[symbol] ?? []), msg],
      };
      saveJsonStorage(STORAGE_KEYS.positionChat, next);
      return { positionChatMap: next };
    }),
  clearPositionChat: (symbol) =>
    set((s) => {
      const next = {
        ...s.positionChatMap,
        [symbol]: [],
      };
      saveJsonStorage(STORAGE_KEYS.positionChat, next);
      return { positionChatMap: next };
    }),
  setPositionChatLoading: (symbol, loading) =>
    set((s) => ({
      positionChatLoading: {
        ...s.positionChatLoading,
        [symbol]: loading,
      },
    })),

  clearAiCache: () => {
    saveJsonStorage(STORAGE_KEYS.aiInsights, null);
    saveJsonStorage(STORAGE_KEYS.evaluation, null);
    saveJsonStorage(STORAGE_KEYS.evalChat, null);
    saveJsonStorage(STORAGE_KEYS.positionChat, null);
    set({
      aiInsights: null,
      evaluation: null,
      evalChatHistory: [],
      positionChatMap: {},
    });
  },

  setPendingActionsCount: (count) => set({ pendingActionsCount: count }),
  setExportModalOpen: (open) => set({ exportModalOpen: open }),
  setCommandPaletteOpen: (open) => set({ commandPaletteOpen: open }),

  showToast: (message, severity = 'info') =>
    set((s) => ({
      toasts: [
        ...s.toasts,
        { id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`, message, severity },
      ],
    })),

  dismissToast: (id) => set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
}));
