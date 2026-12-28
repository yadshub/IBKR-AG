import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Box, useTheme } from '@mui/material';

interface MarkdownViewProps {
  content: string;
}

export const MarkdownView: React.FC<MarkdownViewProps> = ({ content }) => {
  const theme = useTheme();
  return (
    <Box
      sx={{
        color: theme.palette.text.primary,
        fontSize: '0.92rem',
        lineHeight: 1.65,
        '& h1, & h2, & h3, & h4': {
          mt: 2.5,
          mb: 1,
          fontWeight: 600,
          color: theme.palette.text.primary,
        },
        '& h2': { fontSize: '1.2rem' },
        '& h3': { fontSize: '1.05rem', color: theme.palette.primary.main },
        '& p': { my: 1 },
        '& ul, & ol': { pl: 3, my: 1 },
        '& li': { mb: 0.5 },
        '& code': {
          fontFamily: 'Roboto Mono, monospace',
          fontSize: '0.82rem',
          px: 0.75,
          py: 0.2,
          borderRadius: 1,
          bgcolor: theme.palette.m3.surfaceContainerHighest,
        },
        '& pre': {
          p: 1.5,
          borderRadius: 2,
          overflowX: 'auto',
          bgcolor: theme.palette.m3.surfaceContainerLowest,
          border: `1px solid ${theme.palette.divider}`,
        },
        '& pre code': { p: 0, bgcolor: 'transparent' },
        '& table': {
          width: '100%',
          borderCollapse: 'collapse',
          my: 2,
          fontSize: '0.85rem',
        },
        '& th, & td': {
          px: 1.5,
          py: 1,
          border: `1px solid ${theme.palette.divider}`,
          textAlign: 'left',
        },
        '& th': {
          bgcolor: theme.palette.m3.surfaceContainer,
          fontWeight: 600,
        },
        '& blockquote': {
          m: '12px 0',
          pl: 2,
          borderLeft: `3px solid ${theme.palette.primary.main}`,
          color: theme.palette.text.secondary,
        },
        '& a': {
          color: theme.palette.primary.main,
          textDecoration: 'underline',
        },
      }}
    >
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
    </Box>
  );
};
