import { Routes, Route, Navigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useEffect } from 'react'
import { CircularProgress, Box } from '@mui/material'
import { useAuthStore } from './store/auth'
import { useConfigStore } from './store/config'
import { useThemeStore } from './store/theme'
import api from './api/client'
import Layout from './components/Layout'
import Login from './pages/Login'
import SetupWizard from './pages/SetupWizard'
import ASNManagement from './pages/ASNManagement'
import ASNDetail from './pages/ASNDetail'
import DiffViewer from './pages/DiffViewer'
import RouterManagement from './pages/router-management'
import RouterDetail from './pages/RouterDetail'
import VaultManagement from './pages/VaultManagement'
import Exclusions from './pages/Exclusions'
import Schedule from './pages/Schedule'
import AuditLog from './pages/AuditLog'
import Users from './pages/Users'
import SystemSettings from './pages/SystemSettings'
import ProtectedRoute from './components/ProtectedRoute'
import ErrorBoundary from './components/ErrorBoundary'

function App() {
  const token = useAuthStore((s) => s.token)
  const setDisplayName = useConfigStore((s) => s.setDisplayName)
  const setTimezone = useConfigStore((s) => s.setTimezone)

  const { data: bootstrap, isLoading } = useQuery({
    queryKey: ['bootstrap'],
    queryFn: () => api.get('/auth/bootstrap').then((r) => r.data),
    staleTime: Infinity,
  })

  useEffect(() => {
    if (bootstrap?.display_name) {
      setDisplayName(bootstrap.display_name)
      document.title = bootstrap.display_name
    }
    if (bootstrap?.ui_theme) {
      useThemeStore.getState().setMode(bootstrap.ui_theme)
    }
    if (bootstrap?.timezone) {
      setTimezone(bootstrap.timezone)
    }
  }, [bootstrap, setDisplayName, setTimezone])

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh' }}>
        <CircularProgress />
      </Box>
    )
  }

  if (bootstrap?.needsSetup) {
    return <SetupWizard />
  }

  if (!token) {
    return <Login />
  }

  return (
    <Layout>
      <ErrorBoundary>
        <Routes>
          <Route path="/" element={<Navigate to="/asns" replace />} />
          <Route path="/asns" element={<ProtectedRoute><ASNManagement /></ProtectedRoute>} />
          <Route path="/asns/:asnId" element={<ProtectedRoute><ASNDetail /></ProtectedRoute>} />
          <Route path="/asns/:asnId/diff" element={<ProtectedRoute><DiffViewer /></ProtectedRoute>} />
          <Route path="/routers" element={<ProtectedRoute><RouterManagement /></ProtectedRoute>} />
          <Route path="/routers/:id" element={<ProtectedRoute><RouterDetail /></ProtectedRoute>} />
          <Route path="/vault" element={<ProtectedRoute requiredRole="admin"><VaultManagement /></ProtectedRoute>} />
          <Route path="/exclusions" element={<ProtectedRoute><Exclusions /></ProtectedRoute>} />
          <Route path="/schedule" element={<ProtectedRoute><Schedule /></ProtectedRoute>} />
          <Route path="/audit-log" element={<ProtectedRoute><AuditLog /></ProtectedRoute>} />
          <Route path="/users" element={<ProtectedRoute requiredRole="admin"><Users /></ProtectedRoute>} />
          <Route path="/settings" element={<ProtectedRoute requiredRole="admin"><SystemSettings /></ProtectedRoute>} />
        </Routes>
      </ErrorBoundary>
    </Layout>
  )
}

export default App