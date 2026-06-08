import { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import { Alert, Box } from '@mui/material'

interface Props {
  children: ReactNode
  requiredRole?: 'admin' | 'operator' | 'viewer'
}

const roleLevel: Record<string, number> = { admin: 3, operator: 2, viewer: 1 }

export default function ProtectedRoute({ children, requiredRole = 'viewer' }: Props) {
  const { token, role } = useAuthStore()

  if (!token) return <Navigate to="/" replace />

  if (requiredRole && role && (roleLevel[role] || 0) < (roleLevel[requiredRole] || 0)) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="warning">
          Access denied. This page requires the <strong>{requiredRole}</strong> role.
        </Alert>
      </Box>
    )
  }

  return <>{children}</>
}