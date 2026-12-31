import React, { useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Box,
  Card,
  CardContent,
  Chip,
  IconButton,
  Tab,
  Tabs,
  Tooltip,
  Typography,
  useTheme,
} from '@mui/material';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import type { ColumnDef } from '@tanstack/react-table';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { socketActions } from '../services/socket';
import { api } from '../services/api';
import { DataTable } from '../components/DataTable';
import { Sparkline } from '../components/Sparkline';
import { formatChf, formatPercent, formatSignedMoney } from '../utils/format';
import {
  EMPTY_POSITIONS,
  type PerformanceAttributionItem,
  type PerformanceAttributionResponse,
  type Position,
  type SectorAnalysisResponse,
  type TaxOptimizationResponse,
} from '../types/portfolio';

const CHART_COLORS = ['#1A4B84', '#006874', '#7C5800', '#1B7A43', '#6750A4', '#B3261E', '#4F84C4', '#4FD8EB'];

export const AnalyticsPage: React.FC = () => {
  const theme = useTheme();
  const rawPositions = usePortfolioStore((s) => s.portfolioData?.positions);
  const positions = rawPositions ?? EMPTY_POSITIONS;
  const [tab, setTab] = useState(0);
  const [sectorData, setSectorData] = useState<SectorAnalysisResponse | null>(null);
  const [taxData, setTaxData] = useState<TaxOptimizationResponse | null>(null);
  const [perfData, setPerfData] = useState<PerformanceAttributionResponse | null>(null);
  const [loadingTab, setLoadingTab] = useState(false);

  useEffect(() => {
    if (tab === 1 && !sectorData) {
      setLoadingTab(true);
      api
        .getSectorAnalysis()
        .then((res) => setSectorData(res.data))
        .catch(() => {})
        .finally(() => setLoadingTab(false));
    } else if (tab === 2 && !taxData) {
      setLoadingTab(true);
      api
        .getTaxOptimization()
        .then((res) => setTaxData(res.data))
        .catch(() => {})
        .finally(() => setLoadingTab(false));
    } else if (tab === 3 && !perfData) {
      setLoadingTab(true);
      api
        .getPerformanceAttribution()
        .then((res) => setPerfData(res.data))
        .catch(() => {})
        .finally(() => setLoadingTab(false));
    }
  }, [perfData, sectorData, tab, taxData]);

  const columns = useMemo<ColumnDef<Position, unknown>[]>(
    () => [
      {
        accessorKey: 'Symbol',
        header: 'Instrument',
        cell: (info) => <Typography sx={{ fontWeight: 700, fontSize: '0.88rem' }}>{String(info.getValue())}</Typography>,
      },
      {
        id: 'company',
        header: 'Company Name',
        accessorFn: (row) => row.CorporateName || row.Description || row.Symbol,
        cell: (info) => (
          <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 200 }} noWrap>
            {String(info.getValue())}
          </Typography>
        ),
      },
      {
        accessorKey: 'Position',
        header: 'Position',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{Number(info.getValue() || 0).toLocaleString('de-CH')}</span>,
      },
      {
        accessorKey: 'Market Price',
        header: 'Last',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{Number(info.getValue() || 0).toFixed(2)}</span>,
      },
      {
        id: 'change_pct',
        header: 'Change %',
        meta: { align: 'right' },
        accessorFn: (row) => Number(row.today_change_pct || 0),
        cell: (info) => {
          const val = Number(info.getValue());
          return (
            <Typography
              variant="body2"
              className="tabular-nums"
              sx={{ fontWeight: 600, color: val >= 0 ? theme.palette.profit.main : theme.palette.loss.main }}
            >
              {formatPercent(val, 2, true)}
            </Typography>
          );
        },
      },
      {
        id: 'sparkline',
        header: 'Trend (30d)',
        enableSorting: false,
        meta: { align: 'center' },
        cell: (info) => {
          const pct = Number(info.row.original.today_change_pct || 0);
          return (
            <Sparkline
              data={info.row.original.sparkline}
              color={pct >= 0 ? theme.palette.profit.main : theme.palette.loss.main}
            />
          );
        },
      },
      {
        id: 'daily_pnl',
        header: 'Daily P&L',
        meta: { align: 'right' },
        accessorFn: (row) => Number(row.today_change_value || 0),
        cell: (info) => {
          const val = Number(info.getValue());
          return (
            <Typography
              variant="body2"
              className="tabular-nums"
              sx={{ color: val >= 0 ? theme.palette.profit.main : theme.palette.loss.main }}
            >
              {val.toLocaleString('de-CH', { maximumFractionDigits: 0 })}
            </Typography>
          );
        },
      },
      {
        accessorKey: 'Average Cost',
        header: 'Avg Price',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{Number(info.getValue() || 0).toFixed(2)}</span>,
      },
      {
        id: 'cost_basis',
        header: 'Cost Basis',
        meta: { align: 'right' },
        accessorFn: (row) => Number(row.Position || 0) * Number(row['Average Cost'] || 0),
        cell: (info) => (
          <Typography variant="body2" color="text.secondary" className="tabular-nums">
            {Number(info.getValue()).toLocaleString('de-CH', { maximumFractionDigits: 0 })}
          </Typography>
        ),
      },
      {
        accessorKey: 'Market Value',
        header: 'Market Value',
        meta: { align: 'right' },
        cell: (info) => (
          <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700 }}>
            {Number(info.getValue() || 0).toLocaleString('de-CH', { maximumFractionDigits: 0 })}
          </Typography>
        ),
      },
      {
        accessorKey: 'Unrealized PnL',
        header: 'Unrealized P&L',
        meta: { align: 'right' },
        cell: (info) => {
          const val = Number(info.getValue() || 0);
          return (
            <Typography
              variant="body2"
              className="tabular-nums"
              sx={{ fontWeight: 600, color: val >= 0 ? theme.palette.profit.main : theme.palette.loss.main }}
            >
              {val.toLocaleString('de-CH', { maximumFractionDigits: 0 })}
            </Typography>
          );
        },
      },
    ],
    [theme.palette.loss.main, theme.palette.profit.main],
  );

  const attributionColumns = useMemo<ColumnDef<PerformanceAttributionItem, unknown>[]>(
    () => [
      {
        accessorKey: 'symbol',
        header: 'Symbol',
        cell: (info) => <Typography sx={{ fontWeight: 700, fontSize: '0.88rem' }}>{String(info.getValue())}</Typography>,
      },
      { accessorKey: 'description', header: 'Company' },
      {
        accessorKey: 'weight',
        header: 'Weight',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{formatPercent(Number(info.getValue()), 1)}</span>,
      },
      {
        accessorKey: 'cost_basis',
        header: 'Cost Basis (CHF)',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{formatChf(Number(info.getValue()))}</span>,
      },
      {
        accessorKey: 'position_value',
        header: 'Value (CHF)',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{formatChf(Number(info.getValue()))}</span>,
      },
      {
        accessorKey: 'position_return',
        header: 'Return %',
        meta: { align: 'right' },
        cell: (info) => {
          const val = Number(info.getValue() || 0);
          return (
            <Typography
              variant="body2"
              className="tabular-nums"
              sx={{ fontWeight: 600, color: val >= 0 ? theme.palette.profit.main : theme.palette.loss.main }}
            >
              {formatPercent(val, 2, true)}
            </Typography>
          );
        },
      },
      {
        accessorKey: 'contribution',
        header: 'P&L Contribution (CHF)',
        meta: { align: 'right' },
        cell: (info) => {
          const val = Number(info.getValue() || 0);
          return (
            <Typography
              variant="body2"
              className="tabular-nums"
              sx={{ fontWeight: 700, color: val >= 0 ? theme.palette.profit.main : theme.palette.loss.main }}
            >
              {formatSignedMoney(val)}
            </Typography>
          );
        },
      },
    ],
    [theme.palette.loss.main, theme.palette.profit.main],
  );

  const sectorChartRows = useMemo(() => {
    const bd = sectorData?.sector_breakdown ?? {};
    return Object.entries(bd)
      .map(([name, raw]) => {
        const val = typeof raw === 'number' ? raw : Number(raw?.percentage ?? raw?.value ?? 0);
        return { name, value: Number(val.toFixed(2)) };
      })
      .filter((r) => r.value > 0)
      .sort((a, b) => b.value - a.value);
  }, [sectorData]);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
      <Card>
        <Box
          sx={{
            px: 2.5,
            pt: 1.5,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            borderBottom: `1px solid ${theme.palette.divider}`,
            flexWrap: 'wrap',
            gap: 1,
          }}
        >
          <Tabs value={tab} onChange={(_, v) => setTab(v)} variant="scrollable" scrollButtons="auto">
            <Tab label={`Holdings Matrix (${positions.length})`} />
            <Tab label="Sector Breakdown" />
            <Tab label="Swiss Tax Overview" />
            <Tab label="Performance Attribution" />
          </Tabs>

          <Tooltip title="Refresh live data">
            <IconButton
              size="small"
              onClick={() => {
                socketActions.requestDataUpdate();
                setSectorData(null);
                setTaxData(null);
                setPerfData(null);
              }}
            >
              <RefreshRoundedIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>

        <CardContent sx={{ p: 2.5 }}>
          {tab === 0 && (
            <DataTable
              data={positions}
              columns={columns}
              showSearch
              searchPlaceholder="Search ticker or company..."
              emptyMessage="No analytics data available. Connect to IBKR to load positions."
              initialSorting={[{ id: 'Market Value', desc: true }]}
            />
          )}

          {tab === 1 && (
            <Box>
              {loadingTab ? (
                <Typography variant="body2" color="text.secondary">
                  Loading sector breakdown...
                </Typography>
              ) : !sectorData?.connected || sectorChartRows.length === 0 ? (
                <Alert severity="info">
                  Connect to IBKR to view live sector and geographic concentration.
                </Alert>
              ) : (
                <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 3, alignItems: 'center' }}>
                  <Box sx={{ width: '100%', height: 320 }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={sectorChartRows}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={70}
                          outerRadius={115}
                          paddingAngle={2}
                        >
                          {sectorChartRows.map((_, i) => (
                            <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                          ))}
                        </Pie>
                        <RechartsTooltip
                          contentStyle={{
                            backgroundColor: theme.palette.m3.surfaceContainerHigh,
                            border: `1px solid ${theme.palette.divider}`,
                            borderRadius: 12,
                          }}
                          formatter={(val: number) => [`${val.toFixed(1)}%`, 'Weight']}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  </Box>
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                    {sectorChartRows.map((row, idx) => (
                      <Box
                        key={row.name}
                        sx={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          p: 1.25,
                          borderRadius: 2,
                          bgcolor: theme.palette.m3.surfaceContainer,
                        }}
                      >
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.25 }}>
                          <Box
                            sx={{
                              width: 12,
                              height: 12,
                              borderRadius: '50%',
                              bgcolor: CHART_COLORS[idx % CHART_COLORS.length],
                            }}
                          />
                          <Typography variant="body2">{row.name}</Typography>
                        </Box>
                        <Chip label={formatPercent(row.value, 1)} size="small" className="tabular-nums" />
                      </Box>
                    ))}
                  </Box>
                </Box>
              )}
            </Box>
          )}

          {tab === 2 && (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
              {loadingTab ? (
                <Typography variant="body2" color="text.secondary">
                  Loading Swiss tax optimization analysis...
                </Typography>
              ) : !taxData?.connected ? (
                <Alert severity="info">
                  Connect to IBKR to estimate Swiss Verrechnungssteuer and DA-1 withholding credits.
                </Alert>
              ) : (
                <>
                  <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' }, gap: 2 }}>
                    <Card sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
                      <CardContent>
                        <Typography variant="caption" color="text.secondary">
                          Est. Swiss Verrechnungssteuer Reclaimable
                        </Typography>
                        <Typography variant="h5" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.5, color: theme.palette.profit.main }}>
                          {formatChf(taxData.estimated_swiss_verrechnungssteuer_reclaimable)}
                        </Typography>
                      </CardContent>
                    </Card>
                    <Card sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
                      <CardContent>
                        <Typography variant="caption" color="text.secondary">
                          Est. Foreign DA-1 Withholding Tax
                        </Typography>
                        <Typography variant="h5" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.5 }}>
                          {formatChf(taxData.estimated_foreign_da1_withholding)}
                        </Typography>
                      </CardContent>
                    </Card>
                  </Box>

                  {(taxData.tax_loss_harvesting_opportunities ?? []).length > 0 && (
                    <Box>
                      <Typography variant="subtitle2" gutterBottom>
                        Tax-Loss Harvesting Notes
                      </Typography>
                      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                        {taxData.tax_loss_harvesting_opportunities!.map((item) => (
                          <Alert key={item.symbol} severity="warning">
                            <strong>{item.symbol}:</strong> {item.recommendation || 'Review position for tax impact.'}
                          </Alert>
                        ))}
                      </Box>
                    </Box>
                  )}

                  <Alert severity="info">
                    Estimates are informational only. Import an official IBKR Flex Query XML inside{' '}
                    <strong>Reports &amp; Export</strong> for exact dividends, ISINs, and withholding tax drafts.
                  </Alert>
                </>
              )}
            </Box>
          )}

          {tab === 3 && (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
              {loadingTab ? (
                <Typography variant="body2" color="text.secondary">
                  Loading performance attribution...
                </Typography>
              ) : !perfData?.connected || (perfData.attribution_data?.length ?? 0) === 0 ? (
                <Alert severity="info">
                  Connect to IBKR to view per-position return and P&amp;L attribution.
                </Alert>
              ) : (
                <>
                  <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' }, gap: 2 }}>
                    <Card sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
                      <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                        <Typography variant="caption" color="text.secondary">Total Unrealized Return</Typography>
                        <Typography
                          variant="h6"
                          className="tabular-nums"
                          sx={{
                            fontWeight: 700,
                            color: Number(perfData.total_return ?? 0) >= 0 ? theme.palette.profit.main : theme.palette.loss.main,
                          }}
                        >
                          {formatSignedMoney(perfData.total_return)}
                        </Typography>
                      </CardContent>
                    </Card>
                    <Card sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
                      <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                        <Typography variant="caption" color="text.secondary">Total Return %</Typography>
                        <Typography
                          variant="h6"
                          className="tabular-nums"
                          sx={{
                            fontWeight: 700,
                            color: Number(perfData.total_return_pct ?? 0) >= 0 ? theme.palette.profit.main : theme.palette.loss.main,
                          }}
                        >
                          {formatPercent(perfData.total_return_pct, 2, true)}
                        </Typography>
                      </CardContent>
                    </Card>
                    <Card sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
                      <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                        <Typography variant="caption" color="text.secondary">Best Performer</Typography>
                        <Typography variant="h6" sx={{ fontWeight: 700, color: theme.palette.profit.main }}>
                          {perfData.best_performer ? `${perfData.best_performer.symbol} (${formatSignedMoney(perfData.best_performer.contribution)})` : '—'}
                        </Typography>
                      </CardContent>
                    </Card>
                    <Card sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
                      <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                        <Typography variant="caption" color="text.secondary">Worst Performer</Typography>
                        <Typography variant="h6" sx={{ fontWeight: 700, color: theme.palette.loss.main }}>
                          {perfData.worst_performer ? `${perfData.worst_performer.symbol} (${formatSignedMoney(perfData.worst_performer.contribution)})` : '—'}
                        </Typography>
                      </CardContent>
                    </Card>
                  </Box>

                  <Box sx={{ width: '100%', height: Math.max(220, (perfData.attribution_data?.length ?? 0) * 38) }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={perfData.attribution_data} layout="vertical" margin={{ left: 10, right: 24 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke={theme.palette.divider} horizontal={false} />
                        <XAxis type="number" tick={{ fill: theme.palette.text.secondary, fontSize: 11 }} />
                        <YAxis type="category" dataKey="symbol" width={72} tick={{ fill: theme.palette.text.primary, fontSize: 12, fontWeight: 600 }} />
                        <RechartsTooltip
                          contentStyle={{
                            backgroundColor: theme.palette.m3.surfaceContainerHigh,
                            border: `1px solid ${theme.palette.divider}`,
                            borderRadius: 12,
                          }}
                          formatter={(val: number) => [formatSignedMoney(val), 'Contribution']}
                        />
                        <Bar dataKey="contribution" radius={[0, 6, 6, 0]}>
                          {(perfData.attribution_data ?? []).map((row, idx) => (
                            <Cell key={idx} fill={row.contribution >= 0 ? theme.palette.profit.main : theme.palette.loss.main} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </Box>

                  <DataTable
                    data={perfData.attribution_data ?? []}
                    columns={attributionColumns}
                    emptyMessage="No attribution rows available."
                    initialSorting={[{ id: 'contribution', desc: true }]}
                  />
                </>
              )}
            </Box>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};
