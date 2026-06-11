import React from 'react'
import ReactDOM from 'react-dom/client'
import { QueryClient, QueryClientProvider, QueryCache, MutationCache } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import { ThemeProvider } from '@mui/material/styles'
import CssBaseline from '@mui/material/CssBaseline'
import App from './App'
import SnackbarProvider from './components/SnackbarProvider'
import { useNotificationStore } from './store/notifications'
import { createAppTheme } from './theme'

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
    <ThemeProvider theme={createAppTheme('light')}>
      <CssBaseline />
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <SnackbarProvider />
          <App />
        </BrowserRouter>
      </QueryClientProvider>
    </ThemeProvider>
  </React.StrictMode>,
)