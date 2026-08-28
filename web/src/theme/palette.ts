// Brand palette + per-mode semantic mappings (Crystal Quartz and Blue).
//
// The brand ramp is monochromatic blue — perfect for primary and info, but
// it cannot encode universal success/danger semantics, so success (green),
// warning (amber), and error (red) are sourced from outside the brand
// palette. Info takes brand blue.

export type ResolvedMode = 'light' | 'dark'

/** 5-color Crystal Quartz and Blue brand ramp, dark → light. */
export const BRAND_RAMP = [
  '#264D87', // Camouflage Blue
  '#155FAC', // Fun Blue
  '#2E76C8', // Mediterranean Blue
  '#33A7E4', // Picton Blue
  '#E6EDF9', // Pastel Snow
] as const

/** Out-of-palette semantic colours (universal go/danger encoding). */
export const SEMANTIC = {
  success: '#16A34A', // green — out of palette
  info: '#2E76C8', // brand Mediterranean Blue
  neutral: '#6B7280', // slate
  warning: '#F59E0B', // amber — out of palette
  error: '#EF4444', // red — out of palette
} as const

export interface Palette {
  primary: { main: string; dark: string; contrastText: string }
  secondary: { main: string; dark: string; contrastText: string }
  success: { main: string; contrastText: string }
  warning: { main: string; contrastText: string }
  error: { main: string; contrastText: string }
  info: { main: string; contrastText: string }
  text: { primary: string; secondary: string; disabled: string }
  background: { default: string; paper: string }
  divider: string
  action: { hover: string; selected: string }
  neutralSurface: string
}

/** Light mode — Fun Blue primary (6.4:1 on white), soft blue-grey page. */
export const PALETTE_LIGHT: Palette = {
  primary: { main: '#155FAC', dark: '#264D87', contrastText: '#FFFFFF' },
  secondary: { main: '#155FAC', dark: '#264D87', contrastText: '#FFFFFF' },
  // Dark contrast text where white would fail WCAG on the fill.
  success: { main: SEMANTIC.success, contrastText: '#0C1524' },
  warning: { main: SEMANTIC.warning, contrastText: '#0C1524' },
  error: { main: SEMANTIC.error, contrastText: '#FFFFFF' },
  info: { main: SEMANTIC.info, contrastText: '#FFFFFF' },
  text: { primary: '#1F2937', secondary: '#4B5563', disabled: '#9CA3AF' },
  background: { default: '#F0F4FA', paper: '#FFFFFF' },
  divider: '#E2E8F0',
  action: { hover: 'rgba(21, 95, 172, 0.04)', selected: 'rgba(21, 95, 172, 0.08)' },
  neutralSurface: '#F0F4FA',
}

/** Dark mode — Picton Blue primary on navy-tinted surfaces (brand hue,
 *  not neutral charcoal), with Pastel Snow (#E6EDF9) as primary text. */
export const PALETTE_DARK: Palette = {
  primary: { main: '#33A7E4', dark: '#264D87', contrastText: '#0C1524' },
  secondary: { main: '#33A7E4', dark: '#264D87', contrastText: '#0C1524' },
  success: { main: SEMANTIC.success, contrastText: '#0C1524' },
  warning: { main: SEMANTIC.warning, contrastText: '#0C1524' },
  error: { main: SEMANTIC.error, contrastText: '#FFFFFF' },
  info: { main: SEMANTIC.info, contrastText: '#FFFFFF' },
  text: { primary: '#E6EDF9', secondary: '#8FA3BF', disabled: '#5B6E8C' },
  background: { default: '#0B1524', paper: '#122036' },
  divider: '#24344D',
  action: { hover: 'rgba(51, 167, 228, 0.08)', selected: 'rgba(51, 167, 228, 0.12)' },
  neutralSurface: '#0B1524',
}

export function getPalette(mode: ResolvedMode): Palette {
  return mode === 'dark' ? PALETTE_DARK : PALETTE_LIGHT
}
