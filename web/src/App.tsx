import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './store/auth'
import Layout from './components/Layout'
import Login from './pages/Login'
import ASNManagement from './pages/ASNManagement'
import ASNDetail from './pages/ASNDetail'
import DiffViewer from './pages/DiffViewer'
import RouterManagement from './pages/RouterManagement'
import VaultManagement from './pages/VaultManagement'
import Exclusions from './pages/Exclusions'
import Schedule from './pages/Schedule'
import AuditLog from './pages/AuditLog'
import Users from './pages/Users'
import ProtectedRoute from './components/ProtectedRoute'
import ErrorBoundary from './components/ErrorBoundary'

function App() {
  const token = useAuthStore((s) => s.token)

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
          <Route path="/vault" element={<ProtectedRoute requiredRole="admin"><VaultManagement /></ProtectedRoute>} />
          <Route path="/exclusions" element={<ProtectedRoute><Exclusions /></ProtectedRoute>} />
          <Route path="/schedule" element={<ProtectedRoute><Schedule /></ProtectedRoute>} />
          <Route path="/audit-log" element={<ProtectedRoute><AuditLog /></ProtectedRoute>} />
          <Route path="/users" element={<ProtectedRoute requiredRole="admin"><Users /></ProtectedRoute>} />
        </Routes>
      </ErrorBoundary>
    </Layout>
  )
}

export default App