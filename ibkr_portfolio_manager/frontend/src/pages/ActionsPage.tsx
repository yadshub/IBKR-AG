import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  IconButton,
  Tooltip,
  Typography,
  useTheme,
} from '@mui/material';
import ChecklistRoundedIcon from '@mui/icons-material/ChecklistRounded';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import PlayArrowRoundedIcon from '@mui/icons-material/PlayArrowRounded';
import CheckRoundedIcon from '@mui/icons-material/CheckRounded';
import CloseRoundedIcon from '@mui/icons-material/CloseRounded';
import UndoRoundedIcon from '@mui/icons-material/UndoRounded';
import BoltRoundedIcon from '@mui/icons-material/BoltRounded';
import CheckCircleOutlineRoundedIcon from '@mui/icons-material/CheckCircleOutlineRounded';
import { api } from '../services/api';
import { usePortfolioStore } from '../store/usePortfolioStore';
import type { ActionItem } from '../types/portfolio';

type FilterKey = 'all' | 'immediate' | 'short_term' | 'medium_term' | 'completed';

export const ActionsPage: React.FC = () => {
  const theme = useTheme();
  const showToast = usePortfolioStore((s) => s.showToast);
  const setPendingActionsCount = usePortfolioStore((s) => s.setPendingActionsCount);

  const [items, setItems] = useState<ActionItem[]>([]);
  const [filter, setFilter] = useState<FilterKey>('all');
  const [loading, setLoading] = useState(true);

  const loadItems = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getActionItems();
      if (res.success) {
        const list = res.items ?? [];
        setItems(list);
        const pending =
          res.summary?.pending ??
          list.filter((i) => i.status !== 'completed' && i.status !== 'dismissed').length;
        setPendingActionsCount(pending);
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load action items.', 'error');
    } finally {
      setLoading(false);
    }
  }, [setPendingActionsCount, showToast]);

  useEffect(() => {
    loadItems();
  }, [loadItems]);

  const counts = useMemo(() => {
    const pending = items.filter((i) => i.status === 'pending').length;
    const inProgress = items.filter((i) => i.status === 'in_progress').length;
    const completed = items.filter((i) => i.status === 'completed').length;
    return { pending, inProgress, completed };
  }, [items]);

  const filtered = useMemo(() => {
    if (filter === 'completed') return items.filter((i) => i.status === 'completed');
    if (filter === 'all') return items.filter((i) => i.status !== 'completed');
    return items.filter((i) => i.priority === filter && i.status !== 'completed');
  }, [filter, items]);

  const handleTransition = async (itemId: string, action: 'start' | 'complete' | 'dismiss' | 'reset') => {
    try {
      await api.actionItemTransition(itemId, action);
      showToast(`Action updated (${action}).`, 'success');
      await loadItems();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to update action item.', 'error');
    }
  };

  const priorityMeta = (priority: string) => {
    if (priority === 'immediate') {
      return { label: 'IMMEDIATE', color: theme.palette.error.main, bg: theme.palette.m3.errorContainer };
    }
    if (priority === 'short_term') {
      return { label: 'SHORT-TERM', color: theme.palette.tertiary.main, bg: theme.palette.tertiary.container };
    }
    return { label: 'MEDIUM-TERM', color: theme.palette.primary.main, bg: theme.palette.m3.primaryContainer };
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
      {/* Summary Cards */}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: 'repeat(3, 1fr)' }, gap: 2 }}>
        <Card sx={{ bgcolor: theme.palette.m3.errorContainer, color: theme.palette.m3.onErrorContainer, border: 'none' }}>
          <CardContent sx={{ p: 2.25 }}>
            <Typography variant="caption" sx={{ opacity: 0.85 }}>Pending</Typography>
            <Typography variant="h4" className="tabular-nums" sx={{ fontWeight: 700 }}>{counts.pending}</Typography>
          </CardContent>
        </Card>
        <Card sx={{ bgcolor: theme.palette.tertiary.container, color: theme.palette.tertiary.onContainer, border: 'none' }}>
          <CardContent sx={{ p: 2.25 }}>
            <Typography variant="caption" sx={{ opacity: 0.85 }}>In Progress</Typography>
            <Typography variant="h4" className="tabular-nums" sx={{ fontWeight: 700 }}>{counts.inProgress}</Typography>
          </CardContent>
        </Card>
        <Card sx={{ bgcolor: theme.palette.m3.primaryContainer, color: theme.palette.m3.onPrimaryContainer, border: 'none' }}>
          <CardContent sx={{ p: 2.25 }}>
            <Typography variant="caption" sx={{ opacity: 0.85 }}>Completed</Typography>
            <Typography variant="h4" className="tabular-nums" sx={{ fontWeight: 700 }}>{counts.completed}</Typography>
          </CardContent>
        </Card>
      </Box>

      {/* Main Card */}
      <Card>
        <CardContent sx={{ p: 2.5 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2, flexWrap: 'wrap', gap: 1.5 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <ChecklistRoundedIcon color="primary" />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                Action Items
              </Typography>
            </Box>
            <Button size="small" variant="outlined" startIcon={<RefreshRoundedIcon />} onClick={loadItems}>
              Refresh
            </Button>
          </Box>

          {/* Filter Chips */}
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mb: 2.5 }}>
            {([
              ['all', 'All Active'],
              ['immediate', 'Immediate'],
              ['short_term', 'Short-term'],
              ['medium_term', 'Medium-term'],
              ['completed', 'Completed'],
            ] as [FilterKey, string][]).map(([key, label]) => (
              <Chip
                key={key}
                label={label}
                onClick={() => setFilter(key)}
                variant={filter === key ? 'filled' : 'outlined'}
                sx={
                  filter === key
                    ? {
                        bgcolor: theme.palette.m3.secondaryContainer,
                        color: theme.palette.m3.onSecondaryContainer,
                        fontWeight: 600,
                      }
                    : undefined
                }
              />
            ))}
          </Box>

          {loading ? (
            <Box sx={{ py: 6, textAlign: 'center' }}>
              <CircularProgress size={28} />
            </Box>
          ) : filtered.length === 0 ? (
            <Box sx={{ py: 6, textAlign: 'center', color: 'text.secondary' }}>
              <CheckCircleOutlineRoundedIcon sx={{ fontSize: 40, opacity: 0.6, mb: 1, color: theme.palette.primary.main }} />
              <Typography variant="body1">
                {filter === 'completed' ? 'No completed actions yet.' : 'All caught up! No pending actions.'}
              </Typography>
            </Box>
          ) : (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
              {filtered.map((item) => {
                const pm = priorityMeta(item.priority);
                const isCompleted = item.status === 'completed';
                const isInProgress = item.status === 'in_progress';
                return (
                  <Box
                    key={item.id}
                    sx={{
                      p: 2,
                      borderRadius: 3,
                      border: `1px solid ${theme.palette.divider}`,
                      borderLeft: `4px solid ${isCompleted ? theme.palette.primary.main : pm.color}`,
                      bgcolor: theme.palette.m3.surfaceContainerLow,
                      opacity: isCompleted ? 0.72 : 1,
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'flex-start',
                      gap: 2,
                    }}
                  >
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap', mb: 0.5 }}>
                        <Typography
                          variant="subtitle2"
                          sx={{ fontWeight: 700, textDecoration: isCompleted ? 'line-through' : 'none' }}
                        >
                          {item.title}
                        </Typography>
                        <Chip
                          size="small"
                          label={pm.label}
                          sx={{ height: 20, fontSize: '0.68rem', bgcolor: pm.bg, color: pm.color, fontWeight: 700 }}
                        />
                        {isInProgress && (
                          <Chip size="small" label="In Progress" color="warning" sx={{ height: 20, fontSize: '0.68rem' }} />
                        )}
                      </Box>
                      <Typography variant="body2" color="text.secondary" sx={{ mb: 0.75 }}>
                        {item.description}
                      </Typography>
                      {item.impact && (
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, color: theme.palette.primary.main }}>
                          <BoltRoundedIcon fontSize="small" />
                          <Typography variant="caption" sx={{ fontWeight: 600 }}>
                            {item.impact}
                          </Typography>
                        </Box>
                      )}
                      {item.action_text && (
                        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                          Next: {item.action_text}
                        </Typography>
                      )}
                    </Box>

                    <Box sx={{ display: 'flex', gap: 0.75, flexShrink: 0 }}>
                      {!isCompleted ? (
                        <>
                          {!isInProgress && (
                            <Tooltip title="Start">
                              <IconButton
                                size="small"
                                sx={{ bgcolor: theme.palette.tertiary.container, color: theme.palette.tertiary.onContainer }}
                                onClick={() => handleTransition(item.id, 'start')}
                              >
                                <PlayArrowRoundedIcon fontSize="small" />
                              </IconButton>
                            </Tooltip>
                          )}
                          <Tooltip title="Complete">
                            <IconButton
                              size="small"
                              sx={{ bgcolor: theme.palette.m3.primaryContainer, color: theme.palette.m3.onPrimaryContainer }}
                              onClick={() => handleTransition(item.id, 'complete')}
                            >
                              <CheckRoundedIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Dismiss">
                            <IconButton
                              size="small"
                              sx={{ bgcolor: theme.palette.m3.surfaceContainerHighest }}
                              onClick={() => handleTransition(item.id, 'dismiss')}
                            >
                              <CloseRoundedIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                        </>
                      ) : (
                        <Tooltip title="Reset to pending">
                          <IconButton
                            size="small"
                            sx={{ bgcolor: theme.palette.m3.surfaceContainerHighest }}
                            onClick={() => handleTransition(item.id, 'reset')}
                          >
                            <UndoRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                    </Box>
                  </Box>
                );
              })}
            </Box>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};
