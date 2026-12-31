import React, { useEffect, useMemo, useState } from 'react';
import {
  Box,
  Dialog,
  DialogContent,
  Divider,
  InputAdornment,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  TextField,
  Typography,
  useTheme,
} from '@mui/material';
import SearchIcon from '@mui/icons-material/Search';
import DashboardRoundedIcon from '@mui/icons-material/DashboardRounded';
import FormatListBulletedRoundedIcon from '@mui/icons-material/FormatListBulletedRounded';
import InsightsRoundedIcon from '@mui/icons-material/InsightsRounded';
import AutoAwesomeRoundedIcon from '@mui/icons-material/AutoAwesomeRounded';
import FactCheckRoundedIcon from '@mui/icons-material/FactCheckRounded';
import ForumRoundedIcon from '@mui/icons-material/ForumRounded';
import ChecklistRoundedIcon from '@mui/icons-material/ChecklistRounded';
import ExploreRoundedIcon from '@mui/icons-material/ExploreRounded';
import ShieldRoundedIcon from '@mui/icons-material/ShieldRounded';
import AccountBalanceWalletRoundedIcon from '@mui/icons-material/AccountBalanceWalletRounded';
import CurrencyExchangeRoundedIcon from '@mui/icons-material/CurrencyExchangeRounded';
import FileDownloadRoundedIcon from '@mui/icons-material/FileDownloadRounded';
import TrendingUpRoundedIcon from '@mui/icons-material/TrendingUpRounded';
import ReceiptLongRoundedIcon from '@mui/icons-material/ReceiptLongRounded';
import SettingsRoundedIcon from '@mui/icons-material/SettingsRounded';
import { useNavigate } from 'react-router-dom';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { EMPTY_POSITIONS } from '../types/portfolio';

interface CommandItem {
  id: string;
  label: string;
  subtitle: string;
  icon: React.ReactNode;
  action: () => void;
}

export const CommandPalette: React.FC = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  const open = usePortfolioStore((s) => s.commandPaletteOpen);
  const setOpen = usePortfolioStore((s) => s.setCommandPaletteOpen);
  const setExportModalOpen = usePortfolioStore((s) => s.setExportModalOpen);
  const rawPositions = usePortfolioStore((s) => s.portfolioData?.positions);
  const positions = rawPositions ?? EMPTY_POSITIONS;
  const [query, setQuery] = useState('');

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setOpen(!open);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, setOpen]);

  useEffect(() => {
    if (!open) setQuery('');
  }, [open]);

  const items = useMemo<CommandItem[]>(() => {
    const go = (path: string) => () => {
      navigate(path);
      setOpen(false);
    };
    const base: CommandItem[] = [
      { id: 'overview', label: 'Overview', subtitle: 'Net worth, P&L, performance chart & news', icon: <DashboardRoundedIcon />, action: go('/') },
      { id: 'positions', label: 'Positions', subtitle: 'Held stocks & ETFs cards', icon: <FormatListBulletedRoundedIcon />, action: go('/positions') },
      { id: 'analytics', label: 'Analytics', subtitle: 'Holdings matrix, sectors & Swiss tax', icon: <InsightsRoundedIcon />, action: go('/analytics') },
      { id: 'ai-insights', label: 'AI Insights', subtitle: 'AI wealth recommendations', icon: <AutoAwesomeRoundedIcon />, action: go('/ai-insights') },
      { id: 'evaluation', label: 'Evaluation', subtitle: 'Full portfolio health report & PDF', icon: <FactCheckRoundedIcon />, action: go('/evaluation') },
      { id: 'position-chat', label: 'Position Chat', subtitle: 'Ask AI about any holding', icon: <ForumRoundedIcon />, action: go('/position-chat') },
      { id: 'actions', label: 'Action Items', subtitle: 'Recommended next steps', icon: <ChecklistRoundedIcon />, action: go('/actions') },
      { id: 'wealth', label: 'Wealth & Goals', subtitle: 'Whole-wallet, Pillar 3a & look-through', icon: <ExploreRoundedIcon />, action: go('/wealth') },
      { id: 'scenarios', label: 'Risk & Scenarios', subtitle: 'Alerts, stress tests & rebalancing', icon: <ShieldRoundedIcon />, action: go('/scenarios') },
      { id: 'assets', label: 'Manual Assets', subtitle: 'VIAC, UBS, India NRE & other assets', icon: <AccountBalanceWalletRoundedIcon />, action: go('/assets') },
      { id: 'remittance', label: 'Remittance Tracker', subtitle: 'CHF to INR transfers', icon: <CurrencyExchangeRoundedIcon />, action: go('/remittance') },
      { id: 'transactions', label: 'Transactions', subtitle: 'Trades, dividends, withholding tax & Flex sync', icon: <ReceiptLongRoundedIcon />, action: go('/transactions') },
      { id: 'settings', label: 'Settings & Diagnostics', subtitle: 'IBKR status, live FX rates, API keys & cache', icon: <SettingsRoundedIcon />, action: go('/settings') },
      {
        id: 'reports',
        label: 'Reports & Export',
        subtitle: 'Portfolio JSON/CSV/Excel, DA-1, Wealth Statement & Flex XML',
        icon: <FileDownloadRoundedIcon />,
        action: () => {
          setOpen(false);
          setExportModalOpen(true);
        },
      },
    ];
    const posItems: CommandItem[] = positions.map((p) => ({
      id: `pos-${p.Symbol}`,
      label: `Position Chat: ${p.Symbol}`,
      subtitle: String(p.CorporateName || p.Description || 'Open AI analysis for this symbol'),
      icon: <TrendingUpRoundedIcon color="secondary" />,
      action: go(`/position-chat?symbol=${encodeURIComponent(p.Symbol)}`),
    }));
    return [...base, ...posItems];
  }, [navigate, positions, setExportModalOpen, setOpen]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (i) => i.label.toLowerCase().includes(q) || i.subtitle.toLowerCase().includes(q),
    );
  }, [items, query]);

  return (
    <Dialog open={open} onClose={() => setOpen(false)} maxWidth="sm" fullWidth>
      <Box sx={{ p: 2, pb: 1.5 }}>
        <TextField
          autoFocus
          fullWidth
          placeholder="Jump to view, action, or ticker symbol..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon />
                </InputAdornment>
              ),
            },
          }}
        />
      </Box>
      <Divider />
      <DialogContent sx={{ p: 1, maxHeight: 380 }}>
        {filtered.length === 0 ? (
          <Typography variant="body2" color="text.secondary" sx={{ p: 3, textAlign: 'center' }}>
            No matches for &ldquo;{query}&rdquo;.
          </Typography>
        ) : (
          <List disablePadding>
            {filtered.map((item) => (
              <ListItemButton
                key={item.id}
                onClick={item.action}
                sx={{
                  borderRadius: 2.5,
                  mb: 0.25,
                  '&:hover': { bgcolor: theme.palette.m3.surfaceContainerHighest },
                }}
              >
                <ListItemIcon sx={{ minWidth: 40, color: theme.palette.primary.main }}>
                  {item.icon}
                </ListItemIcon>
                <ListItemText
                  primary={item.label}
                  secondary={item.subtitle}
                  primaryTypographyProps={{ fontWeight: 500, fontSize: '0.9rem' }}
                  secondaryTypographyProps={{ fontSize: '0.78rem' }}
                />
              </ListItemButton>
            ))}
          </List>
        )}
      </DialogContent>
    </Dialog>
  );
};
