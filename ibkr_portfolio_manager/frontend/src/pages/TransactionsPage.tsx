import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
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
import ReceiptLongRoundedIcon from '@mui/icons-material/ReceiptLongRounded';
import AddRoundedIcon from '@mui/icons-material/AddRounded';
import SyncRoundedIcon from '@mui/icons-material/SyncRounded';
import UploadFileRoundedIcon from '@mui/icons-material/UploadFileRounded';
import DownloadRoundedIcon from '@mui/icons-material/DownloadRounded';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import type { ColumnDef } from '@tanstack/react-table';
import { api } from '../services/api';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { DataTable } from '../components/DataTable';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { formatChf, formatMoney } from '../utils/format';
import type { TransactionRecord, TransactionsSummary } from '../types/portfolio';

const TX_TYPES = ['ALL', 'BUY', 'SELL', 'DIVIDEND', 'WITHHOLDING_TAX', 'DEPOSIT', 'WITHDRAWAL', 'FEE', 'OTHER'];

const EMPTY_SUMMARY: TransactionsSummary = {
  count: 0,
  total_buys_chf: 0,
  total_sells_chf: 0,
  total_dividends_chf: 0,
  total_withholding_tax_chf: 0,
  total_commissions_chf: 0,
  net_cash_flow_chf: 0,
  by_type: {},
};

export const TransactionsPage: React.FC = () => {
  const theme = useTheme();
  const showToast = usePortfolioStore((s) => s.showToast);

  const [transactions, setTransactions] = useState<TransactionRecord[]>([]);
  const [summary, setSummary] = useState<TransactionsSummary>(EMPTY_SUMMARY);
  const [availableYears, setAvailableYears] = useState<number[]>([]);
  const [yearFilter, setYearFilter] = useState<string>('all');
  const [typeFilter, setTypeFilter] = useState<string>('ALL');
  const [loading, setLoading] = useState(true);
  const [syncBusy, setSyncBusy] = useState(false);
  const [importBusy, setImportBusy] = useState(false);

  const [addOpen, setAddOpen] = useState(false);
  const [form, setForm] = useState({
    date: new Date().toISOString().slice(0, 10),
    type: 'BUY',
    symbol: '',
    quantity: '',
    price: '',
    amount: '',
    commission: '5',
    currency: 'CHF',
    notes: '',
  });
  const [deleteTarget, setDeleteTarget] = useState<TransactionRecord | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getTransactions({ year: yearFilter, type: typeFilter });
      if (res.success) {
        setTransactions(res.transactions ?? []);
        setSummary(res.summary ?? EMPTY_SUMMARY);
        setAvailableYears(res.available_years ?? []);
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load transactions.', 'error');
    } finally {
      setLoading(false);
    }
  }, [showToast, typeFilter, yearFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSyncIbkr = async () => {
    setSyncBusy(true);
    try {
      const res = await api.syncIbkrTransactions();
      if (res.success) {
        showToast(
          `Synced IBKR executions: ${res.imported ?? 0} added, ${res.skipped_duplicates ?? 0} duplicates skipped.`,
          'success',
        );
        await loadData();
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'IBKR sync failed.', 'error');
    } finally {
      setSyncBusy(false);
    }
  };

  const handleImportFlex = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setImportBusy(true);
    try {
      const res = await api.importTransactionsFlex(file);
      if (res.success) {
        showToast(
          `Flex XML imported: ${res.imported ?? 0} added, ${res.skipped_duplicates ?? 0} duplicates skipped.`,
          'success',
        );
        await loadData();
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Flex XML import failed.', 'error');
    } finally {
      setImportBusy(false);
    }
  };

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const qty = form.quantity ? parseFloat(form.quantity) : 0;
      const px = form.price ? parseFloat(form.price) : 0;
      const amt = form.amount ? parseFloat(form.amount) : qty * px;
      const comm = form.commission ? parseFloat(form.commission) : 0;
      await api.addTransaction({
        date: form.date,
        type: form.type,
        symbol: form.symbol.trim().toUpperCase(),
        quantity: qty,
        price: px,
        amount: amt,
        commission: comm,
        currency: form.currency,
        notes: form.notes,
      });
      setAddOpen(false);
      setForm({
        date: new Date().toISOString().slice(0, 10),
        type: 'BUY',
        symbol: '',
        quantity: '',
        price: '',
        amount: '',
        commission: '5',
        currency: 'CHF',
        notes: '',
      });
      showToast('Transaction added.', 'success');
      await loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to add transaction.', 'error');
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.deleteTransaction(deleteTarget.id);
      showToast('Transaction deleted.', 'success');
      await loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed.', 'error');
    }
  };

  const exportUrl = (fmt: 'csv' | 'txt' | 'json') => {
    const q = new URLSearchParams({ format: fmt });
    if (yearFilter !== 'all') q.set('year', yearFilter);
    if (typeFilter !== 'ALL') q.set('type', typeFilter);
    return `/api/export/transactions?${q.toString()}`;
  };

  const columns = useMemo<ColumnDef<TransactionRecord, unknown>[]>(
    () => [
      { accessorKey: 'date', header: 'Date' },
      {
        accessorKey: 'type',
        header: 'Type',
        cell: (info) => {
          const t = String(info.getValue());
          const bg =
            t === 'BUY' || t === 'DIVIDEND' || t === 'DEPOSIT'
              ? theme.palette.profit.bg
              : t === 'SELL' || t === 'WITHHOLDING_TAX' || t === 'FEE' || t === 'WITHDRAWAL'
                ? theme.palette.loss.bg
                : theme.palette.m3.surfaceContainerHighest;
          const color =
            t === 'BUY' || t === 'DIVIDEND' || t === 'DEPOSIT'
              ? theme.palette.profit.main
              : t === 'SELL' || t === 'WITHHOLDING_TAX' || t === 'FEE' || t === 'WITHDRAWAL'
                ? theme.palette.loss.main
                : theme.palette.text.primary;
          return <Chip size="small" label={t} sx={{ bgcolor: bg, color, fontWeight: 700, fontSize: '0.7rem' }} />;
        },
      },
      {
        accessorKey: 'symbol',
        header: 'Symbol',
        cell: (info) => (
          <Typography variant="body2" sx={{ fontWeight: 700 }}>
            {String(info.getValue() || '—')}
          </Typography>
        ),
      },
      {
        accessorKey: 'quantity',
        header: 'Qty',
        meta: { align: 'right' },
        cell: (info) => {
          const v = Number(info.getValue() || 0);
          return <span className="tabular-nums">{v > 0 ? v.toLocaleString('de-CH') : '—'}</span>;
        },
      },
      {
        accessorKey: 'price',
        header: 'Price',
        meta: { align: 'right' },
        cell: (info) => {
          const v = Number(info.getValue() || 0);
          return <span className="tabular-nums">{v > 0 ? v.toFixed(2) : '—'}</span>;
        },
      },
      {
        id: 'amount_native',
        header: 'Amount',
        meta: { align: 'right' },
        accessorFn: (r) => r.amount,
        cell: (info) => (
          <span className="tabular-nums">
            {formatMoney(Number(info.getValue() || 0), info.row.original.currency)}
          </span>
        ),
      },
      {
        accessorKey: 'amount_chf',
        header: 'CHF Value',
        meta: { align: 'right' },
        cell: (info) => (
          <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700 }}>
            {formatChf(Number(info.getValue() || 0))}
          </Typography>
        ),
      },
      {
        accessorKey: 'commission',
        header: 'Fee',
        meta: { align: 'right' },
        cell: (info) => {
          const v = Number(info.getValue() || 0);
          return <span className="tabular-nums">{v > 0 ? v.toFixed(2) : '—'}</span>;
        },
      },
      {
        accessorKey: 'source',
        header: 'Source',
        cell: (info) => <Chip size="small" variant="outlined" label={String(info.getValue())} sx={{ height: 22 }} />,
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
    [
      theme.palette.loss.bg,
      theme.palette.loss.main,
      theme.palette.m3.surfaceContainerHighest,
      theme.palette.profit.bg,
      theme.palette.profit.main,
      theme.palette.text.primary,
    ],
  );

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* KPI Strip */}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(5, 1fr)' }, gap: 2 }}>
        {[
          { label: 'Total Buys', value: formatChf(summary.total_buys_chf) },
          { label: 'Total Sells', value: formatChf(summary.total_sells_chf) },
          { label: 'Dividends', value: formatChf(summary.total_dividends_chf), color: theme.palette.profit.main },
          { label: 'Withholding Tax', value: formatChf(summary.total_withholding_tax_chf), color: theme.palette.warningTone.main },
          { label: 'Commissions', value: formatChf(summary.total_commissions_chf), color: theme.palette.loss.main },
        ].map((k) => (
          <Card key={k.label} sx={{ bgcolor: theme.palette.m3.surfaceContainer }}>
            <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
              <Typography variant="caption" color="text.secondary">{k.label}</Typography>
              <Typography variant="subtitle1" className="tabular-nums" sx={{ fontWeight: 700, mt: 0.25, color: k.color }}>
                {k.value}
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Box>

      {/* Main Ledger Card */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1.5, mb: 2 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <ReceiptLongRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Transaction &amp; Dividend Ledger
              </Typography>
              <Chip size="small" label={`${summary.count} records`} className="tabular-nums" />
            </Box>

            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
              <FormControl size="small" sx={{ minWidth: 110 }}>
                <InputLabel>Year</InputLabel>
                <Select label="Year" value={yearFilter} onChange={(e) => setYearFilter(String(e.target.value))}>
                  <MenuItem value="all">All</MenuItem>
                  {availableYears.map((yr) => (
                    <MenuItem key={yr} value={String(yr)}>{yr}</MenuItem>
                  ))}
                </Select>
              </FormControl>

              <FormControl size="small" sx={{ minWidth: 145 }}>
                <InputLabel>Type</InputLabel>
                <Select label="Type" value={typeFilter} onChange={(e) => setTypeFilter(String(e.target.value))}>
                  {TX_TYPES.map((t) => (
                    <MenuItem key={t} value={t}>{t}</MenuItem>
                  ))}
                </Select>
              </FormControl>

              <Button
                size="small"
                variant="outlined"
                startIcon={syncBusy ? <CircularProgress size={14} /> : <SyncRoundedIcon />}
                disabled={syncBusy}
                onClick={handleSyncIbkr}
              >
                Sync IBKR
              </Button>

              <Button
                component="label"
                size="small"
                variant="outlined"
                startIcon={importBusy ? <CircularProgress size={14} /> : <UploadFileRoundedIcon />}
                disabled={importBusy}
              >
                Import Flex XML
                <input type="file" hidden accept=".xml" onChange={handleImportFlex} />
              </Button>

              <Button
                size="small"
                variant="contained"
                startIcon={<AddRoundedIcon />}
                onClick={(e) => {
                  e.currentTarget.blur();
                  setAddOpen(true);
                }}
              >
                Add
              </Button>

              <Button size="small" variant="text" startIcon={<DownloadRoundedIcon />} component="a" href={exportUrl('csv')} target="_blank">
                CSV
              </Button>
              <Button size="small" variant="text" component="a" href={exportUrl('txt')} target="_blank">
                TXT
              </Button>
              <Button size="small" variant="text" component="a" href={exportUrl('json')} target="_blank">
                JSON
              </Button>
            </Box>
          </Box>

          {loading ? (
            <Box sx={{ py: 6, textAlign: 'center' }}>
              <CircularProgress size={28} />
            </Box>
          ) : (
            <DataTable
              data={transactions}
              columns={columns}
              showSearch
              searchPlaceholder="Search symbol, type, or notes..."
              emptyMessage="No transactions recorded yet. Sync from IBKR, import a Flex Query XML, or add one manually."
              initialSorting={[{ id: 'date', desc: true }]}
            />
          )}
        </CardContent>
      </Card>

      {/* Add Transaction Dialog */}
      <Dialog open={addOpen} onClose={() => setAddOpen(false)} maxWidth="sm" fullWidth>
        <Box component="form" onSubmit={handleAdd}>
          <DialogTitle>Add Transaction</DialogTitle>
          <DialogContent dividers sx={{ display: 'flex', flexDirection: 'column', gap: 1.75, pt: '16px !important' }}>
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5 }}>
              <TextField
                size="small"
                type="date"
                label="Date"
                slotProps={{ inputLabel: { shrink: true } }}
                value={form.date}
                onChange={(e) => setForm((f) => ({ ...f, date: e.target.value }))}
                required
              />
              <FormControl size="small">
                <InputLabel>Type</InputLabel>
                <Select label="Type" value={form.type} onChange={(e) => setForm((f) => ({ ...f, type: String(e.target.value) }))}>
                  {TX_TYPES.filter((t) => t !== 'ALL').map((t) => (
                    <MenuItem key={t} value={t}>{t}</MenuItem>
                  ))}
                </Select>
              </FormControl>
              <TextField
                size="small"
                label="Symbol (optional for cash)"
                value={form.symbol}
                onChange={(e) => setForm((f) => ({ ...f, symbol: e.target.value.toUpperCase() }))}
              />
              <FormControl size="small">
                <InputLabel>Currency</InputLabel>
                <Select label="Currency" value={form.currency} onChange={(e) => setForm((f) => ({ ...f, currency: String(e.target.value) }))}>
                  {['CHF', 'USD', 'EUR', 'GBP', 'INR'].map((c) => (
                    <MenuItem key={c} value={c}>{c}</MenuItem>
                  ))}
                </Select>
              </FormControl>
              <TextField
                size="small"
                type="number"
                label="Quantity"
                inputProps={{ step: '0.0001', min: '0' }}
                value={form.quantity}
                onChange={(e) => setForm((f) => ({ ...f, quantity: e.target.value }))}
              />
              <TextField
                size="small"
                type="number"
                label="Price"
                inputProps={{ step: '0.01', min: '0' }}
                value={form.price}
                onChange={(e) => setForm((f) => ({ ...f, price: e.target.value }))}
              />
              <TextField
                size="small"
                type="number"
                label="Total Amount (auto if blank)"
                inputProps={{ step: '0.01' }}
                value={form.amount}
                onChange={(e) => setForm((f) => ({ ...f, amount: e.target.value }))}
              />
              <TextField
                size="small"
                type="number"
                label="Commission"
                inputProps={{ step: '0.01', min: '0' }}
                value={form.commission}
                onChange={(e) => setForm((f) => ({ ...f, commission: e.target.value }))}
              />
            </Box>
            <TextField
              size="small"
              label="Notes (optional)"
              value={form.notes}
              onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))}
            />
          </DialogContent>
          <DialogActions sx={{ px: 3, pb: 2 }}>
            <Button onClick={() => setAddOpen(false)} color="inherit">Cancel</Button>
            <Button type="submit" variant="contained">Save</Button>
          </DialogActions>
        </Box>
      </Dialog>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Transaction?"
        description={`Delete ${deleteTarget?.type} ${deleteTarget?.symbol || ''} on ${deleteTarget?.date}?`}
        confirmLabel="Delete"
        destructive
        onConfirm={handleDelete}
        onClose={() => setDeleteTarget(null)}
      />
    </Box>
  );
};
