import { create } from 'zustand'

interface AuthState {
  token: string | null
  username: string | null
  role: string | null
  fullName: string | null
  email: string | null
  setAuth: (token: string, username: string, role: string, fullName?: string | null, email?: string | null) => void
  setProfile: (fullName: string | null, email: string | null) => void
  logout: () => void
}

const saved = localStorage.getItem('auth')
const initial = saved ? JSON.parse(saved) : { token: null, username: null, role: null, fullName: null, email: null }

export const useAuthStore = create<AuthState>((set) => ({
  token: initial.token,
  username: initial.username,
  role: initial.role,
  fullName: initial.fullName,
  email: initial.email,
  setAuth: (token, username, role, fullName = null, email = null) => {
    localStorage.setItem('auth', JSON.stringify({ token, username, role, fullName, email }))
    set({ token, username, role, fullName, email })
  },
  setProfile: (fullName, email) => {
    const state = useAuthStore.getState()
    localStorage.setItem('auth', JSON.stringify({ token: state.token, username: state.username, role: state.role, fullName, email }))
    set({ fullName, email })
  },
  logout: () => {
    localStorage.removeItem('auth')
    set({ token: null, username: null, role: null, fullName: null, email: null })
  },
}))