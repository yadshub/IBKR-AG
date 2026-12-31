import React, { useEffect, useMemo } from 'react';
import { HashRouter, Navigate, Route, Routes } from 'react-router-dom';
import { CssBaseline, ThemeProvider } from '@mui/material';
import { createM3Theme } from './theme/m3Theme';
import { usePortfolioStore } from './store/usePortfolioStore';
import { initSocket } from './services/socket';
import { AppShell } from './components/AppShell';
import { ErrorBoundary } from './components/ErrorBoundary';
import { ExportDialog } from './components/ExportDialog';
import { CommandPalette } from './components/CommandPalette';
import { ToastHost } from './components/ToastHost';
import { OverviewPage } from './pages/OverviewPage';
import { PositionsPage } from './pages/PositionsPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { AiInsightsPage } from './pages/AiInsightsPage';
import { EvaluationPage } from './pages/EvaluationPage';
import { PositionChatPage } from './pages/PositionChatPage';
import { WealthGoalsPage } from './pages/WealthGoalsPage';
import { RiskScenariosPage } from './pages/RiskScenariosPage';
import { ManualAssetsPage } from './pages/ManualAssetsPage';
import { RemittancePage } from './pages/RemittancePage';
import { ActionsPage } from './pages/ActionsPage';
import { TransactionsPage } from './pages/TransactionsPage';
import { SettingsPage } from './pages/SettingsPage';

export const App: React.FC = () => {
  const themeMode = usePortfolioStore((s) => s.themeMode);
  const theme = useMemo(() => createM3Theme(themeMode), [themeMode]);

  useEffect(() => {
    initSocket();
  }, []);

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <HashRouter>
        <ErrorBoundary>
          <AppShell>
            <Routes>
              <Route path="/" element={<OverviewPage />} />
              <Route path="/positions" element={<PositionsPage />} />
              <Route path="/analytics" element={<AnalyticsPage />} />
              <Route path="/ai-insights" element={<AiInsightsPage />} />
              <Route path="/evaluation" element={<EvaluationPage />} />
              <Route path="/position-chat" element={<PositionChatPage />} />
              <Route path="/wealth" element={<WealthGoalsPage />} />
              <Route path="/scenarios" element={<RiskScenariosPage />} />
              <Route path="/assets" element={<ManualAssetsPage />} />
              <Route path="/remittance" element={<RemittancePage />} />
              <Route path="/transactions" element={<TransactionsPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="/actions" element={<ActionsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </AppShell>
          <ExportDialog />
          <CommandPalette />
          <ToastHost />
        </ErrorBoundary>
      </HashRouter>
    </ThemeProvider>
  );
};

export default App;
