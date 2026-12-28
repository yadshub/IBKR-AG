import React, { useState } from 'react';
import {
  Alert,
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
  Divider,
  IconButton,
  TextField,
  Tooltip,
  Typography,
  useTheme,
} from '@mui/material';
import FactCheckRoundedIcon from '@mui/icons-material/FactCheckRounded';
import HelpOutlineRoundedIcon from '@mui/icons-material/HelpOutlineRounded';
import PictureAsPdfRoundedIcon from '@mui/icons-material/PictureAsPdfRounded';
import SendRoundedIcon from '@mui/icons-material/SendRounded';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import AutoFixHighRoundedIcon from '@mui/icons-material/AutoFixHighRounded';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { socketActions } from '../services/socket';
import { api } from '../services/api';
import { AiModelSelect } from '../components/AiModelSelect';
import { MarkdownView } from '../components/MarkdownView';

export const EvaluationPage: React.FC = () => {
  const theme = useTheme();
  const evaluation = usePortfolioStore((s) => s.evaluation);
  const loading = usePortfolioStore((s) => s.evaluationLoading);
  const selectedModel = usePortfolioStore((s) => s.selectedAiModel);
  const chatHistory = usePortfolioStore((s) => s.evalChatHistory);
  const chatLoading = usePortfolioStore((s) => s.evalChatLoading);
  const clearEvalChat = usePortfolioStore((s) => s.clearEvalChat);
  const showToast = usePortfolioStore((s) => s.showToast);

  const [helpOpen, setHelpOpen] = useState(false);
  const [pdfBusy, setPdfBusy] = useState(false);
  const [chatInput, setChatInput] = useState('');

  const evalDetails = evaluation?.evaluation;
  const score = Number(evalDetails?.overall_health_score ?? 0);
  const scoreColor =
    score >= 80
      ? theme.palette.profit.main
      : score >= 60
        ? theme.palette.warningTone.main
        : theme.palette.loss.main;

  const handleExportPdf = async () => {
    if (!evaluation) return;
    setPdfBusy(true);
    try {
      await api.exportEvaluationPdf(evaluation);
      showToast('Evaluation PDF downloaded.', 'success');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'PDF export failed.', 'error');
    } finally {
      setPdfBusy(false);
    }
  };

  const handleSendChat = () => {
    const trimmed = chatInput.trim();
    if (!trimmed || chatLoading) return;
    socketActions.sendEvaluationChat(trimmed, selectedModel);
    setChatInput('');
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      <Card sx={{ borderLeft: `4px solid ${theme.palette.tertiary.main}` }}>
        <CardContent sx={{ p: 3 }}>
          {/* Header */}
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
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.25 }}>
              <FactCheckRoundedIcon sx={{ color: theme.palette.tertiary.main }} />
              <Typography variant="h6" sx={{ fontWeight: 600 }}>
                Deep Portfolio Evaluation
              </Typography>
              <Tooltip title="About Deep Portfolio Evaluation">
                <IconButton size="small" onClick={() => setHelpOpen(true)}>
                  <HelpOutlineRoundedIcon fontSize="small" />
                </IconButton>
              </Tooltip>
            </Box>

            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, flexWrap: 'wrap' }}>
              <AiModelSelect />
              <Button
                variant="contained"
                startIcon={loading ? <CircularProgress size={16} color="inherit" /> : <AutoFixHighRoundedIcon />}
                disabled={loading}
                onClick={() => socketActions.requestPortfolioEvaluation(selectedModel)}
              >
                {loading ? 'Evaluating...' : 'Generate Report'}
              </Button>
              {evalDetails && !evaluation?.error && (
                <Button
                  variant="outlined"
                  startIcon={pdfBusy ? <CircularProgress size={16} /> : <PictureAsPdfRoundedIcon />}
                  disabled={pdfBusy}
                  onClick={handleExportPdf}
                >
                  Export PDF
                </Button>
              )}
            </Box>
          </Box>

          {/* Error state */}
          {evaluation?.error && (
            <Alert severity="error" sx={{ mt: 2.5 }}>
              <strong>Generation Failed:</strong> {evaluation.error}
            </Alert>
          )}

          {/* Empty state */}
          {!evalDetails && !loading && !evaluation?.error && (
            <Box sx={{ py: 8, textAlign: 'center', color: 'text.secondary' }}>
              <FactCheckRoundedIcon sx={{ fontSize: 44, opacity: 0.45, mb: 1 }} />
              <Typography variant="body1" sx={{ fontWeight: 500 }}>
                Ready to generate deep evaluation report
              </Typography>
              <Typography variant="body2">
                Analyzes asset allocation, look-through concentration, Swiss tax efficiency, and strategic outlook.
              </Typography>
            </Box>
          )}

          {/* Report Body */}
          {evalDetails && !evaluation?.error && (
            <Box sx={{ mt: 3, display: 'flex', flexDirection: 'column', gap: 3 }}>
              {/* Score Hero Banner */}
              <Box
                sx={{
                  p: 3,
                  borderRadius: 4,
                  bgcolor: theme.palette.m3.surfaceContainer,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  textAlign: 'center',
                  gap: 1.5,
                }}
              >
                <Box sx={{ position: 'relative', display: 'inline-flex' }}>
                  <CircularProgress
                    variant="determinate"
                    value={Math.min(100, Math.max(0, score))}
                    size={96}
                    thickness={5}
                    sx={{ color: scoreColor }}
                  />
                  <Box
                    sx={{
                      inset: 0,
                      position: 'absolute',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                    }}
                  >
                    <Typography variant="h5" className="tabular-nums" sx={{ fontWeight: 700, color: scoreColor }}>
                      {score}
                    </Typography>
                  </Box>
                </Box>
                <Typography variant="caption" color="text.secondary" sx={{ textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                  Overall Portfolio Health (/100)
                </Typography>
                <Typography variant="body1" sx={{ maxWidth: 820, fontStyle: 'italic' }}>
                  &ldquo;{evalDetails.executive_summary}&rdquo;
                </Typography>
                <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', justifyContent: 'center' }}>
                  {evalDetails.evaluation_date && <Chip size="small" label={`Evaluated: ${evalDetails.evaluation_date}`} />}
                  {evalDetails.risk_profile && <Chip size="small" label={`Risk: ${evalDetails.risk_profile}`} />}
                  {evaluation?.ai_model_used && <Chip size="small" variant="outlined" label={evaluation.ai_model_used} />}
                </Box>
              </Box>

              {/* Strengths & Areas for Improvement */}
              {((evalDetails.strengths?.length ?? 0) > 0 || (evalDetails.areas_for_improvement?.length ?? 0) > 0) && (
                <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 2 }}>
                  {(evalDetails.strengths?.length ?? 0) > 0 && (
                    <Box
                      sx={{
                        p: 2.5,
                        borderRadius: 3,
                        bgcolor: theme.palette.profit.bg,
                        borderLeft: `4px solid ${theme.palette.profit.main}`,
                      }}
                    >
                      <Typography variant="subtitle2" sx={{ color: theme.palette.profit.main, mb: 1, fontWeight: 700 }}>
                        Strengths
                      </Typography>
                      <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
                        {evalDetails.strengths!.map((s, i) => (
                          <li key={i}>
                            <Typography variant="body2">{s}</Typography>
                          </li>
                        ))}
                      </Box>
                    </Box>
                  )}

                  {(evalDetails.areas_for_improvement?.length ?? 0) > 0 && (
                    <Box
                      sx={{
                        p: 2.5,
                        borderRadius: 3,
                        bgcolor: theme.palette.loss.bg,
                        borderLeft: `4px solid ${theme.palette.loss.main}`,
                      }}
                    >
                      <Typography variant="subtitle2" sx={{ color: theme.palette.loss.main, mb: 1, fontWeight: 700 }}>
                        Areas for Improvement
                      </Typography>
                      <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
                        {evalDetails.areas_for_improvement!.map((s, i) => (
                          <li key={i}>
                            <Typography variant="body2">{s}</Typography>
                          </li>
                        ))}
                      </Box>
                    </Box>
                  )}
                </Box>
              )}

              {/* Detailed Markdown Analysis */}
              {evalDetails.detailed_analysis && (
                <Box sx={{ maxWidth: 940, mx: 'auto', width: '100%' }}>
                  <MarkdownView content={evalDetails.detailed_analysis} />
                </Box>
              )}

              {/* Strategic Outlook */}
              {evalDetails.strategic_outlook && (
                <Box
                  sx={{
                    p: 2.5,
                    borderRadius: 3,
                    bgcolor: theme.palette.m3.surfaceContainer,
                    borderTop: `2px solid ${theme.palette.tertiary.main}`,
                  }}
                >
                  <Typography variant="subtitle2" sx={{ color: theme.palette.tertiary.main, fontWeight: 700, mb: 0.75 }}>
                    Strategic Outlook
                  </Typography>
                  <Typography variant="body2">{evalDetails.strategic_outlook}</Typography>
                </Box>
              )}

              {/* Follow-up Chat */}
              {evaluation?.is_ai_generated && (
                <>
                  <Divider />
                  <Box>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1.5 }}>
                      <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                        Ask a Follow-up Question
                      </Typography>
                      {chatHistory.length > 0 && (
                        <Tooltip title="Clear chat history">
                          <IconButton size="small" onClick={clearEvalChat}>
                            <DeleteOutlineRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                    </Box>

                    <Box
                      sx={{
                        maxHeight: 380,
                        overflowY: 'auto',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 1.5,
                        p: 2,
                        mb: 2,
                        borderRadius: 3,
                        bgcolor: theme.palette.m3.surfaceContainerLowest,
                        border: `1px solid ${theme.palette.divider}`,
                      }}
                    >
                      {chatHistory.length === 0 ? (
                        <Typography variant="body2" color="text.secondary">
                          Ask about specific recommendations, Swiss tax optimizations, or ETF alternatives.
                        </Typography>
                      ) : (
                        chatHistory.map((m, i) => (
                          <Box
                            key={i}
                            sx={{
                              alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
                              maxWidth: '85%',
                              p: 1.5,
                              borderRadius: 3,
                              bgcolor:
                                m.role === 'user'
                                  ? theme.palette.m3.primaryContainer
                                  : theme.palette.m3.surfaceContainer,
                              color:
                                m.role === 'user'
                                  ? theme.palette.m3.onPrimaryContainer
                                  : theme.palette.text.primary,
                            }}
                          >
                            {m.role === 'assistant' ? (
                              <MarkdownView content={m.content} />
                            ) : (
                              <Typography variant="body2">{m.content}</Typography>
                            )}
                          </Box>
                        ))
                      )}
                      {chatLoading && <CircularProgress size={20} />}
                    </Box>

                    <Box sx={{ display: 'flex', gap: 1 }}>
                      <TextField
                        fullWidth
                        size="small"
                        placeholder="E.g., Which Swiss ETF should I consider instead?"
                        value={chatInput}
                        onChange={(e) => setChatInput(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && handleSendChat()}
                      />
                      <Button
                        variant="contained"
                        endIcon={<SendRoundedIcon />}
                        disabled={!chatInput.trim() || chatLoading}
                        onClick={handleSendChat}
                      >
                        Send
                      </Button>
                    </Box>
                  </Box>
                </>
              )}
            </Box>
          )}
        </CardContent>
      </Card>

      {/* Help Dialog */}
      <Dialog open={helpOpen} onClose={() => setHelpOpen(false)} maxWidth="xs" fullWidth>
        <DialogTitle>About Deep Portfolio Evaluation</DialogTitle>
        <DialogContent>
          <Typography variant="body2" paragraph>
            Generates an AI-powered Swiss wealth management report covering asset allocation,
            concentration risk, Swiss tax efficiency (Verrechnungssteuer &amp; DA-1), and strategic outlook.
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Informational only — not financial or tax advice. Verify figures and official ESTV rates before filing.
          </Typography>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setHelpOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
