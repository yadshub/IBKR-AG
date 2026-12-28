import React, { useMemo, useState } from 'react';
import {
  Box,
  Card,
  CardActionArea,
  CardContent,
  Chip,
  InputAdornment,
  LinearProgress,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
  useTheme,
} from '@mui/material';
import SearchIcon from '@mui/icons-material/Search';
import GridViewRoundedIcon from '@mui/icons-material/GridViewRounded';
import TableRowsRoundedIcon from '@mui/icons-material/TableRowsRounded';
import TrendingUpRoundedIcon from '@mui/icons-material/TrendingUpRounded';
import TrendingDownRoundedIcon from '@mui/icons-material/TrendingDownRounded';
import InboxRoundedIcon from '@mui/icons-material/InboxRounded';
import { useNavigate } from 'react-router-dom';
import type { ColumnDef } from '@tanstack/react-table';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { DataTable } from '../components/DataTable';
import { formatChf, formatMoney, formatPercent } from '../utils/format';
import { EMPTY_POSITIONS, type Position } from '../types/portfolio';

export const PositionsPage: React.FC = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  const portfolioData = usePortfolioStore((s) => s.portfolioData);
  const positions = portfolioData?.positions ?? EMPTY_POSITIONS;

  const [query, setQuery] = useState('');
  const [viewMode, setViewMode] = useState<'grid' | 'table'>('grid');

  const costBasis = positions.reduce(
    (sum, p) => sum + Number(p['Average Cost'] || 0) * Number(p.Position || 0),
    0,
  );
  const marketValueTotal = positions.reduce((sum, p) => sum + Number(p['Market Value'] || 0), 0);
  const totalPnl =
    portfolioData?.account?.unrealized_pnl !== undefined
      ? Number(portfolioData.account.unrealized_pnl)
      : marketValueTotal - costBasis;
  const returnPct = costBasis > 0 ? (totalPnl / costBasis) * 100 : 0;

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return positions;
    return positions.filter(
      (p) =>
        p.Symbol.toLowerCase().includes(q) ||
        String(p.CorporateName || p.Description || '').toLowerCase().includes(q),
    );
  }, [positions, query]);

  const tableColumns = useMemo<ColumnDef<Position, unknown>[]>(
    () => [
      {
        accessorKey: 'Symbol',
        header: 'Symbol',
        cell: (info) => (
          <Typography
            variant="body2"
            sx={{ fontWeight: 700, cursor: 'pointer', color: theme.palette.primary.main }}
            onClick={() => navigate(`/position-chat?symbol=${encodeURIComponent(String(info.getValue()))}`)}
          >
            {String(info.getValue())}
          </Typography>
        ),
      },
      {
        id: 'name',
        header: 'Company',
        accessorFn: (row) => row.CorporateName || row.Description || row.Symbol,
      },
      {
        accessorKey: 'Position',
        header: 'Qty',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{Number(info.getValue()).toLocaleString('de-CH')}</span>,
      },
      {
        accessorKey: 'Average Cost',
        header: 'Avg Cost',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{Number(info.getValue() || 0).toFixed(2)}</span>,
      },
      {
        accessorKey: 'Market Price',
        header: 'Price',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{Number(info.getValue() || 0).toFixed(2)}</span>,
      },
      {
        accessorKey: 'Market Value',
        header: 'Market Value',
        meta: { align: 'right' },
        cell: (info) => (
          <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 600 }}>
            {formatMoney(Number(info.getValue() || 0), info.row.original.Currency || 'CHF')}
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
              {formatMoney(val, info.row.original.Currency || 'CHF')}
            </Typography>
          );
        },
      },
      {
        id: 'allocation',
        header: 'Weight',
        meta: { align: 'right' },
        accessorFn: (row) => (marketValueTotal > 0 ? (Number(row['Market Value'] || 0) / marketValueTotal) * 100 : 0),
        cell: (info) => <span className="tabular-nums">{formatPercent(Number(info.getValue()), 1)}</span>,
      },
    ],
    [marketValueTotal, navigate, theme.palette.loss.main, theme.palette.primary.main, theme.palette.profit.main],
  );

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* Summary Strip */}
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' },
          gap: 2,
        }}
      >
        {[
          { label: 'Total Invested', value: formatChf(costBasis), color: undefined },
          { label: 'Current Value', value: formatChf(marketValueTotal), color: undefined },
          {
            label: 'Total Unrealized P&L',
            value: formatChf(totalPnl),
            color: totalPnl >= 0 ? theme.palette.profit.main : theme.palette.loss.main,
          },
          {
            label: 'Return %',
            value: formatPercent(returnPct, 2, true),
            color: returnPct >= 0 ? theme.palette.profit.main : theme.palette.loss.main,
          },
        ].map((kpi) => (
          <Card key={kpi.label} sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
            <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
              <Typography variant="caption" color="text.secondary">
                {kpi.label}
              </Typography>
              <Typography
                variant="h6"
                className="tabular-nums"
                sx={{ fontWeight: 700, mt: 0.25, color: kpi.color }}
              >
                {kpi.value}
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Box>

      {/* Toolbar */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 2, flexWrap: 'wrap' }}>
        <TextField
          size="small"
          placeholder="Filter by symbol or company..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          sx={{ minWidth: { xs: '100%', sm: 280 } }}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon fontSize="small" />
                </InputAdornment>
              ),
            },
          }}
        />
        <ToggleButtonGroup
          size="small"
          exclusive
          value={viewMode}
          onChange={(_, v) => v && setViewMode(v)}
        >
          <ToggleButton value="grid" aria-label="Card grid view">
            <GridViewRoundedIcon fontSize="small" sx={{ mr: 0.75 }} /> Cards
          </ToggleButton>
          <ToggleButton value="table" aria-label="Table view">
            <TableRowsRoundedIcon fontSize="small" sx={{ mr: 0.75 }} /> Table
          </ToggleButton>
        </ToggleButtonGroup>
      </Box>

      {/* Positions Display */}
      {positions.length === 0 ? (
        <Card>
          <CardContent sx={{ py: 7, textAlign: 'center', color: 'text.secondary' }}>
            <InboxRoundedIcon sx={{ fontSize: 40, opacity: 0.5, mb: 1 }} />
            <Typography variant="body1" sx={{ fontWeight: 500 }}>
              No positions loaded
            </Typography>
            <Typography variant="body2">
              Connect to IBKR using the button in the top bar to stream live positions.
            </Typography>
          </CardContent>
        </Card>
      ) : viewMode === 'table' ? (
        <DataTable data={filtered} columns={tableColumns} initialSorting={[{ id: 'Market Value', desc: true }]} />
      ) : (
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', xl: 'repeat(3, 1fr)' },
            gap: 2,
          }}
        >
          {filtered.map((p) => {
            const mv = Number(p['Market Value'] || 0);
            const pnl = Number(p['Unrealized PnL'] || 0);
            const ccy = p.Currency || 'CHF';
            const weight = marketValueTotal > 0 ? (mv / marketValueTotal) * 100 : 0;
            const name = String(p.CorporateName || p.Description || '');
            const invested = Number(p['Average Cost'] || 0) * Number(p.Position || 0);
            const isPos = pnl >= 0;

            return (
              <Card
                key={p.Symbol}
                sx={{
                  borderLeft: `4px solid ${isPos ? theme.palette.profit.main : theme.palette.loss.main}`,
                  transition: 'transform 0.15s ease, box-shadow 0.15s ease',
                  '&:hover': { transform: 'translateY(-2px)', boxShadow: 3 },
                }}
              >
                <CardActionArea
                  onClick={() => navigate(`/position-chat?symbol=${encodeURIComponent(p.Symbol)}`)}
                  sx={{ p: 2.25 }}
                >
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 1, mb: 1.5 }}>
                    <Box sx={{ minWidth: 0 }}>
                      <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                        {p.Symbol}
                      </Typography>
                      {name && name.toUpperCase() !== p.Symbol.toUpperCase() && (
                        <Typography variant="caption" color="text.secondary" noWrap display="block">
                          {name}
                        </Typography>
                      )}
                      <Typography variant="caption" sx={{ color: theme.palette.m3.outline }}>
                        {Number(p.Position).toLocaleString('de-CH')} shares
                      </Typography>
                    </Box>
                    <Box sx={{ textAlign: 'right', flexShrink: 0 }}>
                      <Typography variant="subtitle1" className="tabular-nums" sx={{ fontWeight: 700 }}>
                        {formatMoney(mv, ccy)}
                      </Typography>
                      <Chip
                        size="small"
                        icon={isPos ? <TrendingUpRoundedIcon fontSize="small" /> : <TrendingDownRoundedIcon fontSize="small" />}
                        label={formatMoney(Math.abs(pnl), ccy)}
                        className="tabular-nums"
                        sx={{
                          mt: 0.35,
                          height: 22,
                          fontSize: '0.72rem',
                          bgcolor: isPos ? theme.palette.profit.bg : theme.palette.loss.bg,
                          color: isPos ? theme.palette.profit.main : theme.palette.loss.main,
                        }}
                      />
                    </Box>
                  </Box>

                  <Box
                    sx={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(3, 1fr)',
                      gap: 1,
                      pt: 1.5,
                      borderTop: `1px solid ${theme.palette.divider}`,
                    }}
                  >
                    <Box>
                      <Typography variant="caption" color="text.secondary">
                        Avg Price
                      </Typography>
                      <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 500 }}>
                        {Number(p['Average Cost'] || 0).toFixed(2)}
                      </Typography>
                    </Box>
                    <Box sx={{ textAlign: 'center' }}>
                      <Typography variant="caption" color="text.secondary">
                        Invested
                      </Typography>
                      <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 500 }}>
                        {formatMoney(invested, ccy, 0)}
                      </Typography>
                    </Box>
                    <Box sx={{ textAlign: 'right' }}>
                      <Typography variant="caption" color="text.secondary">
                        Current
                      </Typography>
                      <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 500 }}>
                        {Number(p['Market Price'] || 0).toFixed(2)}
                      </Typography>
                    </Box>
                  </Box>

                  <Box sx={{ mt: 1.75 }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                      <Typography variant="caption" color="text.secondary">
                        Allocation
                      </Typography>
                      <Typography variant="caption" className="tabular-nums" sx={{ fontWeight: 600 }}>
                        {formatPercent(weight, 1)}
                      </Typography>
                    </Box>
                    <LinearProgress variant="determinate" value={Math.min(100, Math.max(0, weight))} />
                  </Box>
                </CardActionArea>
              </Card>
            );
          })}
        </Box>
      )}
    </Box>
  );
};
