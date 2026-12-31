import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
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
import AddCircleRoundedIcon from '@mui/icons-material/AddCircleRounded';
import AccountBalanceWalletRoundedIcon from '@mui/icons-material/AccountBalanceWalletRounded';
import EditRoundedIcon from '@mui/icons-material/EditRounded';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import SaveRoundedIcon from '@mui/icons-material/SaveRounded';
import type { ColumnDef } from '@tanstack/react-table';
import { api } from '../services/api';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { DataTable } from '../components/DataTable';
import { ConfirmDialog } from '../components/ConfirmDialog';
import {
  approxChf,
  extractAssetCategoryLabel,
  extractPurposeLabel,
  formatChf,
  formatMoney,
} from '../utils/format';
import type { ManualAsset } from '../types/portfolio';

export const ManualAssetsPage: React.FC = () => {
  const theme = useTheme();
  const showToast = usePortfolioStore((s) => s.showToast);
  const fxRates = usePortfolioStore((s) => s.fxRates);

  const [assets, setAssets] = useState<ManualAsset[]>([]);
  const [name, setName] = useState('');
  const [institution, setInstitution] = useState('Wise');
  const [category, setCategory] = useState('cash');
  const [purpose, setPurpose] = useState('investable_wealth');
  const [region, setRegion] = useState('Switzerland');
  const [lookthrough, setLookthrough] = useState('');
  const [currency, setCurrency] = useState('CHF');
  const [balance, setBalance] = useState('');
  const [maturityDate, setMaturityDate] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const [editAsset, setEditAsset] = useState<ManualAsset | null>(null);
  const [editForm, setEditForm] = useState({
    name: '',
    institution: 'Wise',
    category: 'cash',
    purpose: 'investable_wealth',
    region: 'Switzerland',
    lookthrough_profile: '',
    currency: 'CHF',
    balance: '',
    maturity_date: '',
  });
  const [deleteTarget, setDeleteTarget] = useState<ManualAsset | null>(null);

  const loadAssets = useCallback(async () => {
    try {
      const res = await api.getManualAssets();
      if (res.success) setAssets(res.assets ?? []);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load manual assets.', 'error');
    }
  }, [showToast]);

  useEffect(() => {
    loadAssets();
  }, [loadAssets]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    const bal = parseFloat(balance);
    if (!name.trim() || Number.isNaN(bal) || bal < 0) return;
    setSubmitting(true);
    try {
      await api.addManualAsset({
        name: name.trim(),
        institution,
        category,
        purpose,
        region,
        lookthrough_profile: lookthrough,
        currency,
        balance: bal,
        maturity_date: maturityDate,
      });
      setName('');
      setBalance('');
      setMaturityDate('');
      showToast('Manual asset saved.', 'success');
      await loadAssets();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to add asset.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const handleUpdateAsset = async () => {
    if (!editAsset) return;
    const bal = parseFloat(editForm.balance);
    if (!editForm.name.trim() || Number.isNaN(bal) || bal < 0) return;
    try {
      await api.updateManualAsset(editAsset.id, {
        name: editForm.name.trim(),
        institution: editForm.institution,
        category: editForm.category,
        purpose: editForm.purpose,
        region: editForm.region,
        lookthrough_profile: editForm.lookthrough_profile,
        currency: editForm.currency,
        balance: bal,
        maturity_date: editForm.maturity_date,
      });
      showToast(`Updated ${editForm.name.trim()}.`, 'success');
      setEditAsset(null);
      await loadAssets();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to update asset.', 'error');
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.deleteManualAsset(deleteTarget.id);
      showToast(`Deleted ${deleteTarget.name}.`, 'success');
      await loadAssets();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to delete asset.', 'error');
    }
  };

  const totalChf = useMemo(
    () => assets.reduce((sum, a) => sum + approxChf(Number(a.balance || 0), a.currency, fxRates), 0),
    [assets, fxRates],
  );

  const columns = useMemo<ColumnDef<ManualAsset, unknown>[]>(
    () => [
      {
        accessorKey: 'name',
        header: 'Asset',
        cell: (info) => (
          <Box sx={{ maxWidth: 220 }}>
            <Typography variant="body2" sx={{ fontWeight: 600 }} noWrap>
              {String(info.getValue())}
            </Typography>
            <Typography variant="caption" color="text.secondary" noWrap display="block">
              {info.row.original.institution}
            </Typography>
          </Box>
        ),
      },
      { accessorKey: 'region', header: 'Region' },
      {
        accessorKey: 'purpose',
        header: 'Bucket',
        cell: (info) => <Chip size="small" variant="outlined" label={extractPurposeLabel(String(info.getValue() || 'other'))} />,
      },
      {
        accessorKey: 'category',
        header: 'Category',
        cell: (info) => extractAssetCategoryLabel(String(info.getValue())),
      },
      {
        id: 'native_balance',
        header: 'Balance',
        meta: { align: 'right' },
        accessorFn: (r) => Number(r.balance || 0),
        cell: (info) => (
          <span className="tabular-nums">
            {formatMoney(Number(info.getValue()), info.row.original.currency)}
          </span>
        ),
      },
      {
        id: 'chf_value',
        header: 'Value (CHF)',
        meta: { align: 'right' },
        accessorFn: (r) => approxChf(Number(r.balance || 0), r.currency, fxRates),
        cell: (info) => (
          <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700 }}>
            {formatChf(Number(info.getValue()))}
          </Typography>
        ),
      },
      {
        id: 'actions',
        header: 'Actions',
        enableSorting: false,
        meta: { align: 'center' },
        cell: (info) => (
          <Box sx={{ display: 'flex', justifyContent: 'center', gap: 0.5 }}>
            <Tooltip title="Edit asset">
              <IconButton
                size="small"
                onClick={(e) => {
                  e.currentTarget.blur();
                  const row = info.row.original;
                  setEditAsset(row);
                  setEditForm({
                    name: row.name,
                    institution: row.institution,
                    category: row.category,
                    purpose: row.purpose,
                    region: row.region,
                    lookthrough_profile: row.lookthrough_profile || '',
                    currency: row.currency,
                    balance: String(row.balance),
                    maturity_date: row.maturity_date || '',
                  });
                }}
              >
                <EditRoundedIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Tooltip title="Delete asset">
              <IconButton size="small" color="error" onClick={() => setDeleteTarget(info.row.original)}>
                <DeleteOutlineRoundedIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>
        ),
      },
    ],
    [fxRates],
  );

  return (
    <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', xl: '340px minmax(0, 1fr)' }, gap: 3, alignItems: 'start' }}>
      {/* Add Asset Form */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
            <AddCircleRoundedIcon color="primary" />
            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
              Add Manual Asset
            </Typography>
          </Box>
          <Box component="form" onSubmit={handleAdd} sx={{ display: 'flex', flexDirection: 'column', gap: 1.75 }}>
            <TextField size="small" label="Asset Name" value={name} onChange={(e) => setName(e.target.value)} required />

            <FormControl size="small">
              <InputLabel>Institution</InputLabel>
              <Select label="Institution" value={institution} onChange={(e) => setInstitution(String(e.target.value))}>
                {['Wise', 'VIAC', 'UBS', 'Revolut', 'Kotak', 'Indian Bank', 'Other'].map((inst) => (
                  <MenuItem key={inst} value={inst}>{inst}</MenuItem>
                ))}
              </Select>
            </FormControl>

            <FormControl size="small">
              <InputLabel>Category</InputLabel>
              <Select label="Category" value={category} onChange={(e) => setCategory(String(e.target.value))}>
                <MenuItem value="cash">Liquid Cash</MenuItem>
                <MenuItem value="pension_pillar_3a">Pension (Pillar 3a)</MenuItem>
                <MenuItem value="investment">Investment / Stock</MenuItem>
                <MenuItem value="real_estate">Real Estate</MenuItem>
                <MenuItem value="other">Other</MenuItem>
              </Select>
            </FormControl>

            <FormControl size="small">
              <InputLabel>Wealth Bucket</InputLabel>
              <Select label="Wealth Bucket" value={purpose} onChange={(e) => setPurpose(String(e.target.value))}>
                <MenuItem value="investable_wealth">Investable Wealth</MenuItem>
                <MenuItem value="emergency_fund">Emergency Fund (Ring-Fenced)</MenuItem>
                <MenuItem value="pillar_3a">Pillar 3a</MenuItem>
                <MenuItem value="education_fund">Son&apos;s Education (2041)</MenuItem>
                <MenuItem value="house_reserve">House Reserve (Ring-Fenced)</MenuItem>
                <MenuItem value="india_earmarked">India Earmarked</MenuItem>
                <MenuItem value="ulip_locked">Locked ULIP</MenuItem>
                <MenuItem value="illiquid_real_estate">Real Estate</MenuItem>
                <MenuItem value="other">Other</MenuItem>
              </Select>
            </FormControl>

            <FormControl size="small">
              <InputLabel>Region</InputLabel>
              <Select label="Region" value={region} onChange={(e) => setRegion(String(e.target.value))}>
                {['Switzerland', 'India', 'Global', 'US', 'Europe'].map((r) => (
                  <MenuItem key={r} value={r}>{r}</MenuItem>
                ))}
              </Select>
            </FormControl>

            <FormControl size="small">
              <InputLabel>Look-Through Profile</InputLabel>
              <Select label="Look-Through Profile" value={lookthrough} onChange={(e) => setLookthrough(String(e.target.value))}>
                <MenuItem value="">Auto-detect</MenuItem>
                <MenuItem value="viac_global_80">VIAC Global 80 (with bonds)</MenuItem>
                <MenuItem value="ubs_world_100">UBS Vitainvest World 100</MenuItem>
                <MenuItem value="cash">Cash (100%)</MenuItem>
                <MenuItem value="gold">Gold / Commodities (100%)</MenuItem>
                <MenuItem value="ulip">Locked ULIP (100%)</MenuItem>
                <MenuItem value="real_estate">Real Estate (100%)</MenuItem>
              </Select>
            </FormControl>

            <Box sx={{ display: 'grid', gridTemplateColumns: '110px 1fr', gap: 1.5 }}>
              <FormControl size="small">
                <InputLabel>Currency</InputLabel>
                <Select label="Currency" value={currency} onChange={(e) => setCurrency(String(e.target.value))}>
                  {['CHF', 'USD', 'EUR', 'GBP', 'INR'].map((c) => (
                    <MenuItem key={c} value={c}>{c}</MenuItem>
                  ))}
                </Select>
              </FormControl>
              <TextField
                size="small"
                type="number"
                label="Balance"
                inputProps={{ step: '0.01', min: '0' }}
                value={balance}
                onChange={(e) => setBalance(e.target.value)}
                required
              />
            </Box>

            <TextField
              size="small"
              type="date"
              label="Maturity Date (optional)"
              slotProps={{ inputLabel: { shrink: true } }}
              value={maturityDate}
              onChange={(e) => setMaturityDate(e.target.value)}
            />

            <Button type="submit" variant="contained" startIcon={<SaveRoundedIcon />} disabled={submitting} fullWidth>
              Save Asset
            </Button>
          </Box>
        </CardContent>
      </Card>

      {/* Assets Table */}
      <Card sx={{ minWidth: 0 }}>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2, flexWrap: 'wrap', gap: 1 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <AccountBalanceWalletRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Your Manual Assets
              </Typography>
              <Chip
                size="small"
                label={`Total: ${formatChf(totalChf)}`}
                className="tabular-nums"
                sx={{ bgcolor: theme.palette.m3.primaryContainer, color: theme.palette.m3.onPrimaryContainer, fontWeight: 700 }}
              />
            </Box>
            <Tooltip title="Refresh assets">
              <IconButton size="small" onClick={loadAssets}>
                <RefreshRoundedIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>

          <DataTable
            data={assets}
            columns={columns}
            showSearch
            searchPlaceholder="Search assets..."
            emptyMessage="No manual assets added yet."
            initialSorting={[{ id: 'chf_value', desc: true }]}
          />
        </CardContent>
      </Card>

      {/* Full Edit Asset Dialog */}
      <Dialog open={Boolean(editAsset)} onClose={() => setEditAsset(null)} maxWidth="sm" fullWidth>
        <DialogTitle>Edit Asset — {editAsset?.name}</DialogTitle>
        <DialogContent dividers sx={{ display: 'flex', flexDirection: 'column', gap: 1.75, pt: '16px !important' }}>
          <TextField
            autoFocus
            size="small"
            label="Asset Name"
            value={editForm.name}
            onChange={(e) => setEditForm((f) => ({ ...f, name: e.target.value }))}
            required
          />
          <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5 }}>
            <FormControl size="small">
              <InputLabel>Institution</InputLabel>
              <Select label="Institution" value={editForm.institution} onChange={(e) => setEditForm((f) => ({ ...f, institution: String(e.target.value) }))}>
                {['Wise', 'VIAC', 'UBS', 'Revolut', 'Kotak', 'Indian Bank', 'Other'].map((inst) => (
                  <MenuItem key={inst} value={inst}>{inst}</MenuItem>
                ))}
              </Select>
            </FormControl>
            <FormControl size="small">
              <InputLabel>Category</InputLabel>
              <Select label="Category" value={editForm.category} onChange={(e) => setEditForm((f) => ({ ...f, category: String(e.target.value) }))}>
                <MenuItem value="cash">Liquid Cash</MenuItem>
                <MenuItem value="pension_pillar_3a">Pension (Pillar 3a)</MenuItem>
                <MenuItem value="investment">Investment / Stock</MenuItem>
                <MenuItem value="real_estate">Real Estate</MenuItem>
                <MenuItem value="other">Other</MenuItem>
              </Select>
            </FormControl>
            <FormControl size="small">
              <InputLabel>Wealth Bucket</InputLabel>
              <Select label="Wealth Bucket" value={editForm.purpose} onChange={(e) => setEditForm((f) => ({ ...f, purpose: String(e.target.value) }))}>
                <MenuItem value="investable_wealth">Investable Wealth</MenuItem>
                <MenuItem value="emergency_fund">Emergency Fund (Ring-Fenced)</MenuItem>
                <MenuItem value="pillar_3a">Pillar 3a</MenuItem>
                <MenuItem value="education_fund">Son&apos;s Education (2041)</MenuItem>
                <MenuItem value="house_reserve">House Reserve (Ring-Fenced)</MenuItem>
                <MenuItem value="india_earmarked">India Earmarked</MenuItem>
                <MenuItem value="ulip_locked">Locked ULIP</MenuItem>
                <MenuItem value="illiquid_real_estate">Real Estate</MenuItem>
                <MenuItem value="other">Other</MenuItem>
              </Select>
            </FormControl>
            <FormControl size="small">
              <InputLabel>Region</InputLabel>
              <Select label="Region" value={editForm.region} onChange={(e) => setEditForm((f) => ({ ...f, region: String(e.target.value) }))}>
                {['Switzerland', 'India', 'Global', 'US', 'Europe'].map((r) => (
                  <MenuItem key={r} value={r}>{r}</MenuItem>
                ))}
              </Select>
            </FormControl>
          </Box>
          <FormControl size="small">
            <InputLabel>Look-Through Profile</InputLabel>
            <Select label="Look-Through Profile" value={editForm.lookthrough_profile} onChange={(e) => setEditForm((f) => ({ ...f, lookthrough_profile: String(e.target.value) }))}>
              <MenuItem value="">Auto-detect</MenuItem>
              <MenuItem value="viac_global_80">VIAC Global 80 (with bonds)</MenuItem>
              <MenuItem value="ubs_world_100">UBS Vitainvest World 100</MenuItem>
              <MenuItem value="cash">Cash (100%)</MenuItem>
              <MenuItem value="gold">Gold / Commodities (100%)</MenuItem>
              <MenuItem value="ulip">Locked ULIP (100%)</MenuItem>
              <MenuItem value="real_estate">Real Estate (100%)</MenuItem>
            </Select>
          </FormControl>
          <Box sx={{ display: 'grid', gridTemplateColumns: '120px 1fr', gap: 1.5 }}>
            <FormControl size="small">
              <InputLabel>Currency</InputLabel>
              <Select label="Currency" value={editForm.currency} onChange={(e) => setEditForm((f) => ({ ...f, currency: String(e.target.value) }))}>
                {['CHF', 'USD', 'EUR', 'GBP', 'INR'].map((c) => (
                  <MenuItem key={c} value={c}>{c}</MenuItem>
                ))}
              </Select>
            </FormControl>
            <TextField
              size="small"
              type="number"
              label="Balance"
              inputProps={{ step: '0.01', min: '0' }}
              value={editForm.balance}
              onChange={(e) => setEditForm((f) => ({ ...f, balance: e.target.value }))}
            />
          </Box>
          <TextField
            size="small"
            type="date"
            label="Maturity Date (optional)"
            slotProps={{ inputLabel: { shrink: true } }}
            value={editForm.maturity_date}
            onChange={(e) => setEditForm((f) => ({ ...f, maturity_date: e.target.value }))}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setEditAsset(null)} color="inherit">Cancel</Button>
          <Button variant="contained" onClick={handleUpdateAsset}>Save Changes</Button>
        </DialogActions>
      </Dialog>

      {/* Delete Confirm Dialog */}
      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Manual Asset?"
        description={`Are you sure you want to delete "${deleteTarget?.name}"? This action cannot be undone.`}
        confirmLabel="Delete"
        destructive
        onConfirm={handleDelete}
        onClose={() => setDeleteTarget(null)}
      />
    </Box>
  );
};
