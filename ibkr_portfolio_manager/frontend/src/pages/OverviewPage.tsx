import React, { useEffect, useMemo, useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Chip,
  Divider,
  IconButton,
  Link,
  List,
  ListItem,
  Skeleton,
  ToggleButton,
  ToggleButtonGroup,
  Tooltip,
  Typography,
  useTheme,
} from '@mui/material';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import TrendingUpRoundedIcon from '@mui/icons-material/TrendingUpRounded';
import TrendingDownRoundedIcon from '@mui/icons-material/TrendingDownRounded';
import NewspaperRoundedIcon from '@mui/icons-material/NewspaperRounded';
import ShowChartRoundedIcon from '@mui/icons-material/ShowChartRounded';
import AccountBalanceRoundedIcon from '@mui/icons-material/AccountBalanceRounded';
import AccountBalanceWalletRoundedIcon from '@mui/icons-material/AccountBalanceWalletRounded';
import SavingsRoundedIcon from '@mui/icons-material/SavingsRounded';
import PaidRoundedIcon from '@mui/icons-material/PaidRounded';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { api } from '../services/api';
import { socketActions } from '../services/socket';
import { formatChf, formatSignedMoney } from '../utils/format';
import { EMPTY_POSITIONS, type WholeWalletSnapshot } from '../types/portfolio';

type RangeKey = '3M' | '6M' | '1Y' | 'ALL';

export const OverviewPage: React.FC = () => {
  const theme = useTheme();
  const portfolioData = usePortfolioStore((s) => s.portfolioData);
  const history = usePortfolioStore((s) => s.history);
  const news = usePortfolioStore((s) => s.news);
  const newsLoading = usePortfolioStore((s) => s.newsLoading);
  const lastUpdatedAt = usePortfolioStore((s) => s.lastUpdatedAt);
  const fxUpdatedAt = usePortfolioStore((s) => s.fxMeta?.updated_at);
  const portfolioTimestamp = portfolioData?.timestamp;

  const [interval, setIntervalMode] = useState<'daily' | 'monthly'>('monthly');
  const [range, setRange] = useState<RangeKey>('ALL');
  const [wallet, setWallet] = useState<WholeWalletSnapshot | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getWealthOverview()
      .then((res) => {
        if (active && res.success && res.data) setWallet(res.data);
      })
      .catch(() => {
        // Keep fallback IBKR + manual total when wealth overview is unavailable
      });
    return () => {
      active = false;
    };
  }, [fxUpdatedAt, portfolioTimestamp]);

  const account = portfolioData?.account;
  const positions = portfolioData?.positions ?? EMPTY_POSITIONS;

  const ibkrValue =
    account?.ibkr_total_value !== undefined
      ? Number(account.ibkr_total_value)
      : Number(account?.total_value ?? 0);
  const manualValue =
    wallet?.totals?.manual_total_chf ?? Number(portfolioData?.manual_assets?.total_value_chf ?? 0);
  const netWorth = wallet?.totals?.total_net_worth_chf ?? ibkrValue + manualValue;
  const investedValue = positions.reduce(
    (sum, p) => sum + Number(p['Average Cost'] || 0) * Number(p.Position || 0),
    0,
  );
  const unrealizedPnl = Number(account?.unrealized_pnl ?? 0);
  const dailyPnl = Number(account?.daily_pnl ?? 0);
  const cashAvailable = Number(account?.total_cash ?? 0);

  const chartData = useMemo(() => {
    const sorted = [...history]
      .filter((p) => Number.isFinite(Number(p.value)) && p.date)
      .sort((a, b) => a.date.localeCompare(b.date));

    let filtered = sorted;
    if (range !== 'ALL' && sorted.length > 0) {
      const monthsBack = range === '3M' ? 3 : range === '6M' ? 6 : 12;
      const cutoff = new Date();
      cutoff.setMonth(cutoff.getMonth() - monthsBack);
      const cutoffStr = cutoff.toISOString().slice(0, 10);
      filtered = sorted.filter((p) => p.date >= cutoffStr);
    }

    if (interval === 'monthly') {
      const byMonth = new Map<string, { label: string; value: number }>();
      for (const p of filtered) {
        const key = p.date.slice(0, 7);
        byMonth.set(key, { label: key, value: Number(p.value) });
      }
      return Array.from(byMonth.values());
    }

    return filtered.map((p) => ({ label: p.date.slice(5), value: Number(p.value) }));
  }, [history, interval, range]);

  const breakdownCards = [
    {
      label: 'IBKR Portfolio',
      value: formatChf(ibkrValue),
      icon: <AccountBalanceRoundedIcon fontSize="small" color="primary" />,
    },
    {
      label: 'Manual Assets',
      value: formatChf(manualValue),
      icon: <AccountBalanceWalletRoundedIcon fontSize="small" color="secondary" />,
    },
    {
      label: 'Invested Cost Basis',
      value: formatChf(investedValue),
      icon: <SavingsRoundedIcon fontSize="small" sx={{ color: theme.palette.tertiary.main }} />,
    },
    {
      label: 'Cash Available',
      value: formatChf(cashAvailable),
      icon: <PaidRoundedIcon fontSize="small" sx={{ color: theme.palette.profit.main }} />,
    },
  ];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* Hero Net Worth Band */}
      <Card
        sx={{
          bgcolor: theme.palette.m3.primaryContainer,
          color: theme.palette.m3.onPrimaryContainer,
          border: 'none',
        }}
      >
        <CardContent sx={{ p: { xs: 2.5, sm: 3.5 } }}>
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: { xs: 'flex-start', sm: 'center' },
              flexDirection: { xs: 'column', sm: 'row' },
              gap: 2,
            }}
          >
            <Box>
              <Typography variant="body2" sx={{ opacity: 0.85, fontWeight: 500 }}>
                Total Net Worth (IBKR + Manual Assets)
              </Typography>
              <Typography
                variant="h3"
                className="tabular-nums"
                sx={{ fontWeight: 700, mt: 0.5, fontSize: { xs: '2rem', sm: '2.5rem' } }}
              >
                {formatChf(netWorth)}
              </Typography>
              {wallet?.totals && (
                <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mt: 1 }}>
                  <Chip
                    size="small"
                    label={`Investable: ${formatChf(wallet.totals.investable_wealth_chf)}`}
                    className="tabular-nums"
                    sx={{
                      bgcolor: 'rgba(255, 255, 255, 0.16)',
                      color: theme.palette.m3.onPrimaryContainer,
                      fontWeight: 600,
                    }}
                  />
                  <Chip
                    size="small"
                    label={`Ring-Fenced: ${formatChf(wallet.totals.ring_fenced_chf)}`}
                    className="tabular-nums"
                    sx={{
                      bgcolor: 'rgba(255, 255, 255, 0.12)',
                      color: theme.palette.m3.onPrimaryContainer,
                      fontWeight: 600,
                    }}
                  />
                </Box>
              )}
              {lastUpdatedAt && (
                <Typography variant="caption" sx={{ opacity: 0.72, display: 'block', mt: 0.5 }}>
                  Last updated {lastUpdatedAt}
                </Typography>
              )}
            </Box>

            <Box sx={{ display: 'flex', gap: 1.5, flexWrap: 'wrap' }}>
              <Chip
                icon={
                  unrealizedPnl >= 0 ? (
                    <TrendingUpRoundedIcon fontSize="small" />
                  ) : (
                    <TrendingDownRoundedIcon fontSize="small" />
                  )
                }
                label={`Unrealized: ${formatSignedMoney(unrealizedPnl)}`}
                className="tabular-nums"
                sx={{
                  bgcolor:
                    unrealizedPnl >= 0 ? theme.palette.profit.bg : theme.palette.loss.bg,
                  color:
                    unrealizedPnl >= 0 ? theme.palette.profit.main : theme.palette.loss.main,
                  fontWeight: 600,
                  height: 36,
                }}
              />
              <Chip
                icon={
                  dailyPnl >= 0 ? (
                    <TrendingUpRoundedIcon fontSize="small" />
                  ) : (
                    <TrendingDownRoundedIcon fontSize="small" />
                  )
                }
                label={`Daily: ${formatSignedMoney(dailyPnl)}`}
                className="tabular-nums"
                sx={{
                  bgcolor: dailyPnl >= 0 ? theme.palette.profit.bg : theme.palette.loss.bg,
                  color: dailyPnl >= 0 ? theme.palette.profit.main : theme.palette.loss.main,
                  fontWeight: 600,
                  height: 36,
                }}
              />
            </Box>
          </Box>
        </CardContent>
      </Card>

      {/* Secondary KPI Strip */}
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', lg: 'repeat(4, 1fr)' },
          gap: 2,
        }}
      >
        {breakdownCards.map((card) => (
          <Card key={card.label} sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
            <CardContent sx={{ p: 2.25, '&:last-child': { pb: 2.25 } }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 500 }}>
                  {card.label}
                </Typography>
                {card.icon}
              </Box>
              <Typography variant="h6" className="tabular-nums" sx={{ fontWeight: 700 }}>
                {card.value}
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Box>

      {/* Split Row: Performance Chart + Market News */}
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', lg: '7fr 5fr' },
          gap: 2.5,
        }}
      >
        {/* Performance Chart */}
        <Card>
          <CardContent sx={{ p: 2.5 }}>
            <Box
              sx={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: 1.5,
                flexWrap: 'wrap',
                mb: 2,
              }}
            >
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <ShowChartRoundedIcon color="primary" />
                <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                  Portfolio Performance
                </Typography>
              </Box>

              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                <ToggleButtonGroup
                  size="small"
                  exclusive
                  value={interval}
                  onChange={(_, val) => val && setIntervalMode(val)}
                >
                  <ToggleButton value="daily" sx={{ px: 1.5, py: 0.25, fontSize: '0.75rem' }}>
                    Daily
                  </ToggleButton>
                  <ToggleButton value="monthly" sx={{ px: 1.5, py: 0.25, fontSize: '0.75rem' }}>
                    Monthly
                  </ToggleButton>
                </ToggleButtonGroup>

                <ToggleButtonGroup
                  size="small"
                  exclusive
                  value={range}
                  onChange={(_, val) => val && setRange(val)}
                >
                  {(['3M', '6M', '1Y', 'ALL'] as RangeKey[]).map((k) => (
                    <ToggleButton key={k} value={k} sx={{ px: 1.25, py: 0.25, fontSize: '0.75rem' }}>
                      {k}
                    </ToggleButton>
                  ))}
                </ToggleButtonGroup>

                <Tooltip title="Reload history">
                  <IconButton size="small" onClick={() => socketActions.requestHistory()}>
                    <RefreshRoundedIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              </Box>
            </Box>

            <Box sx={{ width: '100%', height: 320 }}>
              {chartData.length === 0 ? (
                <Box
                  sx={{
                    height: '100%',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: 'text.secondary',
                  }}
                >
                  <Typography variant="body2">
                    No historical NAV data loaded yet. Import an IBKR Flex XML or connect live.
                  </Typography>
                </Box>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                    <defs>
                      <linearGradient id="navAreaGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor={theme.palette.primary.main} stopOpacity={0.35} />
                        <stop offset="95%" stopColor={theme.palette.primary.main} stopOpacity={0.02} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke={theme.palette.divider} vertical={false} />
                    <XAxis
                      dataKey="label"
                      tick={{ fill: theme.palette.text.secondary, fontSize: 11 }}
                      axisLine={{ stroke: theme.palette.divider }}
                      tickLine={false}
                    />
                    <YAxis
                      tick={{ fill: theme.palette.text.secondary, fontSize: 11 }}
                      axisLine={false}
                      tickLine={false}
                      width={64}
                      tickFormatter={(v) => {
                        const n = Number(v);
                        if (n === 0) return '0';
                        if (Math.abs(n) < 1000) return String(Math.round(n));
                        if (Math.abs(n) < 10000) return `${(n / 1000).toFixed(1)}k`;
                        return `${Math.round(n / 1000)}k`;
                      }}
                    />
                    <RechartsTooltip
                      contentStyle={{
                        backgroundColor: theme.palette.m3.surfaceContainerHigh,
                        border: `1px solid ${theme.palette.divider}`,
                        borderRadius: 12,
                        color: theme.palette.text.primary,
                      }}
                      formatter={(val: number) => [formatChf(val), 'Portfolio Value']}
                    />
                    <Area
                      type="monotone"
                      dataKey="value"
                      stroke={theme.palette.primary.main}
                      strokeWidth={2.5}
                      fillOpacity={1}
                      fill="url(#navAreaGrad)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              )}
            </Box>
          </CardContent>
        </Card>

        {/* Market News */}
        <Card sx={{ display: 'flex', flexDirection: 'column' }}>
          <CardContent sx={{ p: 2.5, flex: 1, display: 'flex', flexDirection: 'column' }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1.5 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <NewspaperRoundedIcon color="primary" />
                <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                  Market News
                </Typography>
              </Box>
              <Tooltip title="Refresh news">
                <IconButton size="small" onClick={() => socketActions.requestNews()}>
                  <RefreshRoundedIcon fontSize="small" />
                </IconButton>
              </Tooltip>
            </Box>

            <Box sx={{ flex: 1, maxHeight: 325, overflowY: 'auto', pr: 0.5 }}>
              {newsLoading && news.length === 0 ? (
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
                  {[0, 1, 2, 3].map((i) => (
                    <Box key={i}>
                      <Skeleton variant="text" width="90%" height={22} />
                      <Skeleton variant="text" width="60%" height={16} />
                    </Box>
                  ))}
                </Box>
              ) : news.length === 0 ? (
                <Typography variant="body2" color="text.secondary" sx={{ py: 4, textAlign: 'center' }}>
                  No headlines available right now.
                </Typography>
              ) : (
                <List disablePadding>
                  {news.slice(0, 12).map((item, idx) => (
                    <React.Fragment key={`${item.title}-${idx}`}>
                      {idx > 0 && <Divider component="li" sx={{ my: 1 }} />}
                      <ListItem disableGutters sx={{ display: 'block', py: 0.5 }}>
                        {item.link && item.link !== '#' ? (
                          <Link
                            href={item.link}
                            target="_blank"
                            rel="noopener noreferrer"
                            underline="hover"
                            sx={{ color: theme.palette.text.primary, fontWeight: 500, fontSize: '0.88rem' }}
                          >
                            {item.title}
                          </Link>
                        ) : (
                          <Typography variant="body2" sx={{ fontWeight: 500 }}>
                            {item.title}
                          </Typography>
                        )}
                        {item.summary && (
                          <Typography
                            variant="caption"
                            color="text.secondary"
                            sx={{
                              display: '-webkit-box',
                              WebkitLineClamp: 2,
                              WebkitBoxOrient: 'vertical',
                              overflow: 'hidden',
                              mt: 0.35,
                            }}
                          >
                            {item.summary}
                          </Typography>
                        )}
                        {(item.source || item.published) && (
                          <Typography variant="caption" sx={{ color: theme.palette.m3.outline, display: 'block', mt: 0.25 }}>
                            {[item.source, item.published].filter(Boolean).join(' · ')}
                          </Typography>
                        )}
                      </ListItem>
                    </React.Fragment>
                  ))}
                </List>
              )}
            </Box>
          </CardContent>
        </Card>
      </Box>
    </Box>
  );
};
