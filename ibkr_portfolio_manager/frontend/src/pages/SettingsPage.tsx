import React, { useCallback, useEffect, useState } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Divider,
  Typography,
  useTheme,
} from '@mui/material';
import SettingsRoundedIcon from '@mui/icons-material/SettingsRounded';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import CurrencyExchangeRoundedIcon from '@mui/icons-material/CurrencyExchangeRounded';
import KeyRoundedIcon from '@mui/icons-material/KeyRounded';
import StorageRoundedIcon from '@mui/icons-material/StorageRounded';
import DeleteSweepRoundedIcon from '@mui/icons-material/DeleteSweepRounded';
import WifiRoundedIcon from '@mui/icons-material/WifiRounded';
import { api } from '../services/api';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { ConfirmDialog } from '../components/ConfirmDialog';
import type { DiagnosticsResponse } from '../types/portfolio';

export const SettingsPage: React.FC = () => {
  const theme = useTheme();
  const showToast = usePortfolioStore((s) => s.showToast);
  const fxRates = usePortfolioStore((s) => s.fxRates);
  const fxMeta = usePortfolioStore((s) => s.fxMeta);
  const setFxRates = usePortfolioStore((s) => s.setFxRates);
  const clearAiCache = usePortfolioStore((s) => s.clearAiCache);

  const [diag, setDiag] = useState<DiagnosticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [fxBusy, setFxBusy] = useState(false);
  const [clearConfirmOpen, setClearConfirmOpen] = useState(false);

  const loadDiagnostics = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getDiagnostics();
      if (res.success) setDiag(res);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load diagnostics.', 'error');
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadDiagnostics();
  }, [loadDiagnostics]);

  const handleRefreshFx = async () => {
    setFxBusy(true);
    try {
      const res = await api.getFxRates(true);
      if (res.success) {
        setFxRates(res);
        showToast(
          res.is_live
            ? `Live FX rates refreshed (${res.source}).`
            : 'Live FX providers unreachable; using static fallback rates.',
          res.is_live ? 'success' : 'warning',
        );
        await loadDiagnostics();
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'FX refresh failed.', 'error');
    } finally {
      setFxBusy(false);
    }
  };

  const apiKeyLabels: Record<string, string> = {
    google_gemini: 'Google Gemini API',
    anthropic_claude: 'Anthropic Claude API',
    newsapi: 'NewsAPI',
    alpha_vantage: 'Alpha Vantage',
    finnhub: 'Finnhub',
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <SettingsRoundedIcon color="primary" />
          <Typography variant="h6" sx={{ fontWeight: 600 }}>
            Settings &amp; System Diagnostics
          </Typography>
        </Box>
        <Button
          variant="outlined"
          startIcon={loading ? <CircularProgress size={16} /> : <RefreshRoundedIcon />}
          onClick={loadDiagnostics}
        >
          Refresh Status
        </Button>
      </Box>

      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '1fr 1fr' }, gap: 2.5 }}>
        {/* IBKR Connection & Monitoring */}
        <Card>
          <CardContent sx={{ p: 2.5 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
              <WifiRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                IBKR Connection &amp; Monitoring
              </Typography>
            </Box>
            {diag ? (
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.25 }}>
                {[
                  ['Endpoint', `${diag.ibkr.host}:${diag.ibkr.port} (clientId ${diag.ibkr.client_id})`],
                  ['Trading Mode', diag.ibkr.trading_mode.toUpperCase()],
                  ['Auto-Refresh Interval', `${diag.update_interval_sec}s`],
                ].map(([label, value]) => (
                  <Box key={label} sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Typography variant="body2" color="text.secondary">{label}</Typography>
                    <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 600 }}>{value}</Typography>
                  </Box>
                ))}
                <Divider sx={{ my: 0.5 }} />
                <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                  <Chip
                    size="small"
                    label={diag.ibkr.connected ? 'Connected' : 'Disconnected'}
                    sx={{
                      bgcolor: diag.ibkr.connected ? theme.palette.profit.bg : theme.palette.m3.errorContainer,
                      color: diag.ibkr.connected ? theme.palette.profit.main : theme.palette.m3.onErrorContainer,
                      fontWeight: 600,
                    }}
                  />
                  <Chip
                    size="small"
                    variant="outlined"
                    label={diag.ibkr.monitoring ? 'Live Monitor Active' : 'Monitor Idle'}
                  />
                  {diag.ibkr.simulation && <Chip size="small" color="warning" label="Simulation Mode" />}
                </Box>
              </Box>
            ) : (
              <Typography variant="body2" color="text.secondary">Loading...</Typography>
            )}
          </CardContent>
        </Card>

        {/* Live FX Rates */}
        <Card>
          <CardContent sx={{ p: 2.5 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2, flexWrap: 'wrap', gap: 1 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <CurrencyExchangeRoundedIcon color="secondary" />
                <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                  Live FX Rates (to CHF)
                </Typography>
              </Box>
              <Button
                size="small"
                variant="outlined"
                startIcon={fxBusy ? <CircularProgress size={14} /> : <RefreshRoundedIcon />}
                disabled={fxBusy}
                onClick={handleRefreshFx}
              >
                Refresh Live Rates
              </Button>
            </Box>

            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mb: 2 }}>
              <Chip
                size="small"
                label={`Source: ${fxMeta?.source ?? diag?.fx_status?.source ?? 'static_fallback'}`}
                sx={{
                  bgcolor:
                    (fxMeta?.is_live ?? diag?.fx_status?.is_live)
                      ? theme.palette.profit.bg
                      : theme.palette.warningTone.bg,
                  color:
                    (fxMeta?.is_live ?? diag?.fx_status?.is_live)
                      ? theme.palette.profit.main
                      : theme.palette.warningTone.main,
                  fontWeight: 600,
                }}
              />
              {(fxMeta?.updated_at || diag?.fx_status?.updated_at) && (
                <Typography variant="caption" color="text.secondary" sx={{ alignSelf: 'center' }}>
                  {new Date(fxMeta?.updated_at ?? diag!.fx_status.updated_at).toLocaleString('de-CH')}
                </Typography>
              )}
            </Box>

            <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(120px, 1fr))', gap: 1 }}>
              {Object.entries(fxRates).map(([ccy, rate]) => (
                <Box key={ccy} sx={{ p: 1.25, borderRadius: 2, bgcolor: theme.palette.m3.surfaceContainer }}>
                  <Typography variant="caption" color="text.secondary">{ccy} → CHF</Typography>
                  <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700 }}>
                    {Number(rate).toFixed(ccy === 'INR' || ccy === 'JPY' ? 5 : 4)}
                  </Typography>
                </Box>
              ))}
            </Box>
          </CardContent>
        </Card>

        {/* AI & External API Keys Health */}
        <Card>
          <CardContent sx={{ p: 2.5 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
              <KeyRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                AI &amp; External API Keys
              </Typography>
            </Box>
            {diag ? (
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.25 }}>
                {Object.entries(diag.api_keys).map(([key, configured]) => (
                  <Box key={key} sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Typography variant="body2">{apiKeyLabels[key] ?? key}</Typography>
                    <Chip
                      size="small"
                      label={configured ? 'Configured' : 'Missing'}
                      sx={{
                        bgcolor: configured ? theme.palette.profit.bg : theme.palette.m3.surfaceContainerHighest,
                        color: configured ? theme.palette.profit.main : theme.palette.text.secondary,
                        fontWeight: 600,
                      }}
                    />
                  </Box>
                ))}
                <Divider sx={{ my: 0.5 }} />
                <Typography variant="caption" color="text.secondary">
                  Default models: {diag.llm_defaults.gemini_model} · {diag.llm_defaults.claude_default_model} · {diag.llm_defaults.claude_haiku_model}
                </Typography>
              </Box>
            ) : (
              <Typography variant="body2" color="text.secondary">Loading...</Typography>
            )}
          </CardContent>
        </Card>

        {/* Local Storage & AI Cache */}
        <Card>
          <CardContent sx={{ p: 2.5 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
              <StorageRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Local Storage &amp; Browser Cache
              </Typography>
            </Box>
            {diag ? (
              <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5, mb: 2.5 }}>
                {[
                  ['Manual Assets', diag.storage_counts.manual_assets],
                  ['Transactions', diag.storage_counts.transactions],
                  ['Remittances', diag.storage_counts.remittances],
                  ['NAV History Points', diag.storage_counts.history_points],
                ].map(([label, count]) => (
                  <Box key={String(label)} sx={{ p: 1.5, borderRadius: 2.5, bgcolor: theme.palette.m3.surfaceContainer }}>
                    <Typography variant="caption" color="text.secondary">{label}</Typography>
                    <Typography variant="h6" className="tabular-nums" sx={{ fontWeight: 700 }}>{count}</Typography>
                  </Box>
                ))}
              </Box>
            ) : (
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Loading...</Typography>
            )}

            <Button
              variant="outlined"
              color="error"
              startIcon={<DeleteSweepRoundedIcon />}
              onClick={() => setClearConfirmOpen(true)}
            >
              Clear Cached AI Reports &amp; Chats
            </Button>
          </CardContent>
        </Card>
      </Box>

      <ConfirmDialog
        open={clearConfirmOpen}
        title="Clear Cached AI History?"
        description="This removes saved AI Insights, Deep Evaluation reports, and chat transcripts from your browser local storage."
        confirmLabel="Clear Cache"
        destructive
        onConfirm={() => {
          clearAiCache();
          showToast('Cached AI reports and chat history cleared.', 'success');
        }}
        onClose={() => setClearConfirmOpen(false)}
      />
    </Box>
  );
};
