import { create } from 'zustand'

type ThemeMode = 'light' | 'dark' | 'auto'

interface ThemeState {
  mode: ThemeMode
  resolvedMode: 'light' | 'dark'
  setMode: (mode: ThemeMode) => void
}

function getSystemPreference(): 'light' | 'dark' {
  if (typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches) {
    return 'dark'
  }
  return 'light'
}

function resolveMode(mode: ThemeMode): 'light' | 'dark' {
  if (mode === 'auto') return getSystemPreference()
  return mode
}

export const useThemeStore = create<ThemeState>((set) => ({
  mode: 'auto',
  resolvedMode: resolveMode('auto'),
  setMode: (mode) => set({ mode, resolvedMode: resolveMode(mode) }),
}))

if (typeof window !== 'undefined') {
  const mq = window.matchMedia('(prefers-color-scheme: dark)')
  mq.addEventListener('change', () => {
    if (useThemeStore.getState().mode === 'auto') {
      useThemeStore.getState().setMode('auto')
    }
  })
}