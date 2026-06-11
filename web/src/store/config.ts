import { create } from 'zustand'

interface ConfigState {
  displayName: string
  setDisplayName: (name: string) => void
}

export const useConfigStore = create<ConfigState>((set) => ({
  displayName: 'IRR/RPKI Router Sync',
  setDisplayName: (displayName) => set({ displayName }),
}))
