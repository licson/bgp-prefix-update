import { useState } from 'react'
import { Box, Card, CardContent, TextField, Button, Typography, Alert } from '@mui/material'
import api from '../api/client'

export default function SetupWizard() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [redirect, setRedirect] = useState(false)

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
    <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh' }}>
      <Card sx={{ minWidth: 360 }}>
        <CardContent>
          <Typography variant="h5" gutterBottom>IRR/RPKI Router Sync</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Create your first administrator account
          </Typography>
          {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
          <TextField fullWidth label="Username" margin="normal" value={username}
            onChange={(e) => setUsername(e.target.value)} disabled={submitting} />
          <TextField fullWidth label="Password" type="password" margin="normal" value={password}
            onChange={(e) => setPassword(e.target.value)} disabled={submitting} />
          <TextField fullWidth label="Confirm Password" type="password" margin="normal" value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            error={!!validationError}
            helperText={validationError}
            disabled={submitting}
            onKeyDown={(e) => e.key === 'Enter' && handleSubmit()} />
          <Button fullWidth variant="contained" sx={{ mt: 2 }}
            onClick={handleSubmit}
            disabled={submitting || !username || !password || !!validationError}>
            Create Admin Account
          </Button>
        </CardContent>
      </Card>
    </Box>
  )
}