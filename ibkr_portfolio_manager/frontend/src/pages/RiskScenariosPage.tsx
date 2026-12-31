import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Select,
  Slider,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
  useTheme,
} from '@mui/material';
import NotificationsActiveRoundedIcon from '@mui/icons-material/NotificationsActiveRounded';
import BoltRoundedIcon from '@mui/icons-material/BoltRounded';
import BalanceRoundedIcon from '@mui/icons-material/BalanceRounded';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import PlayArrowRoundedIcon from '@mui/icons-material/PlayArrowRounded';
import CalculateRoundedIcon from '@mui/icons-material/CalculateRounded';
import AddRoundedIcon from '@mui/icons-material/AddRounded';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import CodeRoundedIcon from '@mui/icons-material/CodeRounded';
import CheckRoundedIcon from '@mui/icons-material/CheckRounded';
import TuneRoundedIcon from '@mui/icons-material/TuneRounded';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { formatChf, formatPercent } from '../utils/format';
import type {
  PortfolioAlert,
  RebalancePlan,
  ScenarioImpactResponse,
  ScenarioTradeLeg,
  StressScenarioResult,
} from '../types/portfolio';

const STRESS_OPTIONS = [
  { key: 'market_crash_10', label: 'Correction (−10%)' },
  { key: 'market_crash_20', label: 'Bear Market (−20%)' },
  { key: 'market_crash_30', label: 'Severe Crisis (−30%)' },
  { key: 'chf_appreciation_10', label: 'CHF +10%' },
  { key: 'inr_depreciation_15', label: 'INR −15%' },
  { key: 'house_cash_shock_20k', label: 'House Draw (−CHF 20k)' },
];

interface TargetRow {
  symbol: string;
  weight: number;
}

const DEFAULT_TARGETS: TargetRow[] = [
  { symbol: 'CHSPI', weight: 70 },
  { symbol: 'ROP', weight: 10 },
  { symbol: 'NESN', weight: 10 },
  { symbol: 'ABBN', weight: 10 },
];

export const RiskScenariosPage: React.FC = () => {
  const theme = useTheme();
  const showToast = usePortfolioStore((s) => s.showToast);

  const [alerts, setAlerts] = useState<PortfolioAlert[]>([]);
  const [alertsLoading, setAlertsLoading] = useState(true);

  const [selectedScenarios, setSelectedScenarios] = useState<string[]>(STRESS_OPTIONS.map((o) => o.key));
  const [stressResults, setStressResults] = useState<StressScenarioResult[]>([]);
  const [stressError, setStressError] = useState<string | null>(null);
  const [stressBusy, setStressBusy] = useState(false);

  const [targets, setTargets] = useState<TargetRow[]>(DEFAULT_TARGETS);
  const [newSymbol, setNewSymbol] = useState('');
  const [jsonMode, setJsonMode] = useState(false);
  const [jsonText, setJsonText] = useState(JSON.stringify({ CHSPI: 70, ROP: 10, NESN: 10, ABBN: 10 }, null, 2));
  const [rebalPlan, setRebalPlan] = useState<RebalancePlan | null>(null);
  const [rebalBusy, setRebalBusy] = useState(false);

  const [tradeLegs, setTradeLegs] = useState<ScenarioTradeLeg[]>([
    { action: 'buy', symbol: 'CHSPI', amount_chf: 1000 },
  ]);
  const [modelResult, setModelResult] = useState<ScenarioImpactResponse | null>(null);
  const [modelBusy, setModelBusy] = useState(false);

  const totalWeight = useMemo(() => targets.reduce((s, r) => s + Number(r.weight || 0), 0), [targets]);

  const loadAlerts = useCallback(async () => {
    setAlertsLoading(true);
    try {
      const res = await api.getAlerts();
      setAlerts(res.alerts ?? []);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load alerts.', 'error');
    } finally {
      setAlertsLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadAlerts();
  }, [loadAlerts]);

  const toggleScenario = (key: string) => {
    setSelectedScenarios((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key],
    );
  };

  const handleRunStress = async () => {
    if (selectedScenarios.length === 0) return;
    setStressBusy(true);
    setStressError(null);
    try {
      const res = await api.runStressTests(selectedScenarios, true);
      const rows = Object.values(res.stress_test?.scenarios ?? {});
      setStressResults(rows);
      if (rows.length === 0) {
        setStressError(res.stress_test?.error || 'No scenario results available (connect IBKR or add manual assets).');
      }
    } catch (err) {
      setStressError(err instanceof Error ? err.message : 'Stress test failed.');
    } finally {
      setStressBusy(false);
    }
  };

  const handleNormalize = () => {
    if (totalWeight <= 0) return;
    setTargets((prev) =>
      prev.map((r) => ({ ...r, weight: Math.round((r.weight / totalWeight) * 1000) / 10 })),
    );
  };

  const handleAddSymbol = () => {
    const sym = newSymbol.trim().toUpperCase();
    if (!sym || targets.some((t) => t.symbol === sym)) return;
    setTargets((prev) => [...prev, { symbol: sym, weight: 0 }]);
    setNewSymbol('');
  };

  const handleSimulateRebalance = async () => {
    let payload: Record<string, number> = {};
    if (jsonMode) {
      try {
        payload = JSON.parse(jsonText);
      } catch {
        showToast('Invalid JSON target allocation.', 'error');
        return;
      }
    } else {
      for (const t of targets) {
        if (t.symbol.trim()) payload[t.symbol.trim().toUpperCase()] = Number(t.weight || 0);
      }
    }
    setRebalBusy(true);
    try {
      const res = await api.simulateRebalance(payload);
      setRebalPlan(res.rebalancing_plan);
      if (res.rebalancing_plan?.error) {
        showToast(res.rebalancing_plan.error, 'warning');
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Rebalance simulation failed.', 'error');
    } finally {
      setRebalBusy(false);
    }
  };

  const handleModelScenario = async () => {
    const valid = tradeLegs.filter((l) => l.symbol.trim() && Number(l.amount_chf) > 0);
    if (valid.length === 0) {
      showToast('Add at least one trade leg with a symbol and positive CHF amount.', 'warning');
      return;
    }
    setModelBusy(true);
    try {
      const res = await api.modelScenario(
        valid.map((l) => ({ ...l, symbol: l.symbol.trim().toUpperCase(), amount_chf: Number(l.amount_chf) })),
      );
      setModelResult(res.impact);
      if (res.impact?.error) showToast(res.impact.error, 'warning');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Scenario modeling failed.', 'error');
    } finally {
      setModelBusy(false);
    }
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* Smart Alerts */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <NotificationsActiveRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Smart Portfolio Alerts
              </Typography>
            </Box>
            <Button size="small" variant="outlined" startIcon={<RefreshRoundedIcon />} onClick={loadAlerts}>
              Refresh
            </Button>
          </Box>

          {alertsLoading ? (
            <Typography variant="body2" color="text.secondary">
              Loading alerts...
            </Typography>
          ) : alerts.length === 0 ? (
            <Alert severity="info">
              No active alerts (connect IBKR for live portfolio alerts).
            </Alert>
          ) : (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.25 }}>
              {alerts.map((a) => {
                const severity = a.priority === 'high' ? 'error' : a.priority === 'medium' ? 'warning' : 'success';
                return (
                  <Alert key={a.id} severity={severity} sx={{ borderRadius: 3 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                      <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                        {a.title}
                      </Typography>
                      <Chip size="small" label={a.priority.toUpperCase()} sx={{ height: 18, fontSize: '0.68rem' }} />
                    </Box>
                    <Typography variant="body2" sx={{ mt: 0.25 }}>
                      {a.message}
                    </Typography>
                    {a.action_required && (
                      <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                        Action: {a.action_required}
                      </Typography>
                    )}
                  </Alert>
                );
              })}
            </Box>
          )}
        </CardContent>
      </Card>

      {/* Whole-Wallet Stress Testing */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1.5, mb: 2 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <BoltRoundedIcon sx={{ color: theme.palette.tertiary.main }} />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Whole-Wallet Stress Testing
              </Typography>
            </Box>
            <Button
              variant="contained"
              startIcon={stressBusy ? <CircularProgress size={16} color="inherit" /> : <PlayArrowRoundedIcon />}
              disabled={stressBusy || selectedScenarios.length === 0}
              onClick={handleRunStress}
            >
              Run Stress Tests
            </Button>
          </Box>

          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 2.5 }}>
            {STRESS_OPTIONS.map((opt) => {
              const active = selectedScenarios.includes(opt.key);
              return (
                <Chip
                  key={opt.key}
                  label={opt.label}
                  icon={active ? <CheckRoundedIcon fontSize="small" /> : undefined}
                  onClick={() => toggleScenario(opt.key)}
                  variant={active ? 'filled' : 'outlined'}
                  sx={
                    active
                      ? {
                          bgcolor: theme.palette.m3.secondaryContainer,
                          color: theme.palette.m3.onSecondaryContainer,
                        }
                      : undefined
                  }
                />
              );
            })}
          </Box>

          {stressError && <Alert severity="info" sx={{ mb: 2 }}>{stressError}</Alert>}

          {stressResults.length > 0 && (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
              <Box sx={{ width: '100%', height: 260 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={stressResults} layout="vertical" margin={{ left: 20, right: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke={theme.palette.divider} horizontal={false} />
                    <XAxis
                      type="number"
                      tick={{ fill: theme.palette.text.secondary, fontSize: 11 }}
                      tickFormatter={(v) => `${Math.round(Number(v) / 1000)}k`}
                    />
                    <YAxis
                      type="category"
                      dataKey="name"
                      width={150}
                      tick={{ fill: theme.palette.text.primary, fontSize: 11 }}
                    />
                    <RechartsTooltip
                      contentStyle={{
                        backgroundColor: theme.palette.m3.surfaceContainerHigh,
                        border: `1px solid ${theme.palette.divider}`,
                        borderRadius: 12,
                      }}
                      formatter={(val: number) => [formatChf(val, 0), 'Impact']}
                    />
                    <Bar dataKey="drawdown_chf" radius={[0, 6, 6, 0]}>
                      {stressResults.map((r, i) => (
                        <Cell
                          key={i}
                          fill={r.drawdown_chf < 0 ? theme.palette.loss.main : theme.palette.profit.main}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </Box>

              <TableContainer sx={{ borderRadius: 3, border: `1px solid ${theme.palette.divider}` }}>
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Scenario</TableCell>
                      <TableCell align="right">Stressed Value</TableCell>
                      <TableCell align="right">Impact (CHF)</TableCell>
                      <TableCell align="right">Impact (%)</TableCell>
                      <TableCell>Resilience</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {stressResults.map((r) => (
                      <TableRow key={r.name}>
                        <TableCell sx={{ fontWeight: 500 }}>{r.name}</TableCell>
                        <TableCell align="right" className="tabular-nums">
                          {formatChf(r.stressed_value, 0)}
                        </TableCell>
                        <TableCell
                          align="right"
                          className="tabular-nums"
                          sx={{
                            fontWeight: 700,
                            color: r.drawdown_chf < 0 ? theme.palette.loss.main : theme.palette.profit.main,
                          }}
                        >
                          {formatChf(r.drawdown_chf, 0)}
                        </TableCell>
                        <TableCell
                          align="right"
                          className="tabular-nums"
                          sx={{ color: r.drawdown_pct < 0 ? theme.palette.loss.main : theme.palette.profit.main }}
                        >
                          {formatPercent(r.drawdown_pct, 2)}
                        </TableCell>
                        <TableCell>
                          <Chip size="small" label={`${r.resilience_rating} (${Math.round(r.resilience_score)})`} />
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </Box>
          )}
        </CardContent>
      </Card>

      {/* Interactive Rebalancing & Fee Drag Simulator */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1.5, mb: 2 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <BalanceRoundedIcon color="secondary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Rebalancing &amp; Fee Drag Simulator
              </Typography>
            </Box>
            <Box sx={{ display: 'flex', gap: 1 }}>
              <Button
                size="small"
                variant="outlined"
                startIcon={<CodeRoundedIcon />}
                onClick={() => {
                  if (!jsonMode) {
                    const obj = Object.fromEntries(targets.map((t) => [t.symbol, t.weight]));
                    setJsonText(JSON.stringify(obj, null, 2));
                  }
                  setJsonMode((v) => !v);
                }}
              >
                {jsonMode ? 'Visual Sliders' : 'Raw JSON'}
              </Button>
              <Button
                variant="contained"
                color="secondary"
                startIcon={rebalBusy ? <CircularProgress size={16} color="inherit" /> : <CalculateRoundedIcon />}
                disabled={rebalBusy}
                onClick={handleSimulateRebalance}
              >
                Simulate
              </Button>
            </Box>
          </Box>

          {jsonMode ? (
            <TextField
              fullWidth
              multiline
              minRows={4}
              value={jsonText}
              onChange={(e) => setJsonText(e.target.value)}
              slotProps={{ input: { sx: { fontFamily: 'Roboto Mono, monospace', fontSize: '0.85rem' } } }}
            />
          ) : (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
              {targets.map((row, idx) => (
                <Box
                  key={row.symbol}
                  sx={{
                    display: 'grid',
                    gridTemplateColumns: { xs: '72px 1fr 78px 36px', sm: '100px 1fr 90px 40px' },
                    gap: 2,
                    alignItems: 'center',
                    p: 1.25,
                    borderRadius: 2.5,
                    bgcolor: theme.palette.m3.surfaceContainer,
                  }}
                >
                  <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                    {row.symbol}
                  </Typography>
                  <Slider
                    value={row.weight}
                    min={0}
                    max={100}
                    step={1}
                    onChange={(_, v) =>
                      setTargets((prev) =>
                        prev.map((item, i) => (i === idx ? { ...item, weight: Number(v) } : item)),
                      )
                    }
                  />
                  <TextField
                    size="small"
                    type="number"
                    value={row.weight}
                    inputProps={{ min: 0, max: 100, step: 0.5 }}
                    onChange={(e) => {
                      const clamped = Math.min(100, Math.max(0, Number(e.target.value) || 0));
                      setTargets((prev) =>
                        prev.map((item, i) => (i === idx ? { ...item, weight: clamped } : item)),
                      );
                    }}
                    slotProps={{ input: { endAdornment: <Typography variant="caption">%</Typography> } }}
                  />
                  <IconButton
                    size="small"
                    color="error"
                    onClick={() => setTargets((prev) => prev.filter((_, i) => i !== idx))}
                    aria-label={`Remove ${row.symbol}`}
                  >
                    <DeleteOutlineRoundedIcon fontSize="small" />
                  </IconButton>
                </Box>
              ))}

              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1.5, mt: 0.5 }}>
                <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
                  <TextField
                    size="small"
                    placeholder="Add ticker (e.g. ZGLD)"
                    value={newSymbol}
                    onChange={(e) => setNewSymbol(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleAddSymbol()}
                    sx={{ minWidth: 215 }}
                  />
                  <Button size="small" variant="outlined" startIcon={<AddRoundedIcon />} onClick={handleAddSymbol}>
                    Add
                  </Button>
                </Box>

                <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center' }}>
                  <Chip
                    label={`Total: ${totalWeight.toFixed(1)}%`}
                    className="tabular-nums"
                    sx={{
                      bgcolor:
                        Math.abs(totalWeight - 100) < 0.01
                          ? theme.palette.profit.bg
                          : theme.palette.warningTone.bg,
                      color:
                        Math.abs(totalWeight - 100) < 0.01
                          ? theme.palette.profit.main
                          : theme.palette.warningTone.main,
                      fontWeight: 700,
                    }}
                  />
                  {Math.abs(totalWeight - 100) >= 0.01 && (
                    <Button size="small" onClick={handleNormalize}>
                      Normalize to 100%
                    </Button>
                  )}
                </Box>
              </Box>
            </Box>
          )}

          {rebalPlan && (
            <Box sx={{ mt: 2.5 }}>
              {rebalPlan.error ? (
                <Alert severity="error">{rebalPlan.error}</Alert>
              ) : (rebalPlan.orders ?? []).length === 0 ? (
                <Alert severity="success">Portfolio is already aligned within tolerance.</Alert>
              ) : (
                <TableContainer sx={{ borderRadius: 3, border: `1px solid ${theme.palette.divider}` }}>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>Symbol</TableCell>
                        <TableCell>Action</TableCell>
                        <TableCell align="right">Amount (CHF)</TableCell>
                        <TableCell align="right">Current %</TableCell>
                        <TableCell align="right">Target %</TableCell>
                        <TableCell align="right">CHF 5 Fee Drag</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {rebalPlan.orders!.map((o) => {
                        const feePct = o.trade_amount_chf > 0 ? (5.0 / o.trade_amount_chf) * 100 : 0;
                        return (
                          <TableRow key={o.symbol}>
                            <TableCell sx={{ fontWeight: 700 }}>{o.symbol}</TableCell>
                            <TableCell>
                              <Chip
                                size="small"
                                label={o.action}
                                sx={{
                                  bgcolor:
                                    o.action === 'BUY' ? theme.palette.profit.bg : theme.palette.loss.bg,
                                  color:
                                    o.action === 'BUY' ? theme.palette.profit.main : theme.palette.loss.main,
                                  fontWeight: 700,
                                }}
                              />
                            </TableCell>
                            <TableCell align="right" className="tabular-nums">
                              {formatChf(o.trade_amount_chf, 0)}
                            </TableCell>
                            <TableCell align="right" className="tabular-nums">
                              {formatPercent(o.current_pct, 1)}
                            </TableCell>
                            <TableCell align="right" className="tabular-nums">
                              {formatPercent(o.target_pct, 1)}
                            </TableCell>
                            <TableCell
                              align="right"
                              className="tabular-nums"
                              sx={{
                                fontWeight: 600,
                                color:
                                  feePct > 0.5 ? theme.palette.warningTone.main : theme.palette.profit.main,
                              }}
                            >
                              {formatPercent(feePct, 2)}
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                </TableContainer>
              )}
            </Box>
          )}
        </CardContent>
      </Card>

      {/* What-If Trade Modeler */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1.5, mb: 2 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <TuneRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                What-If Trade Modeler
              </Typography>
            </Box>
            <Box sx={{ display: 'flex', gap: 1 }}>
              <Button
                size="small"
                variant="outlined"
                startIcon={<AddRoundedIcon />}
                onClick={() => setTradeLegs((prev) => [...prev, { action: 'buy', symbol: '', amount_chf: 500 }])}
              >
                Add Leg
              </Button>
              <Button
                variant="contained"
                startIcon={modelBusy ? <CircularProgress size={16} color="inherit" /> : <PlayArrowRoundedIcon />}
                disabled={modelBusy}
                onClick={handleModelScenario}
              >
                Model Impact
              </Button>
            </Box>
          </Box>

          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.25 }}>
            {tradeLegs.map((leg, idx) => (
              <Box
                key={idx}
                sx={{
                  display: 'grid',
                  gridTemplateColumns: { xs: '100px 1fr 120px 40px', sm: '120px 220px 160px 40px' },
                  gap: 1.5,
                  alignItems: 'center',
                }}
              >
                <FormControl size="small">
                  <InputLabel>Action</InputLabel>
                  <Select
                    label="Action"
                    value={leg.action}
                    onChange={(e) =>
                      setTradeLegs((prev) =>
                        prev.map((item, i) => (i === idx ? { ...item, action: e.target.value as 'buy' | 'sell' } : item)),
                      )
                    }
                  >
                    <MenuItem value="buy">BUY</MenuItem>
                    <MenuItem value="sell">SELL</MenuItem>
                  </Select>
                </FormControl>
                <TextField
                  size="small"
                  label="Symbol"
                  placeholder="e.g. CHSPI, NESN"
                  value={leg.symbol}
                  onChange={(e) =>
                    setTradeLegs((prev) =>
                      prev.map((item, i) => (i === idx ? { ...item, symbol: e.target.value.toUpperCase() } : item)),
                    )
                  }
                />
                <TextField
                  size="small"
                  type="number"
                  label="Amount (CHF)"
                  inputProps={{ min: 0, step: 50 }}
                  value={leg.amount_chf}
                  onChange={(e) =>
                    setTradeLegs((prev) =>
                      prev.map((item, i) => (i === idx ? { ...item, amount_chf: Number(e.target.value) || 0 } : item)),
                    )
                  }
                />
                <IconButton
                  size="small"
                  color="error"
                  disabled={tradeLegs.length <= 1}
                  onClick={() => setTradeLegs((prev) => prev.filter((_, i) => i !== idx))}
                  aria-label="Remove trade leg"
                >
                  <DeleteOutlineRoundedIcon fontSize="small" />
                </IconButton>
              </Box>
            ))}
          </Box>

          {modelResult && (
            <Box sx={{ mt: 2.5, display: 'flex', flexDirection: 'column', gap: 2 }}>
              {modelResult.error ? (
                <Alert severity="info">{modelResult.error}</Alert>
              ) : (
                <>
                  <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' }, gap: 1.5 }}>
                    <Box sx={{ p: 1.75, borderRadius: 2.5, bgcolor: theme.palette.m3.surfaceContainer }}>
                      <Typography variant="caption" color="text.secondary">Invested (Before → After)</Typography>
                      <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.25 }}>
                        {formatChf(modelResult.current_portfolio?.invested_value, 0)} → {formatChf(modelResult.projected_portfolio?.invested_value, 0)}
                      </Typography>
                    </Box>
                    <Box sx={{ p: 1.75, borderRadius: 2.5, bgcolor: theme.palette.m3.surfaceContainer }}>
                      <Typography variant="caption" color="text.secondary">Cash (Before → After)</Typography>
                      <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.25 }}>
                        {formatChf(modelResult.current_portfolio?.cash_chf, 0)} → {formatChf(modelResult.projected_portfolio?.cash_chf, 0)}
                      </Typography>
                    </Box>
                    <Box sx={{ p: 1.75, borderRadius: 2.5, bgcolor: theme.palette.m3.surfaceContainer }}>
                      <Typography variant="caption" color="text.secondary">Est. Fees &amp; Conc. Risk</Typography>
                      <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.25 }}>
                        {formatChf(modelResult.impact_summary?.estimated_transaction_costs)} · {modelResult.risk_metrics?.concentration_risk ?? '—'}
                      </Typography>
                    </Box>
                    <Box sx={{ p: 1.75, borderRadius: 2.5, bgcolor: theme.palette.m3.surfaceContainer }}>
                      <Typography variant="caption" color="text.secondary">Diversification Score</Typography>
                      <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.25 }}>
                        {modelResult.risk_metrics?.diversification_score?.toFixed(1) ?? '0.0'} / 100
                      </Typography>
                    </Box>
                  </Box>

                  {modelResult.projected_portfolio?.holdings && (
                    <TableContainer sx={{ borderRadius: 3, border: `1px solid ${theme.palette.divider}` }}>
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell>Symbol</TableCell>
                            <TableCell align="right">Projected Value (CHF)</TableCell>
                            <TableCell align="right">Projected Weight %</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {Object.values(modelResult.projected_portfolio.holdings)
                            .sort((a, b) => b.value_chf - a.value_chf)
                            .map((h) => (
                              <TableRow key={h.symbol}>
                                <TableCell sx={{ fontWeight: 700 }}>{h.symbol}</TableCell>
                                <TableCell align="right" className="tabular-nums">{formatChf(h.value_chf, 0)}</TableCell>
                                <TableCell align="right" className="tabular-nums">{formatPercent(h.percentage, 1)}</TableCell>
                              </TableRow>
                            ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  )}
                </>
              )}
            </Box>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};
