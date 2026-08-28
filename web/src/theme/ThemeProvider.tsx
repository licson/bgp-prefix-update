import { useMemo, type ReactNode } from 'react'
import { ThemeProvider } from '@mui/material/styles'
import CssBaseline from '@mui/material/CssBaseline'
import { useThemeStore } from '../store/theme'
import { buildTheme } from '.'

export function ThemeModeProvider({ children }: { children: ReactNode }) {
  const resolvedMode = useThemeStore((s) => s.resolvedMode)
  const theme = useMemo(() => buildTheme(resolvedMode), [resolvedMode])
  return <ThemeProvider theme={theme}><CssBaseline />{children}</ThemeProvider>
}
