import { create } from 'zustand'

interface ConfigState {
  displayName: string
  timezone: string
  setDisplayName: (name: string) => void
  setTimezone: (tz: string) => void
}

export const useConfigStore = create<ConfigState>((set) => ({
  displayName: 'IRR/RPKI Router Sync',
  timezone: 'UTC',
  setDisplayName: (displayName) => set({ displayName }),
  setTimezone: (timezone) => set({ timezone }),
}))
