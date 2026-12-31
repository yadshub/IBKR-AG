import { create } from 'zustand';
import {
  AI_MODELS,
  DEFAULT_AI_MODEL,
  type AiInsightsResponse,
  type ChatMessage,
  type ConnectionStatus,
  type HistoryPoint,
  type NewsItem,
  type PortfolioData,
  type PortfolioEvaluationResponse,
  type ToastMessage,
} from '../types/portfolio';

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

  setAiInsights: (data: AiInsightsResponse) => void;
  setAiLoading: (loading: boolean) => void;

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

  aiInsights: null,
  aiLoading: false,

  evaluation: null,
  evaluationLoading: false,
  evalChatHistory: [],
  evalChatLoading: false,

  positionChatMap: {},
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

  setAiInsights: (data) => set({ aiInsights: data, aiLoading: false }),
  setAiLoading: (loading) => set({ aiLoading: loading }),

  setEvaluation: (data) => set({ evaluation: data, evaluationLoading: false }),
  setEvaluationLoading: (loading) => set({ evaluationLoading: loading }),
  appendEvalChat: (msg) => set((s) => ({ evalChatHistory: [...s.evalChatHistory, msg] })),
  clearEvalChat: () => set({ evalChatHistory: [] }),
  setEvalChatLoading: (loading) => set({ evalChatLoading: loading }),

  setActivePositionChatSymbol: (symbol) => set({ activePositionChatSymbol: symbol }),
  appendPositionChat: (symbol, msg) =>
    set((s) => ({
      positionChatMap: {
        ...s.positionChatMap,
        [symbol]: [...(s.positionChatMap[symbol] ?? []), msg],
      },
    })),
  clearPositionChat: (symbol) =>
    set((s) => ({
      positionChatMap: {
        ...s.positionChatMap,
        [symbol]: [],
      },
    })),
  setPositionChatLoading: (symbol, loading) =>
    set((s) => ({
      positionChatLoading: {
        ...s.positionChatLoading,
        [symbol]: loading,
      },
    })),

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
