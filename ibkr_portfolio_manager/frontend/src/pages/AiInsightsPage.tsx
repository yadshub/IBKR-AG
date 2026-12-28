import React from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Typography,
  useTheme,
} from '@mui/material';
import AutoAwesomeRoundedIcon from '@mui/icons-material/AutoAwesomeRounded';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import CheckCircleRoundedIcon from '@mui/icons-material/CheckCircleRounded';
import SmartToyRoundedIcon from '@mui/icons-material/SmartToyRounded';
import ScheduleRoundedIcon from '@mui/icons-material/ScheduleRounded';
import LabelRoundedIcon from '@mui/icons-material/LabelRounded';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { socketActions } from '../services/socket';
import { AiModelSelect } from '../components/AiModelSelect';

export const AiInsightsPage: React.FC = () => {
  const theme = useTheme();
  const aiInsights = usePortfolioStore((s) => s.aiInsights);
  const aiLoading = usePortfolioStore((s) => s.aiLoading);
  const selectedModel = usePortfolioStore((s) => s.selectedAiModel);

  const isAiGenerated =
    aiInsights?.is_ai_generated !== false &&
    aiInsights?.swiss_context?.is_ai_generated !== false;
  const swiss = aiInsights?.swiss_context ?? {};
  const health = aiInsights?.portfolio_health ?? {};
  const recommendations = aiInsights?.recommendations ?? [];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      <Card sx={{ borderLeft: `4px solid ${theme.palette.primary.main}` }}>
        <CardContent sx={{ p: 3 }}>
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: 2,
              pb: 2,
              borderBottom: `1px solid ${theme.palette.divider}`,
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.25, flexWrap: 'wrap' }}>
              <AutoAwesomeRoundedIcon color="primary" />
              <Typography variant="h6" sx={{ fontWeight: 600 }}>
                AI Wealth Analysis
              </Typography>
              {aiLoading ? (
                <Chip
                  size="small"
                  icon={<CircularProgress size={12} color="inherit" />}
                  label="Analyzing..."
                  sx={{ bgcolor: theme.palette.m3.primaryContainer, color: theme.palette.m3.onPrimaryContainer }}
                />
              ) : aiInsights ? (
                <Chip
                  size="small"
                  icon={isAiGenerated ? <CheckCircleRoundedIcon fontSize="small" /> : <SmartToyRoundedIcon fontSize="small" />}
                  label={isAiGenerated ? 'Insight Ready' : 'Smart Fallback'}
                  sx={{
                    bgcolor: isAiGenerated
                      ? theme.palette.tertiary.container
                      : theme.palette.m3.errorContainer,
                    color: isAiGenerated
                      ? theme.palette.tertiary.onContainer
                      : theme.palette.m3.onErrorContainer,
                  }}
                />
              ) : (
                <Chip size="small" label="Standby" variant="outlined" />
              )}
            </Box>

            <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center', flexWrap: 'wrap' }}>
              <AiModelSelect />
              <Button
                variant="contained"
                startIcon={aiLoading ? <CircularProgress size={16} color="inherit" /> : <RefreshRoundedIcon />}
                disabled={aiLoading}
                onClick={() => socketActions.requestAiInsights(selectedModel)}
              >
                {aiLoading ? 'Generating...' : 'Generate Insights'}
              </Button>
            </Box>
          </Box>

          {/* Fallback Warning */}
          {swiss.failure_reason && (
            <Alert severity="error" sx={{ mt: 2 }}>
              <strong>AI Model Issue:</strong> {swiss.failure_reason}
              {swiss.ai_model_used ? ` (Model: ${swiss.ai_model_used})` : ''}
            </Alert>
          )}

          {/* Summary Band */}
          {aiInsights && (
            <Box
              sx={{
                mt: 2.5,
                p: 2.5,
                borderRadius: 3,
                bgcolor: theme.palette.m3.surfaceContainerHigh,
                display: 'grid',
                gridTemplateColumns: { xs: '1fr', md: '1fr 1fr 2fr' },
                gap: 2.5,
                alignItems: 'center',
              }}
            >
              <Box>
                <Typography variant="caption" color="text.secondary" sx={{ textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  Market Sentiment
                </Typography>
                <Typography variant="h6" sx={{ fontWeight: 700, mt: 0.25 }}>
                  {swiss.market_sentiment || 'Neutral'}
                </Typography>
                {!swiss.failure_reason && swiss.ai_model_used && (
                  <Typography variant="caption" color="text.secondary">
                    {swiss.ai_model_used}
                  </Typography>
                )}
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary" sx={{ textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  Health Score
                </Typography>
                <Typography
                  variant="h5"
                  className="tabular-nums"
                  sx={{
                    fontWeight: 700,
                    mt: 0.25,
                    color:
                      Number(health.overall_score || 0) >= 70
                        ? theme.palette.profit.main
                        : theme.palette.warningTone.main,
                  }}
                >
                  {health.overall_score ?? 0} / 100
                </Typography>
              </Box>
              <Typography variant="body2" color="text.secondary">
                {swiss.summary || 'Analysis complete.'}
              </Typography>
            </Box>
          )}

          {/* Empty State */}
          {!aiInsights && !aiLoading && (
            <Box sx={{ py: 7, textAlign: 'center', color: 'text.secondary' }}>
              <SmartToyRoundedIcon sx={{ fontSize: 44, opacity: 0.45, mb: 1 }} />
              <Typography variant="body1" sx={{ fontWeight: 500 }}>
                Ready to analyze your portfolio &amp; whole-wallet strategy
              </Typography>
              <Typography variant="body2">
                Choose a model above and click Generate Insights.
              </Typography>
            </Box>
          )}

          {/* Recommendations Grid */}
          {recommendations.length > 0 && (
            <Box
              sx={{
                mt: 3,
                display: 'grid',
                gridTemplateColumns: { xs: '1fr', md: 'repeat(2, 1fr)' },
                gap: 2,
              }}
            >
              {recommendations.map((rec, idx) => (
                <Card
                  key={`${rec.symbol || rec.title}-${idx}`}
                  sx={{
                    bgcolor: theme.palette.m3.surfaceContainer,
                    borderLeft: `4px solid ${theme.palette.primary.main}`,
                  }}
                >
                  <CardContent sx={{ p: 2.25 }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 1, mb: 1 }}>
                      <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                        {rec.symbol || rec.title || `Recommendation ${idx + 1}`}
                      </Typography>
                      <Chip
                        size="small"
                        label={rec.action || 'Hold'}
                        sx={{
                          bgcolor: theme.palette.m3.primaryContainer,
                          color: theme.palette.m3.onPrimaryContainer,
                          fontWeight: 600,
                        }}
                      />
                    </Box>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1.75 }}>
                      {rec.rationale || rec.description}
                    </Typography>
                    <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                      <Chip
                        size="small"
                        variant="outlined"
                        icon={<LabelRoundedIcon fontSize="small" />}
                        label={rec.priority || 'Medium'}
                      />
                      <Chip
                        size="small"
                        variant="outlined"
                        icon={<ScheduleRoundedIcon fontSize="small" />}
                        label={rec.time_horizon || 'Long Term'}
                      />
                      {rec.current_price !== undefined && rec.current_price !== null && (
                        <Chip size="small" variant="outlined" label={`Price: ${rec.current_price}`} className="tabular-nums" />
                      )}
                    </Box>
                  </CardContent>
                </Card>
              ))}
            </Box>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};
