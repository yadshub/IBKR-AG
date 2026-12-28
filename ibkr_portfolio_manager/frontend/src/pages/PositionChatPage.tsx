import React, { useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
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
import ForumRoundedIcon from '@mui/icons-material/ForumRounded';
import SendRoundedIcon from '@mui/icons-material/SendRounded';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import TouchAppRoundedIcon from '@mui/icons-material/TouchAppRounded';
import { useSearchParams } from 'react-router-dom';
import { usePortfolioStore } from '../store/usePortfolioStore';
import { api } from '../services/api';
import { socketActions } from '../services/socket';
import { AiModelSelect } from '../components/AiModelSelect';
import { MarkdownView } from '../components/MarkdownView';
import { formatMoney, formatPercent } from '../utils/format';
import { EMPTY_POSITIONS, type PositionTickerDetails } from '../types/portfolio';

const SUGGESTIONS = [
  'What are recent news and events for this position?',
  'How is this position performing vs. my cost basis?',
  'What does this company do and what are its main risks?',
  'How does this position fit my overall portfolio strategy?',
];

export const PositionChatPage: React.FC = () => {
  const theme = useTheme();
  const [searchParams, setSearchParams] = useSearchParams();
  const rawPositions = usePortfolioStore((s) => s.portfolioData?.positions);
  const positions = rawPositions ?? EMPTY_POSITIONS;
  const selectedModel = usePortfolioStore((s) => s.selectedAiModel);
  const positionChatMap = usePortfolioStore((s) => s.positionChatMap);
  const positionChatLoading = usePortfolioStore((s) => s.positionChatLoading);
  const clearPositionChat = usePortfolioStore((s) => s.clearPositionChat);
  const setActiveSymbolStore = usePortfolioStore((s) => s.setActivePositionChatSymbol);

  const selectedSymbol = searchParams.get('symbol') || '';
  const [details, setDetails] = useState<PositionTickerDetails | null>(null);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [showFullSummary, setShowFullSummary] = useState(false);
  const [input, setInput] = useState('');

  const position = useMemo(
    () => positions.find((p) => p.Symbol === selectedSymbol),
    [positions, selectedSymbol],
  );

  const totalMv = useMemo(
    () => positions.reduce((sum, p) => sum + Number(p['Market Value'] || 0), 0),
    [positions],
  );

  const messages = positionChatMap[selectedSymbol] ?? [];
  const isSending = Boolean(positionChatLoading[selectedSymbol]);

  useEffect(() => {
    setActiveSymbolStore(selectedSymbol || null);
    setDetails(null);
    setShowFullSummary(false);
    if (!selectedSymbol) return;
    setDetailsLoading(true);
    api
      .getPositionDetails(selectedSymbol, position?.Exchange || 'EBS', position?.Currency || 'CHF')
      .then((res) => setDetails(res))
      .catch((err) =>
        setDetails({ success: false, error: err instanceof Error ? err.message : 'Unavailable' }),
      )
      .finally(() => setDetailsLoading(false));
  }, [position?.Currency, position?.Exchange, selectedSymbol, setActiveSymbolStore]);

  const handleSend = (text?: string) => {
    const msg = (text ?? input).trim();
    if (!msg || !selectedSymbol || isSending) return;
    socketActions.sendPositionChat(selectedSymbol, position, msg, selectedModel, details);
    if (!text) setInput('');
  };

  const c = details?.contract;
  const md = details?.market_data;
  const fmtOpt = (v?: number | null) =>
    v !== null && v !== undefined ? Number(v).toLocaleString('de-CH', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—';

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      <Card sx={{ borderLeft: `4px solid ${theme.palette.secondary.main}` }}>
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
              <ForumRoundedIcon color="secondary" />
              <Typography variant="h6" sx={{ fontWeight: 600 }}>
                Position Chat
              </Typography>
              {selectedSymbol && (
                <Chip size="small" label={selectedSymbol} color="secondary" variant="outlined" />
              )}
            </Box>

            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, flexWrap: 'wrap' }}>
              <FormControl size="small" sx={{ minWidth: 190 }}>
                <InputLabel>Position</InputLabel>
                <Select
                  label="Position"
                  value={selectedSymbol}
                  onChange={(e) => {
                    const sym = String(e.target.value);
                    setSearchParams(sym ? { symbol: sym } : {});
                  }}
                >
                  <MenuItem value="">Select a position...</MenuItem>
                  {positions.map((p) => (
                    <MenuItem key={p.Symbol} value={p.Symbol}>
                      {p.Symbol} — {String(p.CorporateName || p.Description || '').slice(0, 26)}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <AiModelSelect />
            </Box>
          </Box>

          {!selectedSymbol ? (
            <Box sx={{ py: 8, textAlign: 'center', color: 'text.secondary' }}>
              <TouchAppRoundedIcon sx={{ fontSize: 44, opacity: 0.45, mb: 1 }} />
              <Typography variant="body1" sx={{ fontWeight: 500 }}>
                Select a position above to analyze it with AI
              </Typography>
              <Typography variant="body2">
                Ask about recent events, fundamentals, valuation, or how it fits your portfolio.
              </Typography>
            </Box>
          ) : (
            <Box sx={{ mt: 2.5, display: 'flex', flexDirection: 'column', gap: 2.5 }}>
              {/* Live Position Metrics */}
              {position && (
                <Box
                  sx={{
                    p: 2,
                    borderRadius: 3,
                    bgcolor: theme.palette.m3.surfaceContainer,
                    display: 'grid',
                    gridTemplateColumns: { xs: 'repeat(2, 1fr)', md: 'repeat(5, 1fr)' },
                    gap: 2,
                  }}
                >
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Market Value
                    </Typography>
                    <Typography variant="subtitle2" className="tabular-nums" sx={{ fontWeight: 700 }}>
                      {formatMoney(Number(position['Market Value'] || 0), position.Currency || 'CHF')}
                    </Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Unrealized P&amp;L
                    </Typography>
                    <Typography
                      variant="subtitle2"
                      className="tabular-nums"
                      sx={{
                        fontWeight: 700,
                        color:
                          Number(position['Unrealized PnL'] || 0) >= 0
                            ? theme.palette.profit.main
                            : theme.palette.loss.main,
                      }}
                    >
                      {formatMoney(Number(position['Unrealized PnL'] || 0), position.Currency || 'CHF')}
                    </Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Avg Cost
                    </Typography>
                    <Typography variant="subtitle2" className="tabular-nums" sx={{ fontWeight: 600 }}>
                      {formatMoney(Number(position['Average Cost'] || 0), position.Currency || 'CHF')}
                    </Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Portfolio Weight
                    </Typography>
                    <Typography variant="subtitle2" className="tabular-nums" sx={{ fontWeight: 600 }}>
                      {formatPercent(totalMv > 0 ? (Number(position['Market Value'] || 0) / totalMv) * 100 : 0, 1)}
                    </Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Quantity
                    </Typography>
                    <Typography variant="subtitle2" className="tabular-nums" sx={{ fontWeight: 600 }}>
                      {Number(position.Position || 0).toLocaleString('de-CH')}
                    </Typography>
                  </Box>
                </Box>
              )}

              {/* IBKR Ticker Details */}
              {detailsLoading ? (
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, color: 'text.secondary' }}>
                  <CircularProgress size={16} />
                  <Typography variant="caption">Fetching live IBKR contract &amp; news context...</Typography>
                </Box>
              ) : details?.error && !c ? (
                <Alert severity="info">IBKR live details unavailable ({details.error}). Chat still works with cached context.</Alert>
              ) : (
                details && (
                  <Box
                    sx={{
                      p: 2,
                      borderRadius: 3,
                      border: `1px solid ${theme.palette.divider}`,
                      bgcolor: theme.palette.m3.surfaceContainerLow,
                    }}
                  >
                    {details.fundamentals?.summary && (
                      <Box sx={{ mb: 1.5 }}>
                        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 0.5 }}>
                          {c?.longName || c?.description || selectedSymbol}
                        </Typography>
                        <Typography
                          variant="body2"
                          color="text.secondary"
                          sx={
                            showFullSummary
                              ? undefined
                              : {
                                  display: '-webkit-box',
                                  WebkitLineClamp: 3,
                                  WebkitBoxOrient: 'vertical',
                                  overflow: 'hidden',
                                }
                          }
                        >
                          {details.fundamentals.summary}
                        </Typography>
                        <Button size="small" sx={{ mt: 0.5, px: 0 }} onClick={() => setShowFullSummary((v) => !v)}>
                          {showFullSummary ? 'Show Less' : 'Show More'}
                        </Button>
                      </Box>
                    )}

                    <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mb: 1.5 }}>
                      {c?.isin && <Chip size="small" variant="outlined" label={`ISIN: ${c.isin}`} />}
                      {(c?.primaryExch || c?.exchange) && (
                        <Chip size="small" variant="outlined" label={c.primaryExch || c.exchange} />
                      )}
                      {c?.industry && <Chip size="small" variant="outlined" label={c.industry} />}
                    </Box>

                    {md && (
                      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(120px, 1fr))', gap: 1 }}>
                        {[
                          ['Bid', fmtOpt(md.bid)],
                          ['Ask', fmtOpt(md.ask)],
                          ['Open', fmtOpt(md.open)],
                          ['Prev Close', fmtOpt(md.close)],
                          ['52W High', fmtOpt(md.week52High)],
                          ['52W Low', fmtOpt(md.week52Low)],
                        ].map(([label, val]) => (
                          <Box
                            key={label}
                            sx={{
                              p: 1,
                              borderRadius: 2,
                              bgcolor: theme.palette.m3.surfaceContainerLowest,
                              border: `1px solid ${theme.palette.divider}`,
                            }}
                          >
                            <Typography variant="caption" color="text.secondary">
                              {label}
                            </Typography>
                            <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 600 }}>
                              {val}
                            </Typography>
                          </Box>
                        ))}
                      </Box>
                    )}
                  </Box>
                )
              )}

              {/* Suggestions */}
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
                {SUGGESTIONS.map((s) => (
                  <Chip
                    key={s}
                    label={s}
                    size="small"
                    variant="outlined"
                    onClick={() => handleSend(s)}
                    sx={{ cursor: 'pointer' }}
                  />
                ))}
                {messages.length > 0 && (
                  <Tooltip title="Clear chat for this symbol">
                    <IconButton size="small" sx={{ ml: 'auto' }} onClick={() => clearPositionChat(selectedSymbol)}>
                      <DeleteOutlineRoundedIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                )}
              </Box>

              {/* Messages */}
              <Box
                sx={{
                  minHeight: 180,
                  maxHeight: 420,
                  overflowY: 'auto',
                  p: 2,
                  borderRadius: 3,
                  bgcolor: theme.palette.m3.surfaceContainerLowest,
                  border: `1px solid ${theme.palette.divider}`,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 1.5,
                }}
              >
                {messages.length === 0 ? (
                  <Typography variant="body2" color="text.secondary">
                    Start a conversation about <strong>{selectedSymbol}</strong> using the suggestions above or your own question.
                  </Typography>
                ) : (
                  messages.map((m, idx) => (
                    <Box
                      key={idx}
                      sx={{
                        alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
                        maxWidth: '86%',
                        p: 1.5,
                        borderRadius: 3,
                        bgcolor:
                          m.role === 'user'
                            ? theme.palette.m3.secondaryContainer
                            : theme.palette.m3.surfaceContainer,
                        color:
                          m.role === 'user'
                            ? theme.palette.m3.onSecondaryContainer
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
                {isSending && <CircularProgress size={20} color="secondary" />}
              </Box>

              {/* Input */}
              <Box sx={{ display: 'flex', gap: 1 }}>
                <TextField
                  fullWidth
                  size="small"
                  placeholder={`Ask about ${selectedSymbol}...`}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                />
                <Button
                  variant="contained"
                  color="secondary"
                  endIcon={<SendRoundedIcon />}
                  disabled={!input.trim() || isSending}
                  onClick={() => handleSend()}
                >
                  Send
                </Button>
              </Box>
            </Box>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};
