import { create } from 'zustand'

interface AuthState {
  token: string | null
  username: string | null
  role: string | null
  setAuth: (token: string, username: string, role: string) => void
  logout: () => void
}

const saved = localStorage.getItem('auth')
const initial = saved ? JSON.parse(saved) : { token: null, username: null, role: null }

export const useAuthStore = create<AuthState>((set) => ({
  token: initial.token,
  username: initial.username,
  role: initial.role,
  setAuth: (token, username, role) => {
    localStorage.setItem('auth', JSON.stringify({ token, username, role }))
    set({ token, username, role })
  },
  logout: () => {
    localStorage.removeItem('auth')
    set({ token: null, username: null, role: null })
  },
}))