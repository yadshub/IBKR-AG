import { createTheme, alpha, type Theme } from '@mui/material/styles';

declare module '@mui/material/styles' {
  interface Palette {
    tertiary: {
      main: string;
      contrastText: string;
      container: string;
      onContainer: string;
    };
    profit: {
      main: string;
      bg: string;
    };
    loss: {
      main: string;
      bg: string;
    };
    warningTone: {
      main: string;
      bg: string;
    };
    m3: {
      primaryContainer: string;
      onPrimaryContainer: string;
      secondaryContainer: string;
      onSecondaryContainer: string;
      errorContainer: string;
      onErrorContainer: string;
      surface: string;
      onSurface: string;
      onSurfaceVariant: string;
      surfaceContainerLowest: string;
      surfaceContainerLow: string;
      surfaceContainer: string;
      surfaceContainerHigh: string;
      surfaceContainerHighest: string;
      outline: string;
      outlineVariant: string;
    };
  }

  interface PaletteOptions {
    tertiary?: Palette['tertiary'];
    profit?: Palette['profit'];
    loss?: Palette['loss'];
    warningTone?: Palette['warningTone'];
    m3?: Palette['m3'];
  }
}

export function createM3Theme(mode: 'light' | 'dark'): Theme {
  const isDark = mode === 'dark';

  const tokens = isDark
    ? {
        primary: '#A3C9FF',
        onPrimary: '#00315D',
        primaryContainer: '#004881',
        onPrimaryContainer: '#D3E4FF',
        secondary: '#4FD8EB',
        onSecondary: '#00363D',
        secondaryContainer: '#004F58',
        onSecondaryContainer: '#97F0FF',
        tertiary: '#F2BF6D',
        onTertiary: '#422C00',
        tertiaryContainer: '#5F4100',
        onTertiaryContainer: '#FFDEA8',
        error: '#FFB4AB',
        onError: '#690005',
        errorContainer: '#93000A',
        onErrorContainer: '#FFDAD6',
        background: '#111318',
        surface: '#111318',
        onSurface: '#E2E2E9',
        onSurfaceVariant: '#C4C6D0',
        surfaceContainerLowest: '#0C0E13',
        surfaceContainerLow: '#191C20',
        surfaceContainer: '#1D2024',
        surfaceContainerHigh: '#282A2F',
        surfaceContainerHighest: '#33353A',
        outline: '#8E9099',
        outlineVariant: '#44474E',
        profit: '#6DD58C',
        profitBg: 'rgba(109, 213, 140, 0.14)',
        loss: '#FFB4AB',
        lossBg: 'rgba(255, 180, 171, 0.14)',
        warning: '#F2BF6D',
        warningBg: 'rgba(242, 191, 109, 0.14)',
      }
    : {
        primary: '#1A4B84',
        onPrimary: '#FFFFFF',
        primaryContainer: '#D3E4FF',
        onPrimaryContainer: '#001C38',
        secondary: '#006874',
        onSecondary: '#FFFFFF',
        secondaryContainer: '#97F0FF',
        onSecondaryContainer: '#001F24',
        tertiary: '#7C5800',
        onTertiary: '#FFFFFF',
        tertiaryContainer: '#FFDEA8',
        onTertiaryContainer: '#271900',
        error: '#BA1A1A',
        onError: '#FFFFFF',
        errorContainer: '#FFDAD6',
        onErrorContainer: '#410002',
        background: '#F8F9FF',
        surface: '#F8F9FF',
        onSurface: '#191C20',
        onSurfaceVariant: '#44474E',
        surfaceContainerLowest: '#FFFFFF',
        surfaceContainerLow: '#F2F3FA',
        surfaceContainer: '#ECEEF4',
        surfaceContainerHigh: '#E6E8EE',
        surfaceContainerHighest: '#E1E2E8',
        outline: '#74777F',
        outlineVariant: '#C4C6D0',
        profit: '#1B7A43',
        profitBg: 'rgba(27, 122, 67, 0.10)',
        loss: '#BA1A1A',
        lossBg: 'rgba(186, 26, 26, 0.10)',
        warning: '#8A5A00',
        warningBg: 'rgba(138, 90, 0, 0.10)',
      };

  return createTheme({
    palette: {
      mode,
      primary: {
        main: tokens.primary,
        contrastText: tokens.onPrimary,
      },
      secondary: {
        main: tokens.secondary,
        contrastText: tokens.onSecondary,
      },
      error: {
        main: tokens.error,
        contrastText: tokens.onError,
      },
      background: {
        default: tokens.background,
        paper: tokens.surfaceContainerLow,
      },
      text: {
        primary: tokens.onSurface,
        secondary: tokens.onSurfaceVariant,
      },
      divider: tokens.outlineVariant,
      tertiary: {
        main: tokens.tertiary,
        contrastText: tokens.onTertiary,
        container: tokens.tertiaryContainer,
        onContainer: tokens.onTertiaryContainer,
      },
      profit: {
        main: tokens.profit,
        bg: tokens.profitBg,
      },
      loss: {
        main: tokens.loss,
        bg: tokens.lossBg,
      },
      warningTone: {
        main: tokens.warning,
        bg: tokens.warningBg,
      },
      m3: {
        primaryContainer: tokens.primaryContainer,
        onPrimaryContainer: tokens.onPrimaryContainer,
        secondaryContainer: tokens.secondaryContainer,
        onSecondaryContainer: tokens.onSecondaryContainer,
        errorContainer: tokens.errorContainer,
        onErrorContainer: tokens.onErrorContainer,
        surface: tokens.surface,
        onSurface: tokens.onSurface,
        onSurfaceVariant: tokens.onSurfaceVariant,
        surfaceContainerLowest: tokens.surfaceContainerLowest,
        surfaceContainerLow: tokens.surfaceContainerLow,
        surfaceContainer: tokens.surfaceContainer,
        surfaceContainerHigh: tokens.surfaceContainerHigh,
        surfaceContainerHighest: tokens.surfaceContainerHighest,
        outline: tokens.outline,
        outlineVariant: tokens.outlineVariant,
      },
    },
    shape: {
      borderRadius: 12,
    },
    typography: {
      fontFamily: `'Roboto', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif`,
      h4: { fontSize: '1.75rem', fontWeight: 500, letterSpacing: '-0.01em' },
      h5: { fontSize: '1.375rem', fontWeight: 500 },
      h6: { fontSize: '1.125rem', fontWeight: 500 },
      subtitle1: { fontSize: '1rem', fontWeight: 500 },
      subtitle2: { fontSize: '0.875rem', fontWeight: 500 },
      body1: { fontSize: '0.9375rem', lineHeight: 1.5 },
      body2: { fontSize: '0.875rem', lineHeight: 1.45 },
      caption: { fontSize: '0.75rem', letterSpacing: '0.02em' },
      button: { textTransform: 'none', fontWeight: 500, letterSpacing: '0.01em' },
    },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          html: {
            colorScheme: mode,
          },
          body: {
            colorScheme: mode,
            backgroundColor: tokens.background,
            color: tokens.onSurface,
            scrollbarWidth: 'thin',
            scrollbarColor: `${tokens.outlineVariant} transparent`,
          },
          '.tabular-nums': {
            fontVariantNumeric: 'tabular-nums',
          },
          '.mono': {
            fontFamily: `'Roboto Mono', ui-monospace, SFMono-Regular, Menlo, monospace`,
          },
          '::-webkit-scrollbar': {
            width: 8,
            height: 8,
          },
          '::-webkit-scrollbar-track': {
            background: 'transparent',
          },
          '::-webkit-scrollbar-thumb': {
            backgroundColor: tokens.outlineVariant,
            borderRadius: 8,
            border: '2px solid transparent',
            backgroundClip: 'content-box',
          },
          '::-webkit-scrollbar-thumb:hover': {
            backgroundColor: tokens.outline,
          },
        },
      },
      MuiButton: {
        defaultProps: {
          disableElevation: true,
        },
        styleOverrides: {
          root: {
            borderRadius: 20,
            paddingLeft: 20,
            paddingRight: 20,
            minHeight: 40,
          },
          sizeSmall: {
            minHeight: 32,
            paddingLeft: 14,
            paddingRight: 14,
          },
          outlined: {
            borderColor: tokens.outline,
          },
        },
      },
      MuiCard: {
        defaultProps: {
          elevation: 0,
        },
        styleOverrides: {
          root: {
            borderRadius: 16,
            backgroundImage: 'none',
            backgroundColor: tokens.surfaceContainerLow,
            border: `1px solid ${tokens.outlineVariant}`,
          },
        },
      },
      MuiPaper: {
        styleOverrides: {
          root: {
            backgroundImage: 'none',
          },
        },
      },
      MuiDialog: {
        styleOverrides: {
          paper: {
            borderRadius: 28,
            backgroundColor: tokens.surfaceContainerHigh,
            border: `1px solid ${tokens.outlineVariant}`,
          },
        },
      },
      MuiChip: {
        styleOverrides: {
          root: {
            borderRadius: 8,
            fontWeight: 500,
          },
        },
      },
      MuiOutlinedInput: {
        styleOverrides: {
          root: {
            borderRadius: 12,
            '& .MuiOutlinedInput-notchedOutline': {
              borderColor: tokens.outlineVariant,
            },
            '&:hover .MuiOutlinedInput-notchedOutline': {
              borderColor: tokens.outline,
            },
          },
        },
      },
      MuiTableCell: {
        styleOverrides: {
          head: {
            fontWeight: 600,
            fontSize: '0.75rem',
            letterSpacing: '0.04em',
            textTransform: 'uppercase',
            color: tokens.onSurfaceVariant,
            backgroundColor: tokens.surfaceContainer,
            borderBottomColor: tokens.outlineVariant,
          },
          body: {
            borderBottomColor: alpha(tokens.outlineVariant, 0.65),
          },
        },
      },
      MuiLinearProgress: {
        styleOverrides: {
          root: {
            borderRadius: 8,
            height: 8,
            backgroundColor: tokens.surfaceContainerHighest,
          },
          bar: {
            borderRadius: 8,
          },
        },
      },
      MuiTab: {
        styleOverrides: {
          root: {
            textTransform: 'none',
            fontWeight: 500,
            minHeight: 44,
          },
        },
      },
      MuiTooltip: {
        styleOverrides: {
          tooltip: {
            borderRadius: 8,
            fontSize: '0.75rem',
          },
        },
      },
    },
  });
}
