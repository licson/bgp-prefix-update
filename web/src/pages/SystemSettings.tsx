import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useEffect } from 'react'
import {
  Box, Paper, Typography, TextField, Button, CircularProgress, Alert, Grid,
  Select, MenuItem, FormControl, InputLabel
} from '@mui/material'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'
import { useThemeStore } from '../store/theme'

const TIMEZONES = typeof (Intl as any).supportedValuesOf === 'function'
  ? (Intl as any).supportedValuesOf('timeZone')
  : ['UTC', 'America/New_York', 'America/Chicago', 'America/Denver', 'America/Los_Angeles',
     'Europe/London', 'Europe/Berlin', 'Europe/Paris', 'Europe/Moscow',
     'Asia/Tokyo', 'Asia/Shanghai', 'Asia/Kolkata', 'Asia/Dubai',
     'Australia/Sydney', 'Pacific/Auckland']

const KNOWN_SETTINGS = [
  { key: 'display_name', label: 'System Display Name', type: 'text' },
  { key: 'timezone', label: 'Timezone', type: 'select', options: TIMEZONES },
  { key: 'ui_theme', label: 'UI Theme', type: 'select', options: ['auto', 'light', 'dark'] },
  { key: 'audit_log_retention_days', label: 'Audit Log Retention (days)', type: 'number' },
  { key: 'smtp_host', label: 'SMTP Host', type: 'text' },
  { key: 'smtp_port', label: 'SMTP Port', type: 'number' },
  { key: 'smtp_user', label: 'SMTP Username', type: 'text' },
  { key: 'smtp_password', label: 'SMTP Password', type: 'password' },
  { key: 'routinator_url', label: 'Routinator URL', type: 'text' },
]

const SETTINGS_GROUPS = [
  { title: 'General', keys: ['display_name', 'timezone'] },
  { title: 'Appearance', keys: ['ui_theme'] },
  { title: 'Data Retention', keys: ['audit_log_retention_days'] },
  { title: 'SMTP Configuration', keys: ['smtp_host', 'smtp_port', 'smtp_user', 'smtp_password'] },
  { title: 'Integrations', keys: ['routinator_url'] },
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
    if (key === 'ui_theme') {
      useThemeStore.getState().setMode(value as 'light' | 'dark' | 'auto')
    }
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

  function renderField(s: any) {
    if (s.type === 'select') {
      return (
        <FormControl fullWidth variant="outlined">
          <InputLabel>{s.label}</InputLabel>
          <Select
            value={form[s.key] || s.options[0]}
            label={s.label}
            onChange={(e) => handleChange(s.key, e.target.value)}
          >
            {s.options.map((opt: string) => (
              <MenuItem key={opt} value={opt}>{opt}</MenuItem>
            ))}
          </Select>
        </FormControl>
      )
    }
    return (
      <TextField
        fullWidth
        label={s.label}
        type={s.type === 'number' ? 'number' : s.type === 'password' ? 'password' : 'text'}
        value={form[s.key] ?? ''}
        onChange={(e) => handleChange(s.key, e.target.value)}
        variant="outlined"
      />
    )
  }

  return (
    <>
      <Typography variant="h5" gutterBottom>System Settings</Typography>
      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, mb: 2 }}>
        {SETTINGS_GROUPS.map((group) => (
          <Paper key={group.title} sx={{ p: 3, width: { xs: '100%', sm: 360 } }}>
            <Typography variant="h6" gutterBottom>{group.title}</Typography>
            <Grid container spacing={2}>
              {group.keys.map((key) => {
                const s = KNOWN_SETTINGS.find((k) => k.key === key)
                if (!s) return null
                return (
                  <Grid size={{ xs: 12 }} key={s.key}>
                    {renderField(s)}
                  </Grid>
                )
              })}
            </Grid>
          </Paper>
        ))}
      </Box>
      <Button
        variant="contained"
        onClick={handleSave}
        disabled={mutation.isPending || Object.keys(dirty).length === 0}
      >
        {mutation.isPending ? 'Saving...' : 'Save Settings'}
      </Button>
    </>
  )
}