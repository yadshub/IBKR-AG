import React, { useState } from 'react';
import {
  AppBar,
  Badge,
  Box,
  Button,
  Chip,
  Divider,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Tooltip,
  Typography,
  useMediaQuery,
  useTheme,
} from '@mui/material';
import MenuRoundedIcon from '@mui/icons-material/MenuRounded';
import MenuOpenRoundedIcon from '@mui/icons-material/MenuOpenRounded';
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
import PowerSettingsNewRoundedIcon from '@mui/icons-material/PowerSettingsNewRounded';
import LightModeRoundedIcon from '@mui/icons-material/LightModeRounded';
import DarkModeRoundedIcon from '@mui/icons-material/DarkModeRounded';
import WifiRoundedIcon from '@mui/icons-material/WifiRounded';
import WifiOffRoundedIcon from '@mui/icons-material/WifiOffRounded';
import PowerRoundedIcon from '@mui/icons-material/PowerRounded';
import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import ReceiptLongRoundedIcon from '@mui/icons-material/ReceiptLongRounded';
import SettingsRoundedIcon from '@mui/icons-material/SettingsRounded';
import { useLocation, useNavigate } from 'react-router-dom';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { socketActions } from '../services/socket';
import { api } from '../services/api';
import { formatChf } from '../utils/format';
import { ConfirmDialog } from './ConfirmDialog';

const DRAWER_WIDTH = 264;
const RAIL_WIDTH = 80;

interface NavItem {
  label: string;
  path: string;
  icon: React.ReactNode;
  badgeCount?: number;
}

interface NavGroup {
  title: string;
  items: NavItem[];
}

const ROUTE_TITLES: Record<string, string> = {
  '/': 'Overview',
  '/positions': 'Portfolio Positions',
  '/analytics': 'Deep Analytics',
  '/ai-insights': 'AI Insights',
  '/evaluation': 'Deep Portfolio Evaluation',
  '/position-chat': 'Position Chat',
  '/actions': 'Action Items',
  '/wealth': 'Wealth & Goals',
  '/scenarios': 'Risk & Scenarios',
  '/assets': 'Manual Assets',
  '/remittance': 'Remittance Tracker',
  '/transactions': 'Transactions & Dividends',
  '/settings': 'Settings & Diagnostics',
};

interface AppShellProps {
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({ children }) => {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  const location = useLocation();
  const navigate = useNavigate();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [shutdownOpen, setShutdownOpen] = useState(false);

  const themeMode = usePortfolioStore((s) => s.themeMode);
  const toggleTheme = usePortfolioStore((s) => s.toggleTheme);
  const connectionStatus = usePortfolioStore((s) => s.connectionStatus);
  const portfolioData = usePortfolioStore((s) => s.portfolioData);
  const pendingActionsCount = usePortfolioStore((s) => s.pendingActionsCount);
  const setExportModalOpen = usePortfolioStore((s) => s.setExportModalOpen);
  const setCommandPaletteOpen = usePortfolioStore((s) => s.setCommandPaletteOpen);
  const showToast = usePortfolioStore((s) => s.showToast);

  const ibkrValue =
    portfolioData?.account?.ibkr_total_value !== undefined
      ? Number(portfolioData.account.ibkr_total_value)
      : Number(portfolioData?.account?.total_value ?? 0);
  const manualValue = Number(portfolioData?.manual_assets?.total_value_chf ?? 0);
  const netWorth = ibkrValue + manualValue;

  const isRail = !isMobile && collapsed;
  const currentDrawerWidth = isRail ? RAIL_WIDTH : DRAWER_WIDTH;
  const pageTitle = ROUTE_TITLES[location.pathname] ?? 'Portfolio Manager';

  const navGroups: NavGroup[] = [
    {
      title: 'Portfolio',
      items: [
        { label: 'Overview', path: '/', icon: <DashboardRoundedIcon /> },
        { label: 'Positions', path: '/positions', icon: <FormatListBulletedRoundedIcon /> },
        { label: 'Transactions', path: '/transactions', icon: <ReceiptLongRoundedIcon /> },
        { label: 'Analytics', path: '/analytics', icon: <InsightsRoundedIcon /> },
      ],
    },
    {
      title: 'AI Advisory',
      items: [
        { label: 'AI Insights', path: '/ai-insights', icon: <AutoAwesomeRoundedIcon /> },
        { label: 'Evaluation', path: '/evaluation', icon: <FactCheckRoundedIcon /> },
        { label: 'Position Chat', path: '/position-chat', icon: <ForumRoundedIcon /> },
        {
          label: 'Actions',
          path: '/actions',
          icon: <ChecklistRoundedIcon />,
          badgeCount: pendingActionsCount,
        },
      ],
    },
    {
      title: 'Wealth & Tax',
      items: [
        { label: 'Wealth & Goals', path: '/wealth', icon: <ExploreRoundedIcon /> },
        { label: 'Risk & Scenarios', path: '/scenarios', icon: <ShieldRoundedIcon /> },
        { label: 'Assets', path: '/assets', icon: <AccountBalanceWalletRoundedIcon /> },
        { label: 'Remittance', path: '/remittance', icon: <CurrencyExchangeRoundedIcon /> },
      ],
    },
  ];

  const handleNav = (path: string) => {
    navigate(path);
    if (isMobile) setMobileOpen(false);
  };

  const handleShutdown = async () => {
    try {
      await api.shutdown();
      showToast('Dashboard server shutdown initiated.', 'warning');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Shutdown failed.', 'error');
    }
  };

  const drawerContent = (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        bgcolor: theme.palette.m3.surfaceContainerLow,
        color: theme.palette.text.secondary,
        overflowX: 'hidden',
      }}
    >
      {/* Brand Header */}
      <Box
        sx={{
          px: isRail ? 1 : 2.5,
          py: 2.5,
          display: 'flex',
          alignItems: 'center',
          justifyContent: isRail ? 'center' : 'flex-start',
          gap: 1.5,
        }}
      >
        <Box
          component="img"
          src="/static/img/app_logo.svg?v=2"
          alt="Antigravity Logo"
          sx={{
            width: isRail ? 36 : 42,
            height: isRail ? 36 : 42,
            borderRadius: 2,
            flexShrink: 0,
            transition: 'all 0.2s ease',
          }}
        />
        {!isRail && (
          <Box sx={{ minWidth: 0 }}>
            <Typography
              variant="subtitle1"
              sx={{ fontWeight: 700, color: theme.palette.text.primary, lineHeight: 1.15 }}
              noWrap
            >
              Antigravity
            </Typography>
            <Typography variant="caption" color="text.secondary" noWrap>
              Swiss Wealth OS
            </Typography>
          </Box>
        )}
      </Box>

      {/* Grouped Navigation */}
      <Box sx={{ flex: 1, overflowY: 'auto', px: isRail ? 1 : 1.5, py: 0.25 }}>
        {navGroups.map((group, groupIdx) => (
          <Box key={group.title} sx={{ mb: 0.5 }}>
            {groupIdx > 0 && <Divider sx={{ my: 0.75, mx: isRail ? 0.5 : 1 }} />}
            {!isRail && (
              <Typography
                variant="caption"
                sx={{
                  px: 1.75,
                  py: 0.5,
                  display: 'block',
                  fontWeight: 600,
                  letterSpacing: '0.06em',
                  textTransform: 'uppercase',
                  color: theme.palette.m3.outline,
                }}
              >
                {group.title}
              </Typography>
            )}
            <List disablePadding sx={{ display: 'flex', flexDirection: 'column', gap: 0.4 }}>
              {group.items.map((item) => {
                const active =
                  item.path === '/'
                    ? location.pathname === '/'
                    : location.pathname.startsWith(item.path);

                const button = (
                  <ListItemButton
                    key={item.path}
                    onClick={() => handleNav(item.path)}
                    selected={active}
                    sx={{
                      minHeight: isRail ? 44 : 38,
                      py: 0.5,
                      px: isRail ? 0 : 1.75,
                      borderRadius: 7,
                      justifyContent: isRail ? 'center' : 'flex-start',
                      color: active
                        ? theme.palette.m3.onSecondaryContainer
                        : theme.palette.text.secondary,
                      '&.Mui-selected': {
                        bgcolor: theme.palette.m3.secondaryContainer,
                        color: theme.palette.m3.onSecondaryContainer,
                        '&:hover': {
                          bgcolor: theme.palette.m3.secondaryContainer,
                        },
                      },
                      '&:hover': {
                        bgcolor: theme.palette.m3.surfaceContainerHighest,
                      },
                    }}
                  >
                    <ListItemIcon
                      sx={{
                        minWidth: isRail ? 0 : 34,
                        color: 'inherit',
                        justifyContent: 'center',
                        alignItems: 'center',
                      }}
                    >
                      {item.badgeCount && item.badgeCount > 0 ? (
                        <Badge
                          badgeContent={item.badgeCount}
                          color="error"
                          max={99}
                          sx={{
                            display: 'inline-flex',
                            '& .MuiBadge-badge': { fontSize: '0.62rem', height: 15, minWidth: 15, top: 2, right: 0 },
                          }}
                        >
                          {item.icon}
                        </Badge>
                      ) : (
                        item.icon
                      )}
                    </ListItemIcon>
                    {!isRail && (
                      <ListItemText
                        primary={item.label}
                        primaryTypographyProps={{
                          fontSize: '0.875rem',
                          fontWeight: active ? 600 : 500,
                          noWrap: true,
                        }}
                      />
                    )}
                  </ListItemButton>
                );

                return isRail ? (
                  <Tooltip key={item.path} title={item.label} placement="right">
                    {button}
                  </Tooltip>
                ) : (
                  button
                );
              })}
            </List>
          </Box>
        ))}
      </Box>

      {/* Footer Actions */}
      <Divider sx={{ mx: isRail ? 1 : 2 }} />
      <Box sx={{ p: isRail ? 1 : 1.5, display: 'flex', flexDirection: 'column', gap: 0.5 }}>
        <Tooltip title={isRail ? 'Reports & Export' : ''} placement="right">
          <ListItemButton
            onClick={() => {
              (document.activeElement as HTMLElement | null)?.blur();
              setExportModalOpen(true);
              if (isMobile) setMobileOpen(false);
            }}
            sx={{ borderRadius: 7, justifyContent: isRail ? 'center' : 'flex-start', px: isRail ? 0 : 1.75 }}
          >
            <ListItemIcon sx={{ minWidth: isRail ? 0 : 34, justifyContent: 'center', color: theme.palette.primary.main }}>
              <FileDownloadRoundedIcon />
            </ListItemIcon>
            {!isRail && (
              <ListItemText
                primary="Reports & Export"
                primaryTypographyProps={{ fontSize: '0.875rem', fontWeight: 500 }}
              />
            )}
          </ListItemButton>
        </Tooltip>

        {!isMobile && (
          <Tooltip title={isRail ? 'Expand menu' : ''} placement="right">
            <ListItemButton
              onClick={() => setCollapsed((v) => !v)}
              sx={{ borderRadius: 7, justifyContent: isRail ? 'center' : 'flex-start', px: isRail ? 0 : 1.75 }}
            >
              <ListItemIcon sx={{ minWidth: isRail ? 0 : 34, justifyContent: 'center', color: 'inherit' }}>
                {isRail ? <MenuRoundedIcon /> : <MenuOpenRoundedIcon />}
              </ListItemIcon>
              {!isRail && (
                <ListItemText primary="Collapse" primaryTypographyProps={{ fontSize: '0.875rem' }} />
              )}
            </ListItemButton>
          </Tooltip>
        )}

        <Tooltip title={isRail ? 'Settings' : ''} placement="right">
          <ListItemButton
            onClick={() => handleNav('/settings')}
            selected={location.pathname === '/settings'}
            sx={{ borderRadius: 7, justifyContent: isRail ? 'center' : 'flex-start', px: isRail ? 0 : 1.75 }}
          >
            <ListItemIcon sx={{ minWidth: isRail ? 0 : 34, justifyContent: 'center', color: 'inherit' }}>
              <SettingsRoundedIcon />
            </ListItemIcon>
            {!isRail && (
              <ListItemText primary="Settings" primaryTypographyProps={{ fontSize: '0.875rem' }} />
            )}
          </ListItemButton>
        </Tooltip>

        <Tooltip title={isRail ? 'Shutdown Server' : ''} placement="right">
          <ListItemButton
            onClick={() => setShutdownOpen(true)}
            sx={{
              borderRadius: 7,
              justifyContent: isRail ? 'center' : 'flex-start',
              px: isRail ? 0 : 1.75,
              color: theme.palette.error.main,
            }}
          >
            <ListItemIcon sx={{ minWidth: isRail ? 0 : 34, justifyContent: 'center', color: 'inherit' }}>
              <PowerSettingsNewRoundedIcon />
            </ListItemIcon>
            {!isRail && (
              <ListItemText primary="Shutdown" primaryTypographyProps={{ fontSize: '0.875rem' }} />
            )}
          </ListItemButton>
        </Tooltip>
      </Box>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh', bgcolor: theme.palette.background.default }}>
      {/* Navigation Drawer / Rail */}
      <Box
        component="nav"
        sx={{
          width: { md: currentDrawerWidth },
          flexShrink: { md: 0 },
          transition: 'width 0.25s ease',
        }}
      >
        {isMobile ? (
          <Drawer
            variant="temporary"
            open={mobileOpen}
            onClose={() => setMobileOpen(false)}
            ModalProps={{ keepMounted: true }}
            sx={{
              '& .MuiDrawer-paper': {
                width: DRAWER_WIDTH,
                borderRight: `1px solid ${theme.palette.divider}`,
              },
            }}
          >
            {drawerContent}
          </Drawer>
        ) : (
          <Drawer
            variant="permanent"
            open
            sx={{
              '& .MuiDrawer-paper': {
                width: currentDrawerWidth,
                boxSizing: 'border-box',
                borderRight: `1px solid ${theme.palette.divider}`,
                transition: 'width 0.25s ease',
              },
            }}
          >
            {drawerContent}
          </Drawer>
        )}
      </Box>

      {/* Main Content */}
      <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
        <AppBar
          position="sticky"
          elevation={0}
          sx={{
            bgcolor: theme.palette.m3.surface,
            color: theme.palette.text.primary,
            borderBottom: `1px solid ${theme.palette.divider}`,
          }}
        >
          <Toolbar sx={{ gap: 1.5, minHeight: { xs: 60, sm: 64 }, px: { xs: 1.5, sm: 3 } }}>
            {isMobile && (
              <IconButton edge="start" onClick={() => setMobileOpen(true)} aria-label="Open menu">
                <MenuRoundedIcon />
              </IconButton>
            )}

            <Typography variant="h6" sx={{ fontWeight: 500, mr: 'auto' }} noWrap>
              {pageTitle}
            </Typography>

            <Tooltip title="Quick jump (Ctrl+K)">
              <Chip
                icon={<SearchRoundedIcon fontSize="small" />}
                label="Search · Ctrl+K"
                size="small"
                variant="outlined"
                onClick={() => {
                  (document.activeElement as HTMLElement | null)?.blur();
                  setCommandPaletteOpen(true);
                }}
                sx={{
                  display: { xs: 'none', lg: 'inline-flex' },
                  cursor: 'pointer',
                  borderColor: theme.palette.divider,
                  color: theme.palette.text.secondary,
                }}
              />
            </Tooltip>

            {/* IBKR Connection Chip */}
            {(() => {
              const isSim = Boolean(connectionStatus.connected && connectionStatus.simulation);
              const chipTooltip =
                connectionStatus.error ||
                (isSim
                  ? 'Showing simulated mock data — IBKR TWS/Gateway is not connected'
                  : connectionStatus.connected
                    ? `Connected on port ${connectionStatus.port ?? ''}`
                    : 'Not connected to IBKR TWS/Gateway');
              const chipLabel = isSim
                ? 'Simulation (Mock)'
                : connectionStatus.connected
                  ? `Connected${connectionStatus.trading_mode ? ` (${connectionStatus.trading_mode})` : ''}`
                  : 'Disconnected';
              const chipBg = isSim
                ? 'rgba(245, 158, 11, 0.16)'
                : connectionStatus.connected
                  ? theme.palette.profit.bg
                  : theme.palette.m3.errorContainer;
              const chipColor = isSim
                ? theme.palette.warning.main
                : connectionStatus.connected
                  ? theme.palette.profit.main
                  : theme.palette.m3.onErrorContainer;
              return (
                <Tooltip title={chipTooltip}>
                  <Chip
                    size="small"
                    icon={
                      connectionStatus.connected ? (
                        <WifiRoundedIcon fontSize="small" />
                      ) : (
                        <WifiOffRoundedIcon fontSize="small" />
                      )
                    }
                    label={chipLabel}
                    sx={{
                      bgcolor: chipBg,
                      color: chipColor,
                      display: { xs: 'none', sm: 'inline-flex' },
                    }}
                  />
                </Tooltip>
              );
            })()}

            {/* Connect / Disconnect Button */}
            <Button
              size="small"
              variant="contained"
              color={connectionStatus.connected ? 'inherit' : 'primary'}
              startIcon={<PowerRoundedIcon fontSize="small" />}
              onClick={() =>
                connectionStatus.connected
                  ? socketActions.disconnectIbkr()
                  : socketActions.connectIbkr()
              }
              sx={
                connectionStatus.connected
                  ? {
                      bgcolor: theme.palette.m3.surfaceContainerHighest,
                      color: theme.palette.text.primary,
                      '&:hover': { bgcolor: theme.palette.m3.surfaceContainerHigh },
                    }
                  : undefined
              }
            >
              {connectionStatus.connected ? 'Disconnect' : 'Connect'}
            </Button>

            {/* Net Worth Pill */}
            <Chip
              icon={<AccountBalanceWalletRoundedIcon fontSize="small" />}
              label={portfolioData ? formatChf(netWorth) : 'CHF —'}
              className="tabular-nums mono"
              sx={{
                display: { xs: 'none', md: 'inline-flex' },
                bgcolor: theme.palette.m3.primaryContainer,
                color: theme.palette.m3.onPrimaryContainer,
                fontWeight: 700,
              }}
            />

            {/* Theme Toggle */}
            <Tooltip title={themeMode === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}>
              <IconButton onClick={toggleTheme} aria-label="Toggle color theme">
                {themeMode === 'dark' ? <LightModeRoundedIcon /> : <DarkModeRoundedIcon />}
              </IconButton>
            </Tooltip>
          </Toolbar>
        </AppBar>

        {/* Route Content */}
        <Box
          component="main"
          sx={{
            flex: 1,
            p: { xs: 2, sm: 3 },
            maxWidth: 1600,
            width: '100%',
            mx: 'auto',
          }}
        >
          {children}
        </Box>
      </Box>

      <ConfirmDialog
        open={shutdownOpen}
        title="Shutdown Dashboard Server?"
        description="This will disconnect from IBKR and terminate the local Flask dashboard process."
        confirmLabel="Shutdown"
        destructive
        onConfirm={handleShutdown}
        onClose={() => setShutdownOpen(false)}
      />
    </Box>
  );
};
