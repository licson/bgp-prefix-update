import { createTheme, ThemeProvider } from '@mui/material/styles'
import CssBaseline from '@mui/material/CssBaseline'
import { useSyncExternalStore, useMemo } from 'react'
import { useThemeStore } from './store/theme'

export function createAppTheme(mode: 'light' | 'dark') {
  return createTheme({
    palette: {
      mode,
    },
  })
}

export function ThemeModeProvider({ children }: { children: React.ReactNode }) {
  const resolvedMode = useSyncExternalStore(
    useThemeStore.subscribe,
    () => useThemeStore.getState().resolvedMode,
  )
  const theme = useMemo(() => createAppTheme(resolvedMode), [resolvedMode])
  return <ThemeProvider theme={theme}><CssBaseline />{children}</ThemeProvider>
}