import { useState, useEffect, useMemo } from 'react'
import { createTheme, ThemeProvider } from '@mui/material/styles'
import CssBaseline from '@mui/material/CssBaseline'
import { useThemeStore } from './store/theme'

export function createAppTheme(mode: 'light' | 'dark') {
  return createTheme({
    palette: {
      mode,
    },
  })
}

export function ThemeModeProvider({ children }: { children: React.ReactNode }) {
  const [resolvedMode, setResolvedMode] = useState<'light' | 'dark'>(
    () => useThemeStore.getState().resolvedMode,
  )

  useEffect(() => {
    const unsub = useThemeStore.subscribe((state) => {
      setResolvedMode(state.resolvedMode)
    })
    return unsub
  }, [])

  const theme = useMemo(() => createAppTheme(resolvedMode), [resolvedMode])
  return <ThemeProvider theme={theme}><CssBaseline />{children}</ThemeProvider>
}