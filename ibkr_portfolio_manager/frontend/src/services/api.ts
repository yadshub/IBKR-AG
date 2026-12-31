import type {
  ActionItemsResponse,
  DiagnosticsResponse,
  ExportFileItem,
  FxRatesResponse,
  GoalsProgressResponse,
  ManualAsset,
  PerformanceAttributionResponse,
  Pillar3aStatus,
  PortfolioAlert,
  PortfolioEvaluationResponse,
  PositionTickerDetails,
  RebalancePlan,
  RemittanceSummary,
  RemittanceTransaction,
  ScenarioImpactResponse,
  ScenarioTradeLeg,
  SectorAnalysisResponse,
  StressTestResponse,
  TaxOptimizationResponse,
  TransactionRecord,
  TransactionsResponse,
  WealthProfile,
  WholeWalletSnapshot,
} from '../types/portfolio';

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, init);
  const contentType = resp.headers.get('content-type') || '';
  const body = contentType.includes('application/json') ? await resp.json() : await resp.text();
  if (!resp.ok) {
    const errMsg =
      typeof body === 'object' && body !== null && 'error' in body
        ? String((body as { error?: unknown }).error)
        : `Request failed (${resp.status})`;
    throw new Error(errMsg);
  }
  return body as T;
}

export const api = {
  // Status & Server
  getStatus: () => requestJson<{ status: string; ibkr_connected: boolean; timestamp: string }>('/api/status'),
  shutdown: () => requestJson<{ success: boolean; message: string }>('/api/shutdown', { method: 'POST' }),

  // Manual Assets
  getManualAssets: () => requestJson<{ success: boolean; assets: ManualAsset[] }>('/api/assets/manual'),
  addManualAsset: (payload: Omit<ManualAsset, 'id' | 'last_updated'>) =>
    requestJson<{ success: boolean; asset: ManualAsset }>('/api/assets/manual', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateManualAsset: (id: string, patch: Partial<ManualAsset>) =>
    requestJson<{ success: boolean; asset: ManualAsset }>(`/api/assets/manual/${encodeURIComponent(id)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    }),
  deleteManualAsset: (id: string) =>
    requestJson<{ success: boolean }>(`/api/assets/manual/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  // Wealth OS
  getWealthOverview: () =>
    requestJson<{ success: boolean; data: WholeWalletSnapshot; timestamp: string }>('/api/wealth/overview'),
  getWealthProfile: () =>
    requestJson<{ success: boolean; profile: WealthProfile; pillar_3a: Pillar3aStatus }>('/api/wealth/profile'),
  updateWealthProfile: (patch: WealthProfile) =>
    requestJson<{ success: boolean; profile: WealthProfile; pillar_3a: Pillar3aStatus }>('/api/wealth/profile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    }),
  recordPillar3a: (payload: { year?: number; provider: string; amount_chf: number; mode: 'add' | 'set' }) =>
    requestJson<{ success: boolean; pillar_3a: Pillar3aStatus }>('/api/wealth/pillar3a', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  // FX Rates & Diagnostics
  getFxRates: (refresh = false) =>
    requestJson<FxRatesResponse>(`/api/fx-rates${refresh ? '?refresh=true' : ''}`),
  getDiagnostics: () => requestJson<DiagnosticsResponse>('/api/diagnostics'),

  // History Import
  importHistoryFile: async (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return requestJson<{ success: boolean; count?: number; latest_date?: string | null; error?: string }>(
      '/api/history/import',
      { method: 'POST', body: fd },
    );
  },

  // Remittance
  getRemittances: (year?: string | number) => {
    const qs = year !== undefined && year !== '' ? `?year=${encodeURIComponent(String(year))}` : '';
    return requestJson<{
      success: boolean;
      transactions: RemittanceTransaction[];
      summary: RemittanceSummary;
      selected_year?: string | number;
      available_years?: number[];
    }>(`/api/remittance${qs}`);
  },
  addRemittance: (payload: {
    date: string;
    amount_chf: number;
    rate: number;
    category: string;
    destination?: string;
    notes?: string;
  }) =>
    requestJson<{ success: boolean; transaction: RemittanceTransaction }>('/api/remittance', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateRemittance: (
    id: string,
    payload: {
      date?: string;
      amount_chf?: number;
      rate?: number;
      category?: string;
      destination?: string;
      notes?: string;
    },
  ) =>
    requestJson<{ success: boolean; transaction: RemittanceTransaction }>(
      `/api/remittance/${encodeURIComponent(id)}`,
      {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      },
    ),
  deleteRemittance: (id: string) =>
    requestJson<{ success: boolean }>(`/api/remittance/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  // Transactions Ledger
  getTransactions: (params?: { year?: string | number; type?: string; symbol?: string }) => {
    const q = new URLSearchParams();
    if (params?.year && params.year !== 'all') q.set('year', String(params.year));
    if (params?.type && params.type !== 'ALL') q.set('type', params.type);
    if (params?.symbol) q.set('symbol', params.symbol);
    const qs = q.toString() ? `?${q.toString()}` : '';
    return requestJson<TransactionsResponse>(`/api/transactions${qs}`);
  },
  addTransaction: (payload: {
    date: string;
    symbol?: string;
    type: string;
    quantity?: number;
    price?: number;
    amount?: number;
    commission?: number;
    currency: string;
    notes?: string;
  }) =>
    requestJson<{ success: boolean; transaction: TransactionRecord }>('/api/transactions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  deleteTransaction: (id: string) =>
    requestJson<{ success: boolean }>(`/api/transactions/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  importTransactionsFlex: async (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return requestJson<{ success: boolean; imported?: number; skipped_duplicates?: number; total?: number; error?: string }>(
      '/api/transactions/import-flex',
      { method: 'POST', body: fd },
    );
  },
  syncIbkrTransactions: () =>
    requestJson<{ success: boolean; executions_found?: number; imported?: number; skipped_duplicates?: number; total?: number; error?: string }>(
      '/api/transactions/sync-ibkr',
      { method: 'POST' },
    ),

  // Goals & Projections
  getGoals: () => requestJson<{ success: boolean; data: GoalsProgressResponse; timestamp: string }>('/api/goals'),
  getGoalsConfig: () => requestJson<{ success: boolean; config: Record<string, unknown> }>('/api/goals/config'),
  updateGoalsConfig: (payload: Record<string, unknown>) =>
    requestJson<{ success: boolean; updated_config: Record<string, unknown> }>('/api/goals/update', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  toggleGoal: (goalKey: string) =>
    requestJson<{ success: boolean; goal: string; enabled: boolean; message: string }>(
      `/api/goals/toggle/${encodeURIComponent(goalKey)}`,
      { method: 'POST' },
    ),

  // Action Items
  getActionItems: () => requestJson<ActionItemsResponse>('/api/action-items'),
  actionItemTransition: (itemId: string, action: 'start' | 'complete' | 'dismiss' | 'reset') =>
    requestJson<{ success: boolean; item_id: string; status: string }>(
      `/api/action-items/${encodeURIComponent(itemId)}/${action}`,
      { method: 'POST' },
    ),

  // Alerts & Scenarios
  getAlerts: () =>
    requestJson<{
      alerts: PortfolioAlert[];
      summary: { total: number; high: number; medium: number; low: number };
      last_updated: string;
    }>('/api/alerts'),
  runStressTests: (scenarios: string[], includeManual = true) =>
    requestJson<{ success: boolean; stress_test: StressTestResponse; timestamp: string }>('/api/scenario/stress-test', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenarios, include_manual: includeManual }),
    }),
  modelScenario: (changes: ScenarioTradeLeg[]) =>
    requestJson<{ success: boolean; impact: ScenarioImpactResponse; timestamp: string }>('/api/scenario/model', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ changes }),
    }),
  simulateRebalance: (targetAllocation: Record<string, number>) =>
    requestJson<{ success: boolean; rebalancing_plan: RebalancePlan; timestamp: string }>('/api/scenario/rebalance', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target_allocation: targetAllocation }),
    }),

  // Analytics
  getSectorAnalysis: () =>
    requestJson<{ success: boolean; data: SectorAnalysisResponse }>('/api/analytics/sectors'),
  getPerformanceAttribution: () =>
    requestJson<{ success: boolean; data: PerformanceAttributionResponse }>('/api/analytics/performance'),
  getTaxOptimization: () =>
    requestJson<{ success: boolean; data: TaxOptimizationResponse }>('/api/analytics/tax'),

  // Position Details
  getPositionDetails: (symbol: string, exchange = 'EBS', currency = 'CHF') =>
    requestJson<PositionTickerDetails>(
      `/api/position-details/${encodeURIComponent(symbol)}?exchange=${encodeURIComponent(exchange)}&currency=${encodeURIComponent(currency)}`,
    ),

  // Exports
  exportPortfolio: (payload: {
    format: 'json' | 'csv' | 'excel';
    filename?: string;
    compress: boolean;
    include_manual: boolean;
    ai_model: string;
  }) =>
    requestJson<{ success: boolean; filename?: string; filepath?: string; size?: number; error?: string }>(
      '/api/export',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      },
    ),
  listExports: () =>
    requestJson<{
      success: boolean;
      exports: ExportFileItem[] | Record<string, ExportFileItem[]>;
    }>('/api/export/list'),
  uploadFlexTaxXml: async (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return requestJson<{
      success: boolean;
      imported?: {
        tax_year?: number;
        isin_by_symbol?: Record<string, string>;
        dividends_chf_by_symbol?: Record<string, number>;
      };
      error?: string;
    }>('/api/export/tax-flex-import', { method: 'POST', body: fd });
  },
  exportEvaluationPdf: async (evaluationData: PortfolioEvaluationResponse) => {
    const resp = await fetch('/api/export/evaluation-pdf', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ evaluation_data: evaluationData }),
    });
    if (!resp.ok) {
      throw new Error(`PDF export failed (${resp.status})`);
    }
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Portfolio_Evaluation_${new Date().toISOString().slice(0, 10)}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};
