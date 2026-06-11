import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useEffect } from 'react'
import {
  Paper, Typography, TextField, Button, CircularProgress, Alert, Grid, Divider
} from '@mui/material'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'

const KNOWN_SETTINGS = [
  { key: 'display_name', label: 'System Display Name', type: 'text' },
  { key: 'audit_log_retention_days', label: 'Audit Log Retention (days)', type: 'number' },
  { key: 'timezone', label: 'Timezone', type: 'text' },
  { key: 'smtp_host', label: 'SMTP Host', type: 'text' },
  { key: 'smtp_port', label: 'SMTP Port', type: 'number' },
  { key: 'smtp_user', label: 'SMTP Username', type: 'text' },
  { key: 'smtp_password', label: 'SMTP Password', type: 'password' },
  { key: 'routinator_url', label: 'Routinator URL', type: 'text' },
]

export default function SystemSettings() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const [form, setForm] = useState<Record<string, string>>({})
  const [dirty, setDirty] = useState<Record<string, boolean>>({})

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['settings'],
    queryFn: () => api.get('/settings').then((r) => r.data),
  })

  useEffect(() => {
    if (data) {
      const initial: Record<string, string> = {}
      for (const s of KNOWN_SETTINGS) {
        initial[s.key] = data[s.key]?.value ?? ''
      }
      setForm(initial)
    }
  }, [data])

  const mutation = useMutation({
    mutationFn: (payload: Record<string, string>) => api.put('/settings', payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['settings'] })
      setDirty({})
      enqueue('Settings saved successfully', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to save settings', 'error')
    },
  })

  const handleChange = (key: string, value: string) => {
    setForm((prev) => ({ ...prev, [key]: value }))
    setDirty((prev) => ({ ...prev, [key]: true }))
  }

  const handleSave = () => {
    const changed: Record<string, string> = {}
    for (const key of Object.keys(dirty)) {
      if (dirty[key]) {
        changed[key] = form[key] ?? ''
      }
    }
    if (Object.keys(changed).length === 0) {
      enqueue('No changes to save', 'info')
      return
    }
    mutation.mutate(changed)
  }

  if (isLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', padding: '2rem' }}>
        <CircularProgress />
      </div>
    )
  }

  if (isError) {
    return (
      <Alert severity="error" sx={{ m: 2 }}>
        Failed to load settings: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <>
      <Typography variant="h5" gutterBottom>System Settings</Typography>
      <Paper sx={{ p: 3, maxWidth: 600 }}>
        <Grid container spacing={2}>
          {KNOWN_SETTINGS.map((s) => (
            <Grid size={{ xs: 12 }} key={s.key}>
              <TextField
                fullWidth
                label={s.label}
                type={s.type === 'number' ? 'number' : s.type === 'password' ? 'password' : 'text'}
                value={form[s.key] ?? ''}
                onChange={(e) => handleChange(s.key, e.target.value)}
                variant="outlined"
              />
            </Grid>
          ))}
        </Grid>
        <Divider sx={{ my: 2 }} />
        <Button
          variant="contained"
          onClick={handleSave}
          disabled={mutation.isPending || Object.keys(dirty).length === 0}
        >
          {mutation.isPending ? 'Saving...' : 'Save Settings'}
        </Button>
      </Paper>
    </>
  )
}