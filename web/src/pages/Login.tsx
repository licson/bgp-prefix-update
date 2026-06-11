import { useState, useEffect } from 'react'
import { Box, Card, CardContent, TextField, Button, Typography, Alert } from '@mui/material'
import api from '../api/client'
import { useAuthStore } from '../store/auth'
import { useConfigStore } from '../store/config'

export default function Login() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const setAuth = useAuthStore((s) => s.setAuth)
  const displayName = useConfigStore((s) => s.displayName)

  useEffect(() => {
    document.title = displayName
  }, [displayName])

  const handleSubmit = async () => {
    try {
      setError('')
      const { data } = await api.post('/auth/login', { username, password })
      setAuth(data.token, data.username, data.role, data.full_name, data.email)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Login failed')
    }
  }

  return (
    <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh' }}>
      <Card sx={{ minWidth: 360 }}>
        <CardContent>
          <Typography variant="h5" gutterBottom>{displayName}</Typography>
          {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
          <TextField fullWidth label="Username" margin="normal" value={username}
            onChange={(e) => setUsername(e.target.value)} />
          <TextField fullWidth label="Password" type="password" margin="normal" value={password}
            onChange={(e) => setPassword(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSubmit()} />
          <Button fullWidth variant="contained" sx={{ mt: 2 }} onClick={handleSubmit}>Login</Button>
        </CardContent>
      </Card>
    </Box>
  )
}