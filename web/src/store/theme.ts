import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export type ThemePref = 'light' | 'dark' | 'auto'
export type ResolvedMode = 'light' | 'dark'

interface ThemeState {
  /** User preference: explicit light/dark, or 'auto' (follow OS). */
  pref: ThemePref
  /** Computed mode actually rendered. Derived from `pref` + OS query. */
  resolvedMode: ResolvedMode
  setPref: (pref: ThemePref) => void
  /** Internal: re-resolve `resolvedMode` from `pref` + OS. Called by the
   *  OS-change listener below and after `setPref`. */
  _reResolve: () => void
}

function osPrefersDark(): boolean {
  if (typeof window === 'undefined' || !window.matchMedia) return false
  return window.matchMedia('(prefers-color-scheme: dark)').matches
}

function resolve(pref: ThemePref): ResolvedMode {
  if (pref === 'auto') return osPrefersDark() ? 'dark' : 'light'
  return pref
}

export const useThemeStore = create<ThemeState>()(
  persist(
    (set) => ({
      pref: 'auto',
      resolvedMode: resolve('auto'),
      setPref: (pref) => set({ pref, resolvedMode: resolve(pref) }),
      _reResolve: () => set((s) => ({ resolvedMode: resolve(s.pref) })),
    }),
    { name: 'bgp-theme-v1' },
  ),
)

// Re-resolve when the OS preference changes (only affects pref === 'auto').
if (typeof window !== 'undefined' && window.matchMedia) {
  const mq = window.matchMedia('(prefers-color-scheme: dark)')
  mq.addEventListener('change', () => {
    useThemeStore.getState()._reResolve()
  })
}
