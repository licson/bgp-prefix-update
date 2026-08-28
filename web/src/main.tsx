import React from 'react'
import ReactDOM from 'react-dom/client'
import { QueryClient, QueryClientProvider, QueryCache, MutationCache } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import '@fontsource/inter/400.css'
import '@fontsource/inter/500.css'
import '@fontsource/inter/600.css'
import '@fontsource/inter/700.css'
import '@fontsource/jetbrains-mono/400.css'
import '@fontsource/jetbrains-mono/500.css'
import '@fontsource/jetbrains-mono/600.css'
import App from './App'
import SnackbarProvider from './components/SnackbarProvider'
import { useNotificationStore } from './store/notifications'
import { ThemeModeProvider } from './theme/ThemeProvider'

const enqueue = useNotificationStore.getState().enqueue

const queryClient = new QueryClient({
  queryCache: new QueryCache({
    onError: (err: any) => {
      const msg = err?.response?.data?.detail || err?.message || 'Request failed'
      enqueue(msg, 'error')
    },
  }),
  mutationCache: new MutationCache({
    onError: (err: any) => {
      const msg = err?.response?.data?.detail || err?.message || 'Request failed'
      enqueue(msg, 'error')
    },
  }),
  defaultOptions: {
    queries: {
      retry: 1,
    },
  },
})

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ThemeModeProvider>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <SnackbarProvider />
          <App />
        </BrowserRouter>
      </QueryClientProvider>
    </ThemeModeProvider>
  </React.StrictMode>,
)