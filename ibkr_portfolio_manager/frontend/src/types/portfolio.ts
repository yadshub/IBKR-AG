export interface AiModelOption {
  value: string;
  label: string;
  provider: 'Gemini' | 'Claude';
  badge?: string;
}

export const AI_MODELS: AiModelOption[] = [
  { value: 'gemini-4-helium', label: 'Gemini 4 Helium', provider: 'Gemini', badge: 'Default' },
  { value: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash Lite', provider: 'Gemini', badge: 'Lite' },
  { value: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash', provider: 'Gemini' },
  { value: 'gemini-4-neon', label: 'Gemini 4 Neon', provider: 'Gemini', badge: 'Smart' },
  { value: 'gemini-4-carbon', label: 'Gemini 4 Carbon', provider: 'Gemini', badge: 'Power' },
  { value: 'claude-sonnet-5-6', label: 'Claude Sonnet 5.6', provider: 'Claude', badge: 'Smart' },
  { value: 'claude-opus-5-6', label: 'Claude Opus 5.6', provider: 'Claude', badge: 'Power' },
  { value: 'claude-haiku-5-5', label: 'Claude Haiku 5.5', provider: 'Claude', badge: 'Fast' },
  { value: 'claude-fable-5-2', label: 'Claude Fable 5.2', provider: 'Claude', badge: 'Deep' },
];

export const DEFAULT_AI_MODEL = 'gemini-4-helium';

export interface ConnectionStatus {
  connected: boolean;
  monitoring?: boolean;
  simulation?: boolean;
  trading_mode?: string;
  port?: number;
  timestamp?: string;
  error?: string;
}

export interface AccountSummary {
  account_id?: string;
  total_value?: number;
  ibkr_total_value?: number;
  total_cash?: number;
  unrealized_pnl?: number;
  daily_pnl?: number;
  positions_count?: number;
  currency?: string;
  status?: string;
}

export interface Position {
  Symbol: string;
  Description?: string;
  CorporateName?: string;
  Position: number;
  'Market Price': number;
  'Market Value': number;
  'Average Cost': number;
  'Unrealized PnL': number;
  Currency?: string;
  Exchange?: string;
  today_change_pct?: number;
  today_change_value?: number;
  sparkline?: number[];
  [key: string]: unknown;
}

export interface ManualAsset {
  id: string;
  name: string;
  institution: string;
  category: string;
  region: string;
  currency: string;
  balance: number;
  purpose: string;
  lookthrough_profile?: string;
  maturity_date?: string;
  description?: string;
  last_updated?: string;
}

export interface ManualAssetsBundle {
  total_value_chf: number;
  assets: ManualAsset[];
}

export interface PortfolioData {
  account: AccountSummary;
  positions: Position[];
  manual_assets?: ManualAssetsBundle;
  timestamp?: string;
}

export interface HistoryPoint {
  date: string;
  time?: string;
  value: number;
  timestamp?: number;
  source?: string;
}

export interface NewsItem {
  title: string;
  summary?: string;
  link?: string;
  source?: string;
  published?: string;
}

export interface AiRecommendation {
  symbol?: string;
  title?: string;
  action?: string;
  rationale?: string;
  description?: string;
  priority?: string;
  time_horizon?: string;
  risk_level?: string;
  potential_return?: string;
  current_price?: string | number;
}

export interface AiInsightsResponse {
  is_ai_generated?: boolean;
  recommendations?: AiRecommendation[];
  portfolio_health?: {
    overall_score?: number;
    risk_score?: number;
    diversification_score?: number;
  };
  swiss_context?: {
    market_sentiment?: string;
    summary?: string;
    is_ai_generated?: boolean;
    failure_reason?: string;
    ai_model_used?: string;
  };
}

export interface EvaluationDetails {
  evaluation_date?: string;
  overall_health_score?: number;
  risk_profile?: string;
  executive_summary?: string;
  detailed_analysis?: string;
  strengths?: string[];
  areas_for_improvement?: string[];
  strategic_outlook?: string;
}

export interface PortfolioEvaluationResponse {
  is_ai_generated?: boolean;
  ai_model_used?: string;
  error?: string;
  evaluation?: EvaluationDetails;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp?: string;
}

export interface PositionTickerDetails {
  success: boolean;
  error?: string;
  symbol?: string;
  contract?: {
    conId?: number;
    longName?: string;
    description?: string;
    primaryExch?: string;
    exchange?: string;
    isin?: string;
    industry?: string;
    subcategory?: string;
  };
  market_data?: {
    bid?: number | null;
    ask?: number | null;
    open?: number | null;
    high?: number | null;
    low?: number | null;
    close?: number | null;
    volume?: number | null;
    week52High?: number | null;
    week52Low?: number | null;
  };
  fundamentals?: {
    summary?: string;
  };
  news?: NewsItem[];
}

export interface Pillar3aStatus {
  year: number;
  annual_limit_chf: number;
  total_contributed_chf: number;
  remaining_room_chf: number;
  pct_filled: number;
  is_maxed: boolean;
  by_provider: Record<string, number>;
  estimated_tax_savings_chf: number;
}

export interface LookthroughCompanyRow {
  company: string;
  direct_chf: number;
  direct_pct_ibkr: number;
  lookthrough_chf: number;
  lookthrough_pct_ibkr: number;
  exceeds_cap: boolean;
}

export interface WholeWalletSnapshot {
  connected: boolean;
  totals: {
    total_net_worth_chf: number;
    investable_wealth_chf: number;
    ring_fenced_chf: number;
    ibkr_total_chf: number;
    ibkr_invested_chf: number;
    ibkr_cash_chf: number;
    manual_total_chf: number;
    india_earmarked_chf: number;
    house_reserve_chf: number;
    has_gold_in_3a: boolean;
  };
  bucket_breakdown_chf: Record<string, number>;
  currency_exposure_pct: Record<string, number>;
  asset_class_exposure_pct: Record<string, number>;
  ibkr_lookthrough_sectors_pct: Record<string, number>;
  lookthrough_companies: LookthroughCompanyRow[];
  concentration_warnings: LookthroughCompanyRow[];
  pillar_3a: Pillar3aStatus;
  commission_efficiency: {
    flat_commission_chf: number;
    monthly_contribution_chf: number;
    single_ticket_fee_pct: number;
    split_two_ticket_fee_pct: number;
    max_target_fee_pct: number;
    recommended_min_ticket_chf: number;
    below_efficiency_threshold: boolean;
  };
  milestones: {
    emergency_fund: {
      title: string;
      current_chf: number;
      target_chf: number;
      pct: number;
      is_ring_fenced_tracked: boolean;
    };
    son_education: {
      title: string;
      target_year: number;
      current_chf: number;
      target_chf: number;
      pct: number;
    };
    ulip_maturity: {
      title: string;
      maturity_date: string;
      months_remaining: number | null;
      tracked_value_chf: number;
      expected_value_chf_est: number;
    };
    retirement: {
      title: string;
      target_year: number;
      current_chf: number;
      target_chf: number;
      pct: number;
    };
  };
  profile_summary: {
    age: number;
    municipality: string;
    canton: string;
    ordinary_tax_assessment: boolean;
    retirement_location: string;
  };
}

export interface WealthProfile {
  personal?: {
    age?: number;
    retirement_age?: number;
    municipality?: string;
    canton?: string;
    marginal_tax_rate_est?: number;
    ordinary_tax_assessment?: boolean;
    retirement_location?: string;
  };
  cashflow?: {
    ibkr_monthly_contribution_chf?: number;
    viac_monthly_contribution_chf?: number;
    ubs_3a_monthly_contribution_chf?: number;
  };
  execution_rules?: {
    ibkr_flat_commission_chf?: number;
    max_commission_pct?: number;
    max_single_stock_pct?: number;
  };
  milestones?: {
    emergency_fund?: { target_chf?: number; title?: string };
    son_education?: { target_chf?: number; target_year?: number; title?: string };
    ulip_maturity?: { expected_inr?: number; maturity_date?: string; title?: string };
    retirement?: { target_chf?: number; target_year?: number; title?: string };
  };
}

export interface PortfolioAlert {
  id: string;
  category: string;
  priority: 'high' | 'medium' | 'low' | string;
  title: string;
  message: string;
  action_required?: string;
  amount?: number;
  timestamp?: string;
}

export interface StressScenarioResult {
  name: string;
  stressed_value: number;
  drawdown_chf: number;
  drawdown_pct: number;
  resilience_rating: string;
  resilience_score: number;
}

export interface StressTestResponse {
  connected?: boolean;
  includes_manual_assets?: boolean;
  error?: string;
  scenarios?: Record<string, StressScenarioResult>;
}

export interface RebalanceOrder {
  symbol: string;
  action: 'BUY' | 'SELL' | string;
  trade_amount_chf: number;
  current_pct: number;
  target_pct: number;
}

export interface RebalancePlan {
  connected?: boolean;
  error?: string;
  orders?: RebalanceOrder[];
  total_value_chf?: number;
}

export interface RemittanceTransaction {
  id: string;
  date: string;
  amount_chf: number;
  rate: number;
  amount_inr: number;
  category: string;
  destination?: string;
  notes?: string;
  created_at?: string;
}

export interface RemittanceSummary {
  total_sent_chf: number;
  total_sent_inr: number;
  count: number;
  category_split_chf: Record<string, number>;
}

export interface ActionItem {
  id: string;
  title: string;
  description: string;
  category?: string;
  priority: 'immediate' | 'short_term' | 'medium_term' | string;
  status: 'pending' | 'in_progress' | 'completed' | 'dismissed' | string;
  impact?: string;
  action_text?: string;
  icon?: string;
}

export interface ActionItemsResponse {
  success: boolean;
  items: ActionItem[];
  summary?: {
    pending?: number;
    in_progress?: number;
    completed?: number;
    total?: number;
  };
}

export interface ExportFileItem {
  filename: string;
  format?: string;
  size?: number;
  size_bytes?: number;
  size_human?: string;
  created?: string;
  modified?: string;
  type?: string;
}

export interface SectorAnalysisResponse {
  connected?: boolean;
  total_value?: number;
  sector_breakdown?: Record<string, number | { value?: number; percentage?: number; count?: number }>;
  geographic_breakdown?: Record<string, number>;
  recommendations?: string[];
}

export interface TaxOptimizationResponse {
  connected?: boolean;
  estimated_swiss_verrechnungssteuer_reclaimable?: number;
  estimated_foreign_da1_withholding?: number;
  tax_loss_harvesting_opportunities?: Array<{
    symbol: string;
    unrealized_loss?: number;
    loss_chf?: number;
    tax_saving_estimate?: number;
    recommendation?: string;
  }>;
  pillar_3a_recommendation?: Record<string, unknown>;
  recommendations?: string[];
}

export interface ToastMessage {
  id: string;
  message: string;
  severity: 'success' | 'info' | 'warning' | 'error';
}

export interface FxRatesResponse {
  success: boolean;
  rates: Record<string, number>;
  source: string;
  is_live: boolean;
  updated_at: string;
}

export interface PerformanceAttributionItem {
  symbol: string;
  description: string;
  weight: number;
  position_value: number;
  cost_basis: number;
  position_return: number;
  contribution: number;
  currency: string;
}

export interface PerformanceAttributionResponse {
  connected?: boolean;
  attribution_data?: PerformanceAttributionItem[];
  total_return?: number;
  total_return_pct?: number;
  total_portfolio_value?: number;
  best_performer?: PerformanceAttributionItem | null;
  worst_performer?: PerformanceAttributionItem | null;
  top_winners?: PerformanceAttributionItem[];
  top_losers?: PerformanceAttributionItem[];
}

export interface ScenarioTradeLeg {
  action: 'buy' | 'sell';
  symbol: string;
  amount_chf: number;
}

export interface ScenarioImpactResponse {
  connected?: boolean;
  error?: string;
  current_portfolio?: {
    total_value: number;
    invested_value: number;
    cash_chf: number;
    holdings_count: number;
  };
  projected_portfolio?: {
    total_value: number;
    invested_value: number;
    cash_chf: number;
    holdings_count: number;
    holdings: Record<string, { symbol: string; name?: string; value_chf: number; percentage: number; currency?: string }>;
  };
  impact_summary?: {
    value_change_chf: number;
    value_change_pct: number;
    estimated_transaction_costs: number;
    estimated_foreign_withholding_tax: number;
    estimated_swiss_verrechnungssteuer_reclaimable: number;
  };
  risk_metrics?: {
    concentration_risk: string;
    largest_position_pct: number;
    swiss_exposure_pct: number;
    diversification_score: number;
  };
}

export interface GoalItem {
  title?: string;
  target?: number;
  current?: number;
  progress_pct?: number;
  progress?: number;
  remaining?: number;
  priority?: string;
  timeline?: string;
  projected_completion?: string;
  months_to_goal?: number | null;
  enabled?: boolean;
  description?: string;
}

export interface GoalsProgressResponse {
  connected?: boolean;
  goals?: Record<string, GoalItem>;
  pillar_system?: Record<string, {
    title: string;
    estimated_monthly?: number;
    current_annual_limit?: number;
    current_balance_chf?: number;
    ytd_contributed_chf?: number;
    ytd_remaining_room_chf?: number;
    monthly_allocation?: number;
    is_maxed?: boolean;
    description?: string;
  }>;
  monthly_breakdown?: {
    total_investment: number;
    viac_3a: number;
    ubs_savings: number;
    ibkr_investment: number;
  };
  projections?: Record<string, {
    projected_value: number;
    annual_return: string;
    total_contributions: number;
    growth: number;
  }>;
}

export interface TransactionRecord {
  id: string;
  external_id?: string | null;
  date: string;
  symbol: string;
  type: string;
  quantity: number;
  price: number;
  amount: number;
  amount_chf: number;
  commission: number;
  currency: string;
  source: string;
  notes?: string;
  created_at?: string;
}

export interface TransactionsSummary {
  count: number;
  total_buys_chf: number;
  total_sells_chf: number;
  total_dividends_chf: number;
  total_withholding_tax_chf: number;
  total_commissions_chf: number;
  net_cash_flow_chf: number;
  by_type: Record<string, number>;
}

export interface TransactionsResponse {
  success: boolean;
  transactions: TransactionRecord[];
  summary: TransactionsSummary;
  available_years?: number[];
}

export interface DiagnosticsResponse {
  success: boolean;
  ibkr: {
    host: string;
    port: number;
    client_id: number;
    trading_mode: string;
    connected: boolean;
    monitoring: boolean;
    simulation: boolean;
  };
  update_interval_sec: number;
  api_keys: Record<string, boolean>;
  llm_defaults: {
    gemini_model: string;
    claude_default_model: string;
    claude_haiku_model: string;
  };
  fx_status: {
    source: string;
    is_live: boolean;
    updated_at: string;
    rates: Record<string, number>;
  };
  storage_counts: {
    manual_assets: number;
    transactions: number;
    remittances: number;
    history_points: number;
  };
  timestamp: string;
}

export const EMPTY_POSITIONS: Position[] = [];
