import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Checkbox,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControl,
  FormControlLabel,
  IconButton,
  InputLabel,
  List,
  ListItem,
  ListItemText,
  MenuItem,
  Select,
  TextField,
  Typography,
  useTheme,
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import DownloadRoundedIcon from '@mui/icons-material/DownloadRounded';
import UploadFileRoundedIcon from '@mui/icons-material/UploadFileRounded';
import HistoryRoundedIcon from '@mui/icons-material/HistoryRounded';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { api } from '../services/api';
import { socketActions } from '../services/socket';
import { AiModelSelect } from './AiModelSelect';
import { formatFileSize } from '../utils/format';
import type { ExportFileItem } from '../types/portfolio';

type ExportType = 'portfolio' | 'da1' | 'wealth' | 'performance' | 'goals' | 'transactions';

export const ExportDialog: React.FC = () => {
  const theme = useTheme();
  const open = usePortfolioStore((s) => s.exportModalOpen);
  const setOpen = usePortfolioStore((s) => s.setExportModalOpen);
  const defaultModel = usePortfolioStore((s) => s.selectedAiModel);
  const showToast = usePortfolioStore((s) => s.showToast);

  const currentYear = new Date().getFullYear();
  const [exportType, setExportType] = useState<ExportType>('portfolio');
  const [portfolioFormat, setPortfolioFormat] = useState<'json' | 'csv' | 'excel'>('json');
  const [taxFormat, setTaxFormat] = useState<'txt' | 'csv' | 'json'>('txt');
  const [taxYear, setTaxYear] = useState<number>(currentYear - 1);
  const [perfPeriod, setPerfPeriod] = useState<string>('YTD');
  const [filename, setFilename] = useState('');
  const [compress, setCompress] = useState(true);
  const [includeManual, setIncludeManual] = useState(true);
  const [aiModel, setAiModel] = useState(defaultModel);
  const [busy, setBusy] = useState(false);

  const [xmlFile, setXmlFile] = useState<File | null>(null);
  const [xmlBusy, setXmlBusy] = useState(false);
  const [xmlStatus, setXmlStatus] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const [navFile, setNavFile] = useState<File | null>(null);
  const [navBusy, setNavBusy] = useState(false);
  const [navStatus, setNavStatus] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const [recentExports, setRecentExports] = useState<ExportFileItem[]>([]);
  const [showRecent, setShowRecent] = useState(false);

  const loadRecent = useCallback(async () => {
    try {
      const res = await api.listExports();
      if (res.success && res.exports) {
        const raw = res.exports;
        const flat: ExportFileItem[] = Array.isArray(raw)
          ? raw
          : Object.entries(raw).flatMap(([fmt, list]) =>
              (Array.isArray(list) ? list : []).map((item) => ({ ...item, format: item.format ?? fmt })),
            );
        flat.sort((a, b) => String(b.modified ?? b.created ?? '').localeCompare(String(a.modified ?? a.created ?? '')));
        setRecentExports(flat);
      }
    } catch {
      // Ignore list failure
    }
  }, []);

  useEffect(() => {
    if (open) {
      setAiModel(defaultModel);
      loadRecent();
    }
  }, [defaultModel, loadRecent, open]);

  const handleUploadXml = async () => {
    if (!xmlFile) {
      setXmlStatus({ type: 'error', text: 'Select an IBKR Flex Query XML file first.' });
      return;
    }
    setXmlBusy(true);
    setXmlStatus(null);
    try {
      const res = await api.uploadFlexTaxXml(xmlFile);
      if (res.success && res.imported) {
        const isinCount = Object.keys(res.imported.isin_by_symbol ?? {}).length;
        const divCount = Object.keys(res.imported.dividends_chf_by_symbol ?? {}).length;
        setXmlStatus({
          type: 'success',
          text: `Imported ${res.imported.tax_year ?? taxYear}: ${isinCount} ISINs, ${divCount} dividend symbols.`,
        });
        showToast('Flex tax XML imported successfully.', 'success');
      } else {
        setXmlStatus({ type: 'error', text: res.error || 'Import failed.' });
      }
    } catch (err) {
      setXmlStatus({ type: 'error', text: err instanceof Error ? err.message : 'Upload failed.' });
    } finally {
      setXmlBusy(false);
    }
  };

  const handleUploadNav = async () => {
    if (!navFile) {
      setNavStatus({ type: 'error', text: 'Select an IBKR NAV XML or CSV file first.' });
      return;
    }
    setNavBusy(true);
    setNavStatus(null);
    try {
      const res = await api.importHistoryFile(navFile);
      if (res.success) {
        setNavStatus({
          type: 'success',
          text: `History updated: ${res.count ?? 0} total points (latest ${res.latest_date ?? 'N/A'}).`,
        });
        socketActions.requestHistory();
        showToast('Performance history imported.', 'success');
      } else {
        setNavStatus({ type: 'error', text: res.error || 'Import failed.' });
      }
    } catch (err) {
      setNavStatus({ type: 'error', text: err instanceof Error ? err.message : 'Upload failed.' });
    } finally {
      setNavBusy(false);
    }
  };

  const handleExport = async () => {
    setBusy(true);
    try {
      if (exportType === 'portfolio') {
        const res = await api.exportPortfolio({
          format: portfolioFormat,
          filename: filename.trim() || undefined,
          compress,
          include_manual: includeManual,
          ai_model: aiModel,
        });
        if (!res.success || !res.filename) {
          throw new Error(res.error || 'Export failed');
        }
        showToast(`Export ready: ${res.filename}`, 'success');
        window.open(`/api/export/download/${encodeURIComponent(res.filename)}`, '_blank');
        await loadRecent();
        setShowRecent(true);
      } else {
        let url = '';
        if (exportType === 'da1') {
          url = `/api/export/da1?year=${taxYear}&format=${taxFormat}`;
        } else if (exportType === 'wealth') {
          url = `/api/export/wealth?year=${taxYear}&format=${taxFormat}&include_manual=${includeManual}`;
        } else if (exportType === 'performance') {
          url = `/api/export/performance?period=${encodeURIComponent(perfPeriod)}&format=${taxFormat === 'csv' ? 'json' : taxFormat}`;
        } else if (exportType === 'transactions') {
          url = `/api/export/transactions?format=${taxFormat}`;
        } else {
          url = `/api/export/goals?format=${taxFormat === 'csv' ? 'json' : taxFormat}`;
        }
        window.open(url, '_blank');
        showToast('Report opened for download.', 'success');
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Export failed.', 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onClose={() => setOpen(false)} maxWidth="sm" fullWidth>
      <DialogTitle sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', pb: 1 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <DownloadRoundedIcon color="primary" />
          <span>Reports &amp; Export</span>
        </Box>
        <IconButton size="small" onClick={() => setOpen(false)} aria-label="Close export dialog">
          <CloseIcon />
        </IconButton>
      </DialogTitle>

      <DialogContent dividers sx={{ display: 'flex', flexDirection: 'column', gap: 2.25 }}>
        <FormControl fullWidth size="small">
          <InputLabel>Export Type</InputLabel>
          <Select
            label="Export Type"
            value={exportType}
            onChange={(e) => setExportType(e.target.value as ExportType)}
          >
            <MenuItem value="portfolio">Portfolio Data (JSON / CSV / Excel + AI)</MenuItem>
            <MenuItem value="da1">Swiss DA-1 Tax Form (Draft)</MenuItem>
            <MenuItem value="wealth">Swiss Wealth Statement (Consolidated)</MenuItem>
            <MenuItem value="performance">Performance Report</MenuItem>
            <MenuItem value="goals">Financial Goals Progress</MenuItem>
            <MenuItem value="transactions">Transaction &amp; Dividend Ledger</MenuItem>
          </Select>
        </FormControl>

        {/* Flex Tax XML Upload */}
        <Box
          sx={{
            p: 2,
            borderRadius: 3,
            border: `1px dashed ${theme.palette.divider}`,
            bgcolor: theme.palette.m3.surfaceContainerLow,
          }}
        >
          <Typography variant="subtitle2" gutterBottom>
            Import IBKR Flex Tax XML (Optional for DA-1 / ZH Tax)
          </Typography>
          <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center', flexWrap: 'wrap' }}>
            <Button component="label" variant="outlined" size="small" startIcon={<UploadFileRoundedIcon />}>
              {xmlFile ? xmlFile.name : 'Choose XML File'}
              <input
                type="file"
                hidden
                accept=".xml"
                onChange={(e) => {
                  setXmlFile(e.target.files?.[0] ?? null);
                  setXmlStatus(null);
                }}
              />
            </Button>
            <Button
              variant="contained"
              color="secondary"
              size="small"
              onClick={handleUploadXml}
              disabled={!xmlFile || xmlBusy}
            >
              {xmlBusy ? <CircularProgress size={16} color="inherit" /> : 'Upload XML'}
            </Button>
          </Box>
          {xmlStatus && (
            <Alert severity={xmlStatus.type} sx={{ mt: 1.5, py: 0.25 }}>
              {xmlStatus.text}
            </Alert>
          )}
        </Box>

        {/* Performance NAV History Import */}
        <Box
          sx={{
            p: 2,
            borderRadius: 3,
            border: `1px dashed ${theme.palette.divider}`,
            bgcolor: theme.palette.m3.surfaceContainerLow,
          }}
        >
          <Typography variant="subtitle2" gutterBottom>
            Import Performance NAV History (IBKR XML / CSV)
          </Typography>
          <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center', flexWrap: 'wrap' }}>
            <Button component="label" variant="outlined" size="small" startIcon={<UploadFileRoundedIcon />}>
              {navFile ? navFile.name : 'Choose XML / CSV'}
              <input
                type="file"
                hidden
                accept=".xml,.csv"
                onChange={(e) => {
                  setNavFile(e.target.files?.[0] ?? null);
                  setNavStatus(null);
                }}
              />
            </Button>
            <Button
              variant="contained"
              size="small"
              onClick={handleUploadNav}
              disabled={!navFile || navBusy}
            >
              {navBusy ? <CircularProgress size={16} color="inherit" /> : 'Import NAV'}
            </Button>
          </Box>
          {navStatus && (
            <Alert severity={navStatus.type} sx={{ mt: 1.5, py: 0.25 }}>
              {navStatus.text}
            </Alert>
          )}
        </Box>

        {exportType === 'portfolio' ? (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.75 }}>
            <FormControl fullWidth size="small">
              <InputLabel>Format</InputLabel>
              <Select
                label="Format"
                value={portfolioFormat}
                onChange={(e) => setPortfolioFormat(e.target.value as 'json' | 'csv' | 'excel')}
              >
                <MenuItem value="json">JSON — Structured data</MenuItem>
                <MenuItem value="csv">CSV — Spreadsheet bundle</MenuItem>
                <MenuItem value="excel">Excel — Complete workbook</MenuItem>
              </Select>
            </FormControl>

            <TextField
              size="small"
              fullWidth
              label="Custom Filename (optional)"
              placeholder="ibkr_portfolio_export"
              value={filename}
              onChange={(e) => setFilename(e.target.value)}
            />

            <AiModelSelect value={aiModel} onChange={setAiModel} label="AI Model for Export Insights" minWidth={240} />

            <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
              <FormControlLabel
                control={<Checkbox checked={compress} onChange={(e) => setCompress(e.target.checked)} />}
                label="Compress file"
              />
              <FormControlLabel
                control={<Checkbox checked={includeManual} onChange={(e) => setIncludeManual(e.target.checked)} />}
                label="Include manual assets"
              />
            </Box>
          </Box>
        ) : (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5 }}>
              {(exportType === 'da1' || exportType === 'wealth') && (
                <TextField
                  size="small"
                  type="number"
                  label="Tax Year"
                  value={taxYear}
                  onChange={(e) => setTaxYear(Number(e.target.value))}
                />
              )}
              {exportType === 'performance' && (
                <FormControl size="small">
                  <InputLabel>Period</InputLabel>
                  <Select label="Period" value={perfPeriod} onChange={(e) => setPerfPeriod(String(e.target.value))}>
                    <MenuItem value="YTD">YTD</MenuItem>
                    <MenuItem value="1Y">1 Year</MenuItem>
                    <MenuItem value="ALL">All Time</MenuItem>
                  </Select>
                </FormControl>
              )}
              <FormControl size="small">
                <InputLabel>Output Format</InputLabel>
                <Select
                  label="Output Format"
                  value={taxFormat}
                  onChange={(e) => setTaxFormat(e.target.value as 'txt' | 'csv' | 'json')}
                >
                  <MenuItem value="txt">Printable Text (.txt)</MenuItem>
                  {(exportType === 'da1' || exportType === 'wealth' || exportType === 'transactions') && (
                    <MenuItem value="csv">Spreadsheet (.csv)</MenuItem>
                  )}
                  <MenuItem value="json">Structured JSON</MenuItem>
                </Select>
              </FormControl>
            </Box>
            {exportType === 'wealth' && (
              <FormControlLabel
                control={<Checkbox checked={includeManual} onChange={(e) => setIncludeManual(e.target.checked)} />}
                label="Include manual assets (UBS, VIAC, India)"
              />
            )}
          </Box>
        )}

        <Divider />

        <Box>
          <Button
            size="small"
            startIcon={<HistoryRoundedIcon />}
            onClick={() => setShowRecent((v) => !v)}
          >
            {showRecent ? 'Hide' : 'Show'} Recent Exports ({recentExports.length})
          </Button>
          {showRecent && (
            <List dense sx={{ mt: 1, maxHeight: 170, overflowY: 'auto' }}>
              {recentExports.length === 0 ? (
                <Typography variant="caption" color="text.secondary" sx={{ px: 1 }}>
                  No recent export files found.
                </Typography>
              ) : (
                recentExports.slice(0, 12).map((item) => (
                  <ListItem
                    key={item.filename}
                    secondaryAction={
                      <Button
                        size="small"
                        component="a"
                        href={`/api/export/download/${encodeURIComponent(item.filename)}`}
                        target="_blank"
                      >
                        Download
                      </Button>
                    }
                    sx={{ px: 1, borderRadius: 2 }}
                  >
                    <ListItemText
                      primary={item.filename}
                      secondary={[item.format?.toUpperCase(), item.size_human || formatFileSize(item.size_bytes ?? item.size)]
                        .filter(Boolean)
                        .join(' · ')}
                      primaryTypographyProps={{ fontSize: '0.82rem', noWrap: true }}
                    />
                  </ListItem>
                ))
              )}
            </List>
          )}
        </Box>
      </DialogContent>

      <DialogActions sx={{ px: 3, py: 2, gap: 1 }}>
        <Button onClick={() => setOpen(false)} color="inherit">
          Close
        </Button>
        <Button
          variant="contained"
          startIcon={busy ? <CircularProgress size={16} color="inherit" /> : <DownloadRoundedIcon />}
          onClick={handleExport}
          disabled={busy}
        >
          {busy ? 'Generating...' : 'Export / Download'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};
