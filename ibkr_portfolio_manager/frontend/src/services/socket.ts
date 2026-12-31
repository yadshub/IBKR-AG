import { io, type Socket } from 'socket.io-client';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { api } from './api';
import type {
  AiInsightsResponse,
  ConnectionStatus,
  HistoryPoint,
  NewsItem,
  PortfolioData,
  PortfolioEvaluationResponse,
  Position,
  PositionTickerDetails,
} from '../types/portfolio';

let socketInstance: Socket | null = null;

export function refreshPendingActionsBadge(): void {
  api
    .getActionItems()
    .then((res) => {
      if (res.success) {
        const pending =
          res.summary?.pending ??
          (res.items ?? []).filter((i) => i.status !== 'completed' && i.status !== 'dismissed').length;
        usePortfolioStore.getState().setPendingActionsCount(pending);
      }
    })
    .catch(() => {
      // Ignore badge fetch errors silently on boot
    });
}

export function initSocket(): Socket {
  if (socketInstance) return socketInstance;

  const store = () => usePortfolioStore.getState();

  socketInstance = io({
    transports: ['websocket', 'polling'],
    reconnectionAttempts: 10,
    reconnectionDelay: 1500,
  });

  socketInstance.on('connect', () => {
    store().setSocketConnected(true);
    socketInstance?.emit('request_data_update');
    socketInstance?.emit('request_portfolio_history');
    store().setNewsLoading(true);
    socketInstance?.emit('request_news_update');
    refreshPendingActionsBadge();
    api
      .getFxRates()
      .then((res) => {
        if (res.success) store().setFxRates(res);
      })
      .catch(() => {
        // Keep static fallback rates on network failure
      });
  });

  socketInstance.on('disconnect', () => {
    store().setSocketConnected(false);
  });

  socketInstance.on('connection_status', (status: ConnectionStatus) => {
    store().setConnectionStatus(status);
    if (status?.error) {
      store().showToast(`IBKR connection issue: ${status.error}`, 'error');
    } else if (status?.connected && status?.simulation) {
      store().showToast(
        'Connected in simulation mode (mock data) — IBKR TWS/Gateway is not connected.',
        'warning',
      );
    }
  });

  socketInstance.on('portfolio_update', (data: PortfolioData) => {
    store().setPortfolioData(data);
  });

  socketInstance.on('portfolio_history', (points: HistoryPoint[]) => {
    if (Array.isArray(points)) {
      store().setHistory(points);
    }
  });

  socketInstance.on('news_update', (payload: { news?: NewsItem[] }) => {
    store().setNews(Array.isArray(payload?.news) ? payload.news : []);
  });

  socketInstance.on('investment_recommendations', (data: AiInsightsResponse) => {
    store().setAiInsights(data);
    store().showToast('AI investment insights updated.', 'success');
  });

  socketInstance.on('portfolio_evaluation', (data: PortfolioEvaluationResponse) => {
    store().setEvaluation(data);
    if (data?.error) {
      store().showToast(`Evaluation error: ${data.error}`, 'error');
    } else {
      store().showToast('Deep portfolio evaluation ready.', 'success');
    }
  });

  socketInstance.on('evaluation_chat_response', (data: { response?: string; error?: string }) => {
    store().setEvalChatLoading(false);
    if (data?.error) {
      store().showToast(`Chat error: ${data.error}`, 'error');
      store().appendEvalChat({
        role: 'assistant',
        content: `**Error:** ${data.error}`,
        timestamp: new Date().toLocaleTimeString('de-CH'),
      });
    } else {
      store().appendEvalChat({
        role: 'assistant',
        content: data?.response || 'No response received.',
        timestamp: new Date().toLocaleTimeString('de-CH'),
      });
    }
  });

  socketInstance.on('position_chat_response', (data: { response?: string; error?: string }) => {
    const symbol = store().activePositionChatSymbol || '__unknown__';
    store().setPositionChatLoading(symbol, false);
    if (data?.error) {
      store().showToast(`Position chat error: ${data.error}`, 'error');
      store().appendPositionChat(symbol, {
        role: 'assistant',
        content: `**Error:** ${data.error}`,
        timestamp: new Date().toLocaleTimeString('de-CH'),
      });
    } else {
      store().appendPositionChat(symbol, {
        role: 'assistant',
        content: data?.response || 'No response received.',
        timestamp: new Date().toLocaleTimeString('de-CH'),
      });
    }
  });

  return socketInstance;
}

export function getSocket(): Socket {
  return socketInstance ?? initSocket();
}

export const socketActions = {
  connectIbkr: () => getSocket().emit('connect_ibkr'),
  disconnectIbkr: () => getSocket().emit('disconnect_ibkr'),
  requestDataUpdate: () => getSocket().emit('request_data_update'),
  requestHistory: () => getSocket().emit('request_portfolio_history'),
  requestNews: () => {
    usePortfolioStore.getState().setNewsLoading(true);
    getSocket().emit('request_news_update');
  },
  requestAiInsights: (model: string) => {
    usePortfolioStore.getState().setAiLoading(true);
    getSocket().emit('request_investment_recommendations', { claude_model: model });
  },
  requestPortfolioEvaluation: (model: string) => {
    usePortfolioStore.getState().setEvaluationLoading(true);
    getSocket().emit('request_portfolio_evaluation', { claude_model: model });
  },
  sendEvaluationChat: (message: string, model: string) => {
    const s = usePortfolioStore.getState();
    const history = s.evalChatHistory.map((m) => ({ role: m.role, content: m.content }));
    s.appendEvalChat({
      role: 'user',
      content: message,
      timestamp: new Date().toLocaleTimeString('de-CH'),
    });
    s.setEvalChatLoading(true);
    getSocket().emit('request_evaluation_chat', {
      message,
      history,
      claude_model: model,
    });
  },
  sendPositionChat: (
    symbol: string,
    positionData: Position | undefined,
    message: string,
    model: string,
    tickerDetails: PositionTickerDetails | null,
  ) => {
    const s = usePortfolioStore.getState();
    const prev = s.positionChatMap[symbol] ?? [];
    const history = prev.map((m) => ({ role: m.role, content: m.content }));
    s.setActivePositionChatSymbol(symbol);
    s.appendPositionChat(symbol, {
      role: 'user',
      content: message,
      timestamp: new Date().toLocaleTimeString('de-CH'),
    });
    s.setPositionChatLoading(symbol, true);
    getSocket().emit('request_position_chat', {
      symbol,
      position_data: positionData ?? {},
      message,
      history,
      claude_model: model,
      ticker_details: tickerDetails,
    });
  },
};
