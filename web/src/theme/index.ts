import type { CSSProperties } from 'react'
import { createTheme, alpha, type Theme } from '@mui/material/styles'
import type { SxProps } from '@mui/system'
import { getPalette, type Palette, type ResolvedMode } from './palette'

// Augment MUI's Typography variants with the custom `pageTitle` (18/600)
// and `sectionTitle` (11/600 uppercase letter-spaced) variants used by
// the `PageHeader` primitive and page-level titles.
declare module '@mui/material/styles' {
  interface TypographyVariants {
    pageTitle: CSSProperties
    sectionTitle: CSSProperties
  }
  interface TypographyVariantsOptions {
    pageTitle?: CSSProperties
    sectionTitle?: CSSProperties
  }
}

declare module '@mui/material/Typography' {
  interface TypographyPropsVariantOverrides {
    pageTitle: true
    sectionTitle: true
  }
}

const FONT_FAMILY =
  "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif"

const MONO_FAMILY =
  "'JetBrains Mono', 'Fira Code', 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

export const DRAWER_WIDTH = 216
export const APP_BAR_HEIGHT = 48

/**
 * Build an MUI theme for the given resolved mode. Called once per mode
 * change from the ThemeModeProvider via `useMemo`. All component defaults,
 * density tokens, scrollbar styling, and navigation rail styling are baked
 * in here so page-level code stays clean.
 */
export function buildTheme(resolvedMode: ResolvedMode): Theme {
  const p: Palette = getPalette(resolvedMode)

  return createTheme({
    palette: {
      mode: resolvedMode,
      primary: p.primary,
      secondary: p.secondary,
      success: p.success,
      warning: p.warning,
      error: p.error,
      info: p.info,
      text: p.text,
      background: p.background,
      divider: p.divider,
      action: p.action,
    },
    shape: { borderRadius: 6 },
    // The v9 Toolbar base style reads `theme.mixins.toolbar` for the
    // regular variant — setting it here is the canonical way to get a
    // 48px bar (and the matching <Toolbar /> spacer in Layout).
    mixins: {
      toolbar: {
        minHeight: APP_BAR_HEIGHT,
        height: APP_BAR_HEIGHT,
        '@media (min-width:0px)': { minHeight: APP_BAR_HEIGHT, height: APP_BAR_HEIGHT },
      },
    },
    typography: {
      fontFamily: FONT_FAMILY,
      fontSize: 13,
      h1: { fontSize: 24, fontWeight: 600 },
      h2: { fontSize: 20, fontWeight: 600 },
      h3: { fontSize: 18, fontWeight: 600 },
      h4: { fontSize: 18, fontWeight: 600 },
      h5: { fontSize: 16, fontWeight: 600 },
      h6: { fontSize: 15, fontWeight: 600 },
      body1: { fontSize: 13 },
      body2: { fontSize: 13, fontWeight: 400 },
      button: { textTransform: 'none', fontWeight: 600 },
      caption: { fontSize: 11 },
      overline: {
        fontSize: 11,
        fontWeight: 600,
        textTransform: 'uppercase',
        letterSpacing: '0.5px',
      },
      pageTitle: { fontSize: 18, fontWeight: 600 },
      sectionTitle: {
        fontSize: 13,
        fontWeight: 600,
        textTransform: 'uppercase',
        letterSpacing: '0.5px',
        color: p.text.disabled,
      },
    },
    components: {
      MuiButton: {
        defaultProps: {
          size: 'small',
          variant: 'outlined',
          disableElevation: true,
        },
        styleOverrides: {
          root: {
            textTransform: 'none',
            height: 28,
            borderRadius: 6,
          },
        },
      },
      MuiTextField: {
        defaultProps: { size: 'small', margin: 'dense' },
      },
      MuiOutlinedInput: {
        styleOverrides: {
          root: { borderRadius: 6 },
        },
      },
      MuiTable: {
        defaultProps: { size: 'small' },
      },
      MuiTableCell: {
        styleOverrides: {
          root: {
            paddingY: 6,
            paddingX: 12,
            borderBottom: `1px solid ${p.divider}`,
          },
          head: {
            fontWeight: 600,
            color: p.text.secondary,
          },
        },
      },
      MuiCard: {
        defaultProps: { elevation: 0 },
        styleOverrides: {
          root: {
            borderRadius: 6,
            border: `1px solid ${p.divider}`,
          },
        },
      },
      MuiCardContent: {
        styleOverrides: {
          root: {
            padding: 12,
            '&:last-child': { paddingBottom: 12 },
          },
        },
      },
      MuiChip: {
        defaultProps: { size: 'small' },
        styleOverrides: {
          root: {
            height: 20,
            borderRadius: 4,
            fontSize: 11,
            fontWeight: 500,
          },
        },
      },
      MuiAppBar: {
        defaultProps: { elevation: 0, color: 'default' },
        styleOverrides: {
          root: {
            minHeight: APP_BAR_HEIGHT,
            backgroundColor: p.background.default,
            borderBottom: `1px solid ${p.divider}`,
            boxShadow: 'none',
            color: p.text.primary,
          },
        },
      },
      MuiToolbar: {
        styleOverrides: {
          root: { minHeight: APP_BAR_HEIGHT, height: APP_BAR_HEIGHT },
          regular: { minHeight: APP_BAR_HEIGHT, height: APP_BAR_HEIGHT },
        },
      },
      MuiTab: {
        styleOverrides: {
          root: {
            minHeight: 40,
            textTransform: 'none',
            fontWeight: 600,
            fontSize: 13,
          },
        },
      },
      MuiDrawer: {
        styleOverrides: {
          paper: { width: DRAWER_WIDTH },
        },
      },
      MuiListItemButton: {
        styleOverrides: {
          root: {
            minHeight: 36,
            height: 36,
            borderRadius: 4,
            marginX: 1,
            paddingY: 4,
            paddingX: 8,
            '&.active, &.Mui-selected': {
              backgroundColor: alpha(p.primary.main, 0.12),
              color: p.primary.main,
              '& .MuiListItemIcon-root': { color: p.primary.main },
              '&:hover': { backgroundColor: alpha(p.primary.main, 0.16) },
            },
            '&:hover': { backgroundColor: alpha(p.primary.main, 0.06) },
          },
        },
      },
      MuiListItemIcon: {
        styleOverrides: {
          root: { minWidth: 32, color: p.text.secondary },
        },
      },
      MuiListSubheader: {
        styleOverrides: {
          root: {
            lineHeight: '24px',
            fontSize: 11,
            fontWeight: 600,
            textTransform: 'uppercase',
            letterSpacing: '0.5px',
            color: p.text.disabled,
            paddingX: 8,
            marginTop: 1,
            backgroundColor: 'transparent',
          },
        },
      },
      MuiDialog: {
        defaultProps: { fullWidth: true, maxWidth: 'sm' },
        styleOverrides: {
          // fullScreen-on-<sm approximation: the fullScreen prop itself
          // can't be set responsively via defaultProps, so we approximate
          // it at the CSS layer — edge-to-edge paper below sm.
          paper: {
            borderRadius: 6,
            '@media (max-width:599px)': {
              width: '100vw',
              height: '100dvh',
              maxWidth: 'none',
              maxHeight: 'none',
              margin: 0,
              borderRadius: 0,
            },
          },
        },
      },
      MuiTooltip: {
        styleOverrides: {
          tooltip: { padding: '6px 10px', fontSize: 12, borderRadius: 4 },
        },
      },
      MuiCssBaseline: {
        styleOverrides: {
          body: {
            fontVariantNumeric: 'tabular-nums',
          },
          ':root': { colorScheme: resolvedMode },
          '*::-webkit-scrollbar': { width: 8, height: 8 },
          '*::-webkit-scrollbar-track': { background: 'transparent' },
          '*::-webkit-scrollbar-thumb': {
            background: p.divider,
            borderRadius: 4,
            '&:hover': { background: p.text.disabled },
          },
          '*': {
            scrollbarWidth: 'thin',
            scrollbarColor: `${p.divider} transparent`,
          },
          '.tnum': { fontVariantNumeric: 'tabular-nums' },
          '.theme-transitioning *': {
            transition:
              'background-color 250ms ease, border-color 250ms ease, color 250ms ease, fill 250ms ease',
          },
        },
      },
      MuiContainer: {
        defaultProps: {
          maxWidth: false,
        },
        styleOverrides: {
          root: {
            paddingX: 12,
            '@media (min-width:600px)': { paddingX: 16 },
            '@media (min-width:900px)': { paddingX: 24 },
          },
        },
      },
    },
  })
}

/** Helper to expose the palette at runtime outside MUI context (e.g. for
 *  components that need to read tokens directly without `useTheme`). */
export function getPaletteForMode(mode: ResolvedMode): Palette {
  return getPalette(mode)
}

/** Common SxProps used in multiple places — exported for convenience. */
export const sx: Record<string, SxProps> = {
  pageContainer: { p: { xs: 1.5, sm: 2, md: 3 } },
  pageTitle: { fontSize: 18, fontWeight: 600 },
  sectionTitle: {
    fontSize: 11,
    fontWeight: 600,
    textTransform: 'uppercase',
    letterSpacing: '0.5px',
  },
}

export { FONT_FAMILY, MONO_FAMILY }
