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
  InputLabel,
  LinearProgress,
  MenuItem,
  Select,
  Switch,
  TextField,
  Typography,
  useTheme,
} from '@mui/material';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import SavingsRoundedIcon from '@mui/icons-material/SavingsRounded';
import PublicRoundedIcon from '@mui/icons-material/PublicRounded';
import LayersRoundedIcon from '@mui/icons-material/LayersRounded';
import FlagRoundedIcon from '@mui/icons-material/FlagRounded';
import TuneRoundedIcon from '@mui/icons-material/TuneRounded';
import SaveRoundedIcon from '@mui/icons-material/SaveRounded';
import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import type { ColumnDef } from '@tanstack/react-table';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { DataTable } from '../components/DataTable';
import { formatChf, formatPercent } from '../utils/format';
import type { GoalsProgressResponse, LookthroughCompanyRow, WholeWalletSnapshot } from '../types/portfolio';

const DONUT_COLORS = ['#1A4B84', '#006874', '#7C5800', '#1B7A43', '#6750A4', '#BA1A1A', '#4FD8EB', '#F2BF6D'];

function mapToChartData(obj: Record<string, number> | undefined) {
  return Object.entries(obj ?? {})
    .map(([name, value]) => ({ name, value: Number(value) }))
    .filter((d) => d.value > 0)
    .sort((a, b) => b.value - a.value);
}

export const WealthGoalsPage: React.FC = () => {
  const theme = useTheme();
  const showToast = usePortfolioStore((s) => s.showToast);
  const fxUpdatedAt = usePortfolioStore((s) => s.fxMeta?.updated_at);

  const [snapshot, setSnapshot] = useState<WholeWalletSnapshot | null>(null);
  const [goalsData, setGoalsData] = useState<GoalsProgressResponse | null>(null);
  const [loading, setLoading] = useState(true);

  // Pillar 3a form
  const [p3aProvider, setP3aProvider] = useState('VIAC');
  const [p3aAmount, setP3aAmount] = useState('');
  const [p3aMode, setP3aMode] = useState<'add' | 'set'>('add');
  const [p3aBusy, setP3aBusy] = useState(false);

  // Wealth profile form
  const [wpAge, setWpAge] = useState(36);
  const [wpRetAge, setWpRetAge] = useState(65);
  const [wpCanton, setWpCanton] = useState('ZH');
  const [wpMunicipality, setWpMunicipality] = useState('Bonstetten');
  const [wpIbkrMonthly, setWpIbkrMonthly] = useState(500);
  const [wpViacMonthly, setWpViacMonthly] = useState(605);
  const [wpFlatFee, setWpFlatFee] = useState(5);
  const [wpMaxStockPct, setWpMaxStockPct] = useState(15);
  const [wpEfTarget, setWpEfTarget] = useState(30000);
  const [wpEduTarget, setWpEduTarget] = useState(100000);
  const [wpEduYear, setWpEduYear] = useState(2041);
  const [wpRetTarget, setWpRetTarget] = useState(500000);
  const [wpRetYear, setWpRetYear] = useState(2055);
  const [wpRetLoc, setWpRetLoc] = useState('open_ch_or_india');
  const [wpBusy, setWpBusy] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [ov, prof, gl] = await Promise.all([
        api.getWealthOverview(),
        api.getWealthProfile(),
        api.getGoals().catch(() => null),
      ]);
      if (ov.success) setSnapshot(ov.data);
      if (gl?.success) setGoalsData(gl.data);
      if (prof.success && prof.profile) {
        setWpAge(prof.profile.personal?.age ?? 36);
        setWpRetAge(prof.profile.personal?.retirement_age ?? 65);
        setWpCanton(prof.profile.personal?.canton ?? 'ZH');
        setWpMunicipality(prof.profile.personal?.municipality ?? 'Bonstetten');
        setWpIbkrMonthly(prof.profile.cashflow?.ibkr_monthly_contribution_chf ?? 500);
        setWpViacMonthly(prof.profile.cashflow?.viac_monthly_contribution_chf ?? 605);
        setWpFlatFee(prof.profile.execution_rules?.ibkr_flat_commission_chf ?? 5);
        setWpMaxStockPct(prof.profile.execution_rules?.max_single_stock_pct ?? 15);
        setWpEfTarget(prof.profile.milestones?.emergency_fund?.target_chf ?? 30000);
        setWpEduTarget(prof.profile.milestones?.son_education?.target_chf ?? 100000);
        setWpEduYear(prof.profile.milestones?.son_education?.target_year ?? 2041);
        setWpRetTarget(prof.profile.milestones?.retirement?.target_chf ?? 500000);
        setWpRetYear(prof.profile.milestones?.retirement?.target_year ?? 2055);
        setWpRetLoc(prof.profile.personal?.retirement_location ?? 'open_ch_or_india');
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load Wealth & Goals.', 'error');
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadData();
  }, [fxUpdatedAt, loadData]);

  const handlePillar3aSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const amt = parseFloat(p3aAmount);
    if (Number.isNaN(amt) || amt < 0) return;
    setP3aBusy(true);
    try {
      await api.recordPillar3a({ provider: p3aProvider, amount_chf: amt, mode: p3aMode });
      setP3aAmount('');
      showToast('Pillar 3a updated.', 'success');
      await loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Error updating Pillar 3a.', 'error');
    } finally {
      setP3aBusy(false);
    }
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setWpBusy(true);
    try {
      await api.updateWealthProfile({
        personal: {
          age: wpAge,
          retirement_age: wpRetAge,
          canton: wpCanton.trim().toUpperCase() || 'ZH',
          municipality: wpMunicipality.trim() || 'Bonstetten',
          retirement_location: wpRetLoc,
        },
        cashflow: {
          ibkr_monthly_contribution_chf: wpIbkrMonthly,
          viac_monthly_contribution_chf: wpViacMonthly,
        },
        execution_rules: {
          ibkr_flat_commission_chf: wpFlatFee,
          max_single_stock_pct: wpMaxStockPct,
        },
        milestones: {
          emergency_fund: { target_chf: wpEfTarget },
          son_education: { target_chf: wpEduTarget, target_year: wpEduYear },
          retirement: { target_chf: wpRetTarget, target_year: wpRetYear },
        },
      });
      showToast('Wealth profile saved!', 'success');
      await loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to save profile.', 'error');
    } finally {
      setWpBusy(false);
    }
  };

  const handleToggleGoal = async (goalKey: string) => {
    try {
      const res = await api.toggleGoal(goalKey);
      showToast(res.message || 'Goal updated.', 'success');
      await loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to toggle goal.', 'error');
    }
  };

  const companyColumns = useMemo<ColumnDef<LookthroughCompanyRow, unknown>[]>(
    () => [
      {
        accessorKey: 'company',
        header: 'Company',
        cell: (info) => <Typography variant="body2" sx={{ fontWeight: 600 }}>{String(info.getValue())}</Typography>,
      },
      {
        accessorKey: 'direct_chf',
        header: 'Direct (CHF)',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{Number(info.getValue()).toLocaleString('de-CH', { maximumFractionDigits: 0 })}</span>,
      },
      {
        accessorKey: 'direct_pct_ibkr',
        header: 'Direct %',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{formatPercent(Number(info.getValue()), 1)}</span>,
      },
      {
        accessorKey: 'lookthrough_chf',
        header: 'Look-Through (CHF)',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{Number(info.getValue()).toLocaleString('de-CH', { maximumFractionDigits: 0 })}</span>,
      },
      {
        accessorKey: 'lookthrough_pct_ibkr',
        header: 'Effective %',
        meta: { align: 'right' },
        cell: (info) => (
          <Typography
            variant="body2"
            className="tabular-nums"
            sx={{
              fontWeight: 700,
              color: info.row.original.exceeds_cap ? theme.palette.loss.main : 'inherit',
            }}
          >
            {formatPercent(Number(info.getValue()), 1)}
          </Typography>
        ),
      },
      {
        accessorKey: 'exceeds_cap',
        header: 'Status',
        cell: (info) =>
          info.getValue() ? (
            <Chip
              size="small"
              label="Over 15% Cap"
              sx={{ bgcolor: theme.palette.loss.bg, color: theme.palette.loss.main, fontWeight: 600 }}
            />
          ) : (
            <Chip
              size="small"
              label="OK"
              sx={{ bgcolor: theme.palette.profit.bg, color: theme.palette.profit.main, fontWeight: 600 }}
            />
          ),
      },
    ],
    [theme.palette.loss.bg, theme.palette.loss.main, theme.palette.profit.bg, theme.palette.profit.main],
  );

  const renderDonut = (title: string, icon: React.ReactNode, obj: Record<string, number> | undefined) => {
    const data = mapToChartData(obj);
    return (
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1.5 }}>
            {icon}
            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
              {title}
            </Typography>
          </Box>
          {data.length === 0 ? (
            <Box
              sx={{
                minHeight: 220,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                textAlign: 'center',
              }}
            >
              <Typography variant="body2" color="text.secondary">
                No data yet. Add manual assets or connect IBKR.
              </Typography>
            </Box>
          ) : (
            <>
              <Box sx={{ width: '100%', height: 190 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={data} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={48} outerRadius={78} paddingAngle={2}>
                      {data.map((_, i) => (
                        <Cell key={i} fill={DONUT_COLORS[i % DONUT_COLORS.length]} />
                      ))}
                    </Pie>
                    <RechartsTooltip
                      contentStyle={{
                        backgroundColor: theme.palette.m3.surfaceContainerHigh,
                        border: `1px solid ${theme.palette.divider}`,
                        borderRadius: 12,
                      }}
                      formatter={(val: number) => [`${val.toFixed(1)}%`, 'Exposure']}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </Box>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.75, mt: 1 }}>
                {data.map((d, i) => (
                  <Box key={d.name} sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Box sx={{ width: 10, height: 10, borderRadius: '50%', bgcolor: DONUT_COLORS[i % DONUT_COLORS.length] }} />
                      <Typography variant="body2">{d.name}</Typography>
                    </Box>
                    <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 600 }}>
                      {d.value.toFixed(1)}%
                    </Typography>
                  </Box>
                ))}
              </Box>
            </>
          )}
        </CardContent>
      </Card>
    );
  };

  const t = snapshot?.totals;
  const p3a = snapshot?.pillar_3a;
  const comm = snapshot?.commission_efficiency;
  const ms = snapshot?.milestones;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 2 }}>
        <Box>
          <Typography variant="h6" sx={{ fontWeight: 600 }}>
            Whole-Wallet Wealth &amp; Goals
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Combines IBKR, Pillar 3a, Emergency Fund, and Earmarked India assets with look-through exposure.
          </Typography>
        </Box>
        <Button variant="outlined" startIcon={loading ? <CircularProgress size={16} /> : <RefreshRoundedIcon />} onClick={loadData}>
          Refresh
        </Button>
      </Box>

      {/* KPI Strip */}
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', lg: 'repeat(5, 1fr)' },
          gap: 2,
        }}
      >
        {[
          { label: 'Total Net Worth', value: formatChf(t?.total_net_worth_chf) },
          { label: 'Investable Wealth', value: formatChf(t?.investable_wealth_chf) },
          { label: 'Ring-Fenced / Earmarked', value: formatChf(t?.ring_fenced_chf) },
          {
            label: 'IBKR Commission Drag',
            value: formatPercent(comm?.single_ticket_fee_pct ?? 0, 2),
            color: comm?.below_efficiency_threshold ? theme.palette.warningTone.main : theme.palette.profit.main,
          },
          {
            label: 'Pillar 3a YTD',
            value: `${formatChf(p3a?.total_contributed_chf, 0)} / ${(p3a?.annual_limit_chf ?? 7258).toLocaleString('de-CH')}`,
          },
        ].map((k) => (
          <Card key={k.label} sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
            <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
              <Typography variant="caption" color="text.secondary">
                {k.label}
              </Typography>
              <Typography variant="subtitle1" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.25, color: k.color }}>
                {k.value}
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Box>

      {/* Pillar 3a + Currency + Asset Class */}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: 'repeat(3, 1fr)' }, gap: 2.5 }}>
        <Card>
          <CardContent sx={{ p: 2.5 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1.5 }}>
              <SavingsRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Pillar 3a YTD Tracker
              </Typography>
            </Box>

            {p3a ? (
              <Box sx={{ mb: 2 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 0.75 }}>
                  <Typography variant="body2">
                    {p3a.year} ({p3a.pct_filled.toFixed(1)}%)
                  </Typography>
                  <Chip
                    size="small"
                    label={p3a.is_maxed ? 'MAXED' : `CHF ${p3a.remaining_room_chf.toFixed(0)} left`}
                    sx={{
                      bgcolor: p3a.is_maxed ? theme.palette.profit.bg : theme.palette.warningTone.bg,
                      color: p3a.is_maxed ? theme.palette.profit.main : theme.palette.warningTone.main,
                      fontWeight: 700,
                    }}
                  />
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={Math.min(100, Math.max(0, p3a.pct_filled))}
                  color={p3a.is_maxed ? 'success' : 'primary'}
                />
                <Box sx={{ mt: 1.5, display: 'flex', flexDirection: 'column', gap: 0.5 }}>
                  {Object.entries(p3a.by_provider ?? {}).map(([prov, amt]) => (
                    <Box key={prov} sx={{ display: 'flex', justifyContent: 'space-between' }}>
                      <Typography variant="body2" color="text.secondary">
                        {prov}
                      </Typography>
                      <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 600 }}>
                        {formatChf(amt)}
                      </Typography>
                    </Box>
                  ))}
                  <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5 }}>
                    Est. ZH tax savings: {formatChf(p3a.estimated_tax_savings_chf)}
                  </Typography>
                </Box>
              </Box>
            ) : (
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Loading Pillar 3a status...
              </Typography>
            )}

            <Box component="form" onSubmit={handlePillar3aSubmit} sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.25 }}>
              <FormControl size="small">
                <InputLabel>Provider</InputLabel>
                <Select label="Provider" value={p3aProvider} onChange={(e) => setP3aProvider(String(e.target.value))}>
                  <MenuItem value="VIAC">VIAC</MenuItem>
                  <MenuItem value="UBS">UBS</MenuItem>
                </Select>
              </FormControl>
              <TextField
                size="small"
                type="number"
                label="Amount (CHF)"
                inputProps={{ step: '0.01', min: '0' }}
                value={p3aAmount}
                onChange={(e) => setP3aAmount(e.target.value)}
                required
              />
              <FormControl size="small">
                <InputLabel>Mode</InputLabel>
                <Select label="Mode" value={p3aMode} onChange={(e) => setP3aMode(e.target.value as 'add' | 'set')}>
                  <MenuItem value="add">Add Deposit</MenuItem>
                  <MenuItem value="set">Set Total</MenuItem>
                </Select>
              </FormControl>
              <Button type="submit" variant="contained" disabled={p3aBusy}>
                Update 3a
              </Button>
            </Box>
          </CardContent>
        </Card>

        {renderDonut('True Currency Exposure', <PublicRoundedIcon color="primary" />, snapshot?.currency_exposure_pct)}
        {renderDonut('True Asset-Class Exposure', <LayersRoundedIcon sx={{ color: theme.palette.tertiary.main }} />, snapshot?.asset_class_exposure_pct)}
      </Box>

      {/* Look-Through Company Concentration */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
            <SearchRoundedIcon color="primary" />
            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
              Look-Through Company Concentration (IBKR Direct + CHSPI Overlap)
            </Typography>
          </Box>
          <DataTable
            data={snapshot?.lookthrough_companies ?? []}
            columns={companyColumns}
            emptyMessage="Connect IBKR to compute look-through company overlap."
            initialSorting={[{ id: 'lookthrough_pct_ibkr', desc: true }]}
          />
        </CardContent>
      </Card>

      {/* Milestones */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
            <FlagRoundedIcon color="primary" />
            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
              Life Milestones &amp; Goals
            </Typography>
          </Box>
          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', xl: 'repeat(4, 1fr)' }, gap: 2 }}>
            {ms && (
              <>
                <Box sx={{ p: 2, borderRadius: 3, bgcolor: theme.palette.m3.surfaceContainer }}>
                  <Typography variant="caption" color="text.secondary">
                    {ms.emergency_fund.title}
                  </Typography>
                  <Typography variant="subtitle1" className="tabular-nums" sx={{ fontWeight: 700, my: 0.5 }}>
                    {formatChf(ms.emergency_fund.current_chf, 0)} / {formatChf(ms.emergency_fund.target_chf, 0)}
                  </Typography>
                  <LinearProgress variant="determinate" value={Math.min(100, ms.emergency_fund.pct)} sx={{ mb: 0.75 }} />
                  <Typography variant="caption" color="text.secondary">
                    {ms.emergency_fund.is_ring_fenced_tracked
                      ? `${ms.emergency_fund.pct.toFixed(1)}% ring-fenced`
                      : 'Tag emergency savings asset to track'}
                  </Typography>
                </Box>
                <Box sx={{ p: 2, borderRadius: 3, bgcolor: theme.palette.m3.surfaceContainer }}>
                  <Typography variant="caption" color="text.secondary">
                    {ms.son_education.title} ({ms.son_education.target_year})
                  </Typography>
                  <Typography variant="subtitle1" className="tabular-nums" sx={{ fontWeight: 700, my: 0.5 }}>
                    {formatChf(ms.son_education.current_chf, 0)} / {formatChf(ms.son_education.target_chf, 0)}
                  </Typography>
                  <LinearProgress variant="determinate" value={Math.min(100, ms.son_education.pct)} sx={{ mb: 0.75 }} />
                  <Typography variant="caption" color="text.secondary">
                    {ms.son_education.pct.toFixed(1)}% funded
                  </Typography>
                </Box>
                <Box sx={{ p: 2, borderRadius: 3, bgcolor: theme.palette.m3.surfaceContainer }}>
                  <Typography variant="caption" color="text.secondary">
                    {(ms.ulip_maturity.title || '').replace('->', '→')}
                  </Typography>
                  <Typography variant="subtitle1" className="tabular-nums" sx={{ fontWeight: 700, my: 0.5 }}>
                    ~{formatChf(ms.ulip_maturity.tracked_value_chf || ms.ulip_maturity.expected_value_chf_est, 0)}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    Matures {ms.ulip_maturity.maturity_date} ({ms.ulip_maturity.months_remaining ?? '?'} mo left)
                  </Typography>
                </Box>
                <Box sx={{ p: 2, borderRadius: 3, bgcolor: theme.palette.m3.surfaceContainer }}>
                  <Typography variant="caption" color="text.secondary">
                    {ms.retirement.title} ({ms.retirement.target_year})
                  </Typography>
                  <Typography variant="subtitle1" className="tabular-nums" sx={{ fontWeight: 700, my: 0.5 }}>
                    {formatChf(ms.retirement.current_chf, 0)} / {formatChf(ms.retirement.target_chf, 0)}
                  </Typography>
                  <LinearProgress variant="determinate" value={Math.min(100, ms.retirement.pct)} sx={{ mb: 0.75 }} />
                  <Typography variant="caption" color="text.secondary">
                    {ms.retirement.pct.toFixed(1)}% (IBKR + Pillar 3a)
                  </Typography>
                </Box>
              </>
            )}
          </Box>
        </CardContent>
      </Card>

      {/* Retirement Projections & 3-Pillar System */}
      {goalsData && (
        <Card>
          <CardContent sx={{ p: 2.5 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 2 }}>
              Retirement Projections &amp; Swiss 3-Pillar System
            </Typography>
            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '7fr 5fr' }, gap: 3, alignItems: 'center' }}>
              <Box sx={{ width: '100%', height: 240 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={Object.entries(goalsData.projections ?? {}).map(([scenario, vals]) => ({
                      name: `${scenario.charAt(0).toUpperCase() + scenario.slice(1)} (${vals.annual_return})`,
                      Contributions: vals.total_contributions,
                      Growth: vals.growth,
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke={theme.palette.divider} vertical={false} />
                    <XAxis dataKey="name" tick={{ fill: theme.palette.text.secondary, fontSize: 11 }} />
                    <YAxis
                      tick={{ fill: theme.palette.text.secondary, fontSize: 11 }}
                      tickFormatter={(v) => `${Math.round(Number(v) / 1000)}k`}
                    />
                    <RechartsTooltip
                      contentStyle={{
                        backgroundColor: theme.palette.m3.surfaceContainerHigh,
                        border: `1px solid ${theme.palette.divider}`,
                        borderRadius: 12,
                      }}
                      formatter={(val: number) => formatChf(val, 0)}
                    />
                    <Legend />
                    <Bar dataKey="Contributions" stackId="a" fill={theme.palette.primary.main} radius={[0, 0, 0, 0]} />
                    <Bar dataKey="Growth" stackId="a" fill={theme.palette.profit.main} radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </Box>

              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                {Object.entries(goalsData.pillar_system ?? {}).map(([key, pillar]) => (
                  <Box key={key} sx={{ p: 1.5, borderRadius: 2.5, bgcolor: theme.palette.m3.surfaceContainer }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>{pillar.title}</Typography>
                      {pillar.current_balance_chf !== undefined ? (
                        <Typography variant="caption" className="tabular-nums" sx={{ fontWeight: 700 }}>
                          {formatChf(pillar.current_balance_chf, 0)}
                        </Typography>
                      ) : pillar.monthly_allocation !== undefined ? (
                        <Typography variant="caption" className="tabular-nums" sx={{ fontWeight: 700 }}>
                          {formatChf(pillar.monthly_allocation, 0)}/mo
                        </Typography>
                      ) : pillar.estimated_monthly !== undefined ? (
                        <Typography variant="caption" className="tabular-nums" color="text.secondary">
                          ~{formatChf(pillar.estimated_monthly, 0)}/mo
                        </Typography>
                      ) : null}
                    </Box>
                    {pillar.description && (
                      <Typography variant="caption" color="text.secondary">{pillar.description}</Typography>
                    )}
                  </Box>
                ))}
              </Box>
            </Box>

            {Object.keys(goalsData.goals ?? {}).length > 0 && (
              <Box sx={{ mt: 2.5, display: 'grid', gridTemplateColumns: { xs: '1fr', md: 'repeat(2, 1fr)' }, gap: 1.25 }}>
                {Object.entries(goalsData.goals ?? {}).map(([key, g]) => (
                  <Box
                    key={key}
                    sx={{
                      px: 2,
                      py: 1.25,
                      borderRadius: 2.5,
                      border: `1px solid ${theme.palette.divider}`,
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: 1,
                    }}
                  >
                    <Box sx={{ minWidth: 0 }}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }} noWrap>{g.title || key}</Typography>
                      <Typography variant="caption" color="text.secondary" className="tabular-nums">
                        {formatChf(g.current, 0)} / {formatChf(g.target, 0)} · {g.projected_completion || g.timeline || ''}
                      </Typography>
                    </Box>
                    <Switch
                      size="small"
                      checked={g.enabled !== false}
                      onChange={() => handleToggleGoal(key)}
                      inputProps={{ 'aria-label': `Toggle ${g.title || key}` }}
                    />
                  </Box>
                ))}
              </Box>
            )}
          </CardContent>
        </Card>
      )}

      {/* Wealth Profile Settings */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
            <TuneRoundedIcon color="primary" />
            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
              Wealth Profile Settings (Single Source of Truth)
            </Typography>
          </Box>
          {comm?.below_efficiency_threshold && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              At CHF {comm.monthly_contribution_chf}/mo with a CHF {comm.flat_commission_chf} flat fee,
              single-ticket fee drag is {comm.single_ticket_fee_pct.toFixed(2)}%. Batch trades above{' '}
              <strong>{formatChf(comm.recommended_min_ticket_chf, 0)}</strong> to stay under {comm.max_target_fee_pct}%.
            </Alert>
          )}
          <Box
            component="form"
            onSubmit={handleSaveProfile}
            sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', lg: 'repeat(4, 1fr)' }, gap: 2, alignItems: 'center' }}
          >
            <TextField size="small" type="number" label="Age" value={wpAge} onChange={(e) => setWpAge(Number(e.target.value))} inputProps={{ min: 18, max: 90 }} required />
            <TextField size="small" type="number" label="Retirement Age" value={wpRetAge} onChange={(e) => setWpRetAge(Number(e.target.value))} inputProps={{ min: 40, max: 85 }} required />
            <TextField size="small" label="Canton" value={wpCanton} onChange={(e) => setWpCanton(e.target.value)} />
            <TextField size="small" label="Municipality" value={wpMunicipality} onChange={(e) => setWpMunicipality(e.target.value)} />
            <TextField size="small" type="number" label="IBKR Monthly (CHF)" value={wpIbkrMonthly} onChange={(e) => setWpIbkrMonthly(Number(e.target.value))} inputProps={{ step: 10, min: 0 }} required />
            <TextField size="small" type="number" label="VIAC 3a Monthly (CHF)" value={wpViacMonthly} onChange={(e) => setWpViacMonthly(Number(e.target.value))} inputProps={{ step: 10, min: 0 }} required />
            <TextField size="small" type="number" label="IBKR Flat Fee (CHF)" value={wpFlatFee} onChange={(e) => setWpFlatFee(Number(e.target.value))} inputProps={{ step: 0.5, min: 0 }} required />
            <TextField size="small" type="number" label="Max Single Stock (%)" value={wpMaxStockPct} onChange={(e) => setWpMaxStockPct(Number(e.target.value))} inputProps={{ step: 1, min: 1, max: 100 }} required />
            <TextField size="small" type="number" label="Emergency Target (CHF)" value={wpEfTarget} onChange={(e) => setWpEfTarget(Number(e.target.value))} inputProps={{ step: 500, min: 0 }} required />
            <TextField size="small" type="number" label="Education Target (CHF)" value={wpEduTarget} onChange={(e) => setWpEduTarget(Number(e.target.value))} inputProps={{ step: 1000, min: 0 }} />
            <TextField size="small" type="number" label="Education Year" value={wpEduYear} onChange={(e) => setWpEduYear(Number(e.target.value))} inputProps={{ min: 2026, max: 2070 }} />
            <TextField size="small" type="number" label="Retirement Target (CHF)" value={wpRetTarget} onChange={(e) => setWpRetTarget(Number(e.target.value))} inputProps={{ step: 5000, min: 0 }} />
            <TextField size="small" type="number" label="Retirement Year" value={wpRetYear} onChange={(e) => setWpRetYear(Number(e.target.value))} inputProps={{ min: 2026, max: 2080 }} />
            <FormControl size="small">
              <InputLabel>Retirement Location</InputLabel>
              <Select label="Retirement Location" value={wpRetLoc} onChange={(e) => setWpRetLoc(String(e.target.value))}>
                <MenuItem value="open_ch_or_india">Open (CH or India)</MenuItem>
                <MenuItem value="switzerland">Switzerland</MenuItem>
                <MenuItem value="india">India</MenuItem>
              </Select>
            </FormControl>
            <Button type="submit" variant="contained" startIcon={<SaveRoundedIcon />} disabled={wpBusy} sx={{ gridColumn: { sm: 'span 2', lg: 'span 2' } }}>
              Save Profile
            </Button>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};
