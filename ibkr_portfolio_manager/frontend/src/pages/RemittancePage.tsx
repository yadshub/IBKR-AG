import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Select,
  TextField,
  Tooltip,
  Typography,
  useTheme,
} from '@mui/material';
import SendRoundedIcon from '@mui/icons-material/SendRounded';
import HistoryRoundedIcon from '@mui/icons-material/HistoryRounded';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import type { ColumnDef } from '@tanstack/react-table';
import { api } from '../services/api';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { DataTable } from '../components/DataTable';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { extractRemittanceCategoryLabel, formatChf, formatMoney } from '../utils/format';
import type { RemittanceSummary, RemittanceTransaction } from '../types/portfolio';

export const RemittancePage: React.FC = () => {
  const theme = useTheme();
  const showToast = usePortfolioStore((s) => s.showToast);

  const [transactions, setTransactions] = useState<RemittanceTransaction[]>([]);
  const [summary, setSummary] = useState<RemittanceSummary>({
    total_sent_chf: 0,
    total_sent_inr: 0,
    count: 0,
    category_split_chf: {},
  });

  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const [amountChf, setAmountChf] = useState('');
  const [rate, setRate] = useState('92.50');
  const [category, setCategory] = useState('invest_house');
  const [notes, setNotes] = useState('');
  const [busy, setBusy] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<RemittanceTransaction | null>(null);

  const loadData = useCallback(async () => {
    try {
      const res = await api.getRemittances();
      if (res.success) {
        setTransactions(res.transactions ?? []);
        setSummary(res.summary);
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load remittances.', 'error');
    }
  }, [showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const projectedInr = useMemo(() => {
    const chf = parseFloat(amountChf);
    const fx = parseFloat(rate);
    if (Number.isNaN(chf) || Number.isNaN(fx) || chf <= 0 || fx <= 0) return 0;
    return chf * fx;
  }, [amountChf, rate]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const chf = parseFloat(amountChf);
    const fx = parseFloat(rate);
    if (Number.isNaN(chf) || chf <= 0 || Number.isNaN(fx) || fx <= 0) return;
    setBusy(true);
    try {
      await api.addRemittance({ date, amount_chf: chf, rate: fx, category, notes });
      setAmountChf('');
      setNotes('');
      showToast('Remittance recorded.', 'success');
      await loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to record transfer.', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.deleteRemittance(deleteTarget.id);
      showToast('Remittance deleted.', 'success');
      await loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed.', 'error');
    }
  };

  const columns = useMemo<ColumnDef<RemittanceTransaction, unknown>[]>(
    () => [
      { accessorKey: 'date', header: 'Date' },
      {
        accessorKey: 'category',
        header: 'Category',
        cell: (info) => (
          <Chip size="small" variant="outlined" label={extractRemittanceCategoryLabel(String(info.getValue()))} />
        ),
      },
      {
        accessorKey: 'amount_chf',
        header: 'Amount (CHF)',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{formatChf(Number(info.getValue()))}</span>,
      },
      {
        accessorKey: 'rate',
        header: 'Rate',
        meta: { align: 'right' },
        cell: (info) => <span className="tabular-nums">{Number(info.getValue()).toFixed(2)}</span>,
      },
      {
        accessorKey: 'amount_inr',
        header: 'Amount (INR)',
        meta: { align: 'right' },
        cell: (info) => (
          <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700 }}>
            {formatMoney(Number(info.getValue()), 'INR', 0)}
          </Typography>
        ),
      },
      {
        id: 'actions',
        header: 'Action',
        enableSorting: false,
        meta: { align: 'center' },
        cell: (info) => (
          <Tooltip title="Delete transaction">
            <IconButton size="small" color="error" onClick={() => setDeleteTarget(info.row.original)}>
              <DeleteOutlineRoundedIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        ),
      },
    ],
    [],
  );

  const houseFund = Number(summary.category_split_chf?.invest_house ?? 0);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* Summary Cards */}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: 'repeat(3, 1fr)' }, gap: 2 }}>
        <Card sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
          <CardContent sx={{ p: 2.25 }}>
            <Typography variant="caption" color="text.secondary">
              Total Remitted (YTD)
            </Typography>
            <Typography variant="h6" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.25 }}>
              {formatChf(summary.total_sent_chf)}
            </Typography>
            <Typography variant="caption" color="text.secondary" className="tabular-nums">
              {formatMoney(summary.total_sent_inr, 'INR', 0)}
            </Typography>
          </CardContent>
        </Card>
        <Card sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
          <CardContent sx={{ p: 2.25 }}>
            <Typography variant="caption" color="text.secondary">
              NRE House Fund (YTD)
            </Typography>
            <Typography variant="h6" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.25, color: theme.palette.profit.main }}>
              {formatChf(houseFund)}
            </Typography>
          </CardContent>
        </Card>
        <Card sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
          <CardContent sx={{ p: 2.25 }}>
            <Typography variant="caption" color="text.secondary">
              Transfers Logged (YTD)
            </Typography>
            <Typography variant="h6" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.25 }}>
              {summary.count}
            </Typography>
          </CardContent>
        </Card>
      </Box>

      {/* Form + History */}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '360px 1fr' }, gap: 3, alignItems: 'start' }}>
        <Card>
          <CardContent sx={{ p: 2.5 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
              <SendRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Record New Transfer
              </Typography>
            </Box>

            <Box component="form" onSubmit={handleSubmit} sx={{ display: 'flex', flexDirection: 'column', gap: 1.75 }}>
              <TextField
                size="small"
                type="date"
                label="Transfer Date"
                slotProps={{ inputLabel: { shrink: true } }}
                value={date}
                onChange={(e) => setDate(e.target.value)}
                required
              />
              <TextField
                size="small"
                type="number"
                label="Amount (CHF)"
                inputProps={{ step: '0.01', min: '0.01' }}
                value={amountChf}
                onChange={(e) => setAmountChf(e.target.value)}
                required
              />
              <TextField
                size="small"
                type="number"
                label="FX Rate (CHF → INR)"
                inputProps={{ step: '0.01', min: '0.01' }}
                value={rate}
                onChange={(e) => setRate(e.target.value)}
                required
              />
              {projectedInr > 0 && (
                <Box sx={{ p: 1.5, borderRadius: 2.5, bgcolor: theme.palette.m3.primaryContainer, color: theme.palette.m3.onPrimaryContainer }}>
                  <Typography variant="caption">Projected INR</Typography>
                  <Typography variant="subtitle1" className="tabular-nums" sx={{ fontWeight: 700 }}>
                    {formatMoney(projectedInr, 'INR', 0)}
                  </Typography>
                </Box>
              )}
              <FormControl size="small">
                <InputLabel>Category</InputLabel>
                <Select label="Category" value={category} onChange={(e) => setCategory(String(e.target.value))}>
                  <MenuItem value="invest_house">NRE House Fund</MenuItem>
                  <MenuItem value="family_support">Family Support</MenuItem>
                  <MenuItem value="savings">General Savings</MenuItem>
                </Select>
              </FormControl>
              <TextField
                size="small"
                label="Notes (optional)"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
              <Button type="submit" variant="contained" disabled={busy} fullWidth>
                Record Transfer
              </Button>
            </Box>
          </CardContent>
        </Card>

        <Card>
          <CardContent sx={{ p: 2.5 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
              <HistoryRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Transfer History
              </Typography>
            </Box>
            <DataTable
              data={transactions}
              columns={columns}
              emptyMessage="No remittance transfers recorded yet."
              initialSorting={[{ id: 'date', desc: true }]}
            />
          </CardContent>
        </Card>
      </Box>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Transfer?"
        description={`Delete the remittance on ${deleteTarget?.date} for ${formatChf(deleteTarget?.amount_chf)}?`}
        confirmLabel="Delete"
        destructive
        onConfirm={handleDelete}
        onClose={() => setDeleteTarget(null)}
      />
    </Box>
  );
};
