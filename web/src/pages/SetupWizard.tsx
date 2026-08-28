import { useState } from 'react'
import { Box, TextField, Button, Typography, Alert } from '@mui/material'
import api from '../api/client'
import { useConfigStore } from '../store/config'
import AuthLayout from '../components/AuthLayout'
import PageHeader from '../components/PageHeader'

export default function SetupWizard() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [redirect, setRedirect] = useState(false)
  const displayName = useConfigStore((s) => s.displayName)

  const validationError =
    password !== confirmPassword ? 'Passwords do not match' :
    password.length > 0 && password.length < 8 ? 'Password must be at least 8 characters' :
    ''

  const handleSubmit = async () => {
    if (!username || !password || validationError) return
    setSubmitting(true)
    setError('')
    try {
      await api.post('/auth/setup', { username, password })
      setRedirect(true)
    } catch (err: any) {
      if (err.response?.status === 409) {
        setError('Setup has already been completed. Redirecting to login...')
        setTimeout(() => setRedirect(true), 1500)
      } else {
        setError(err.response?.data?.detail || 'Setup failed')
        setSubmitting(false)
      }
    }
  }

  if (redirect) {
    window.location.href = '/'
    return null
  }

  return (
    <AuthLayout>
      <Box sx={{ width: '100%', maxWidth: 440 }}>
        <PageHeader
          variant="auth"
          title={displayName}
          subtitle="Create your first administrator account"
        />
        {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}
        <Box component="form" onSubmit={(e) => { e.preventDefault(); handleSubmit() }} sx={{ mt: 3 }}>
          <TextField fullWidth label="Username" margin="normal" value={username}
            onChange={(e) => setUsername(e.target.value)} disabled={submitting} />
          <TextField fullWidth label="Password" type="password" margin="normal" value={password}
            onChange={(e) => setPassword(e.target.value)} disabled={submitting} />
          <TextField fullWidth label="Confirm Password" type="password" margin="normal" value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            error={!!validationError}
            helperText={validationError}
            disabled={submitting} />
          <Button fullWidth variant="contained" type="submit" sx={{ mt: 2 }}
            disabled={submitting || !username || !password || !!validationError}>
            {submitting ? 'Creating...' : 'Create Admin Account'}
          </Button>
        </Box>
      </Box>
    </AuthLayout>
  )
}