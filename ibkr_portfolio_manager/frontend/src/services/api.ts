import type {
  ActionItemsResponse,
  ExportFileItem,
  ManualAsset,
  Pillar3aStatus,
  PortfolioAlert,
  PortfolioEvaluationResponse,
  PositionTickerDetails,
  RebalancePlan,
  RemittanceSummary,
  RemittanceTransaction,
  SectorAnalysisResponse,
  StressTestResponse,
  TaxOptimizationResponse,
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

  // Remittance
  getRemittances: () =>
    requestJson<{ success: boolean; transactions: RemittanceTransaction[]; summary: RemittanceSummary }>(
      '/api/remittance',
    ),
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
  deleteRemittance: (id: string) =>
    requestJson<{ success: boolean }>(`/api/remittance/${encodeURIComponent(id)}`, { method: 'DELETE' }),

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
  simulateRebalance: (targetAllocation: Record<string, number>) =>
    requestJson<{ success: boolean; rebalancing_plan: RebalancePlan; timestamp: string }>('/api/scenario/rebalance', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target_allocation: targetAllocation }),
    }),

  // Analytics
  getSectorAnalysis: () =>
    requestJson<{ success: boolean; data: SectorAnalysisResponse }>('/api/analytics/sectors'),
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
