import { create } from 'zustand'

const AUTH_KEY = 'auth'
const REMEMBERED_USER_KEY = 'remembered-username'

interface AuthState {
  token: string | null
  username: string | null
  role: string | null
  fullName: string | null
  email: string | null
  /** When true the session persists to localStorage; otherwise it lives in
   *  memory only and a page refresh ends it. */
  rememberMe: boolean
  /** Username persisted for login-form prefill (only set when remembered). */
  rememberedUsername: string | null
  setAuth: (token: string, username: string, role: string, fullName?: string | null, email?: string | null) => void
  setProfile: (fullName: string | null, email: string | null) => void
  setRememberMe: (remember: boolean) => void
  logout: () => void
}

function readStored(): Record<string, unknown> | null {
  try {
    const raw = localStorage.getItem(AUTH_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

// A pre-change (or remembered) localStorage blob restores the session and
// migrates as remembered=true so existing users are not logged out.
const stored = readStored()
const rememberedUsername = localStorage.getItem(REMEMBERED_USER_KEY)
const initial = stored ?? { token: null, username: null, role: null, fullName: null, email: null }

function persistAuth(state: AuthState) {
  localStorage.setItem(
    AUTH_KEY,
    JSON.stringify({
      token: state.token,
      username: state.username,
      role: state.role,
      fullName: state.fullName,
      email: state.email,
    }),
  )
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: (initial.token as string) ?? null,
  username: (initial.username as string) ?? null,
  role: (initial.role as string) ?? null,
  fullName: (initial.fullName as string) ?? null,
  email: (initial.email as string) ?? null,
  rememberMe: Boolean(initial.token) || Boolean(rememberedUsername),
  rememberedUsername,
  setAuth: (token, username, role, fullName = null, email = null) => {
    const { rememberMe } = get()
    if (rememberMe) {
      persistAuth({ ...get(), token, username, role, fullName, email } as AuthState)
      localStorage.setItem(REMEMBERED_USER_KEY, username)
    } else {
      // Drop any previously remembered session so a refresh cannot
      // resurrect stale credentials.
      localStorage.removeItem(AUTH_KEY)
      localStorage.removeItem(REMEMBERED_USER_KEY)
    }
    set({ token, username, role, fullName, email, rememberedUsername: rememberMe ? username : null })
  },
  setProfile: (fullName, email) => {
    const state = useAuthStore.getState()
    if (state.rememberMe) {
      persistAuth({ ...state, fullName, email })
    }
    set({ fullName, email })
  },
  setRememberMe: (remember) => set({ rememberMe: remember }),
  logout: () => {
    localStorage.removeItem(AUTH_KEY)
    localStorage.removeItem(REMEMBERED_USER_KEY)
    set({
      token: null,
      username: null,
      role: null,
      fullName: null,
      email: null,
      rememberMe: false,
      rememberedUsername: null,
    })
  },
}))
