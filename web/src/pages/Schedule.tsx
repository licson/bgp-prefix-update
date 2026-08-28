import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  Paper, Typography, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, Button, TextField, Box, Chip, LinearProgress,
  Alert, CircularProgress
} from '@mui/material'
import { PlayArrow } from '@mui/icons-material'
import { formatDate } from '../lib/formatDate'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'
import { useTaskStore } from '../store/tasks'

export default function Schedule() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const activeTasks = useTaskStore((s) => s.activeTasks)
  const subscribe = useTaskStore((s) => s.subscribe)
  const [cronFetch, setCronFetch] = useState('0 */6 * * *')
  const [cronPush, setCronPush] = useState('0 */12 * * *')

  const hasRunning = Object.values(activeTasks).some(
    (t) => (t.type === 'fetch' || t.type === 'push') && t.status !== 'succeeded' && t.status !== 'failed'
  )

  const { data: schedules = [], isLoading, isError, error } = useQuery({
    queryKey: ['schedule'],
    queryFn: () => api.get('/schedule').then((r) => r.data),
  })

  const { data: recentTasks = [] } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => api.get('/tasks?limit=5').then((r) => r.data),
    refetchInterval: hasRunning ? 3000 : false,
  })

  const updateMutation = useMutation({
    mutationFn: ({ job_type, cron_expression }: any) =>
      api.put(`/schedule/${job_type}?cron_expression=${encodeURIComponent(cron_expression)}&enabled=true`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedule'] })
      enqueue('Schedule updated', 'success')
    },
  })

  const triggerFetch = useMutation({
    mutationFn: () => api.post('/schedule/trigger-fetch'),
    onSuccess: (response: any) => {
      const taskId = response.data.task_id
      subscribe(taskId, 'fetch')
      enqueue('Fetch cycle started', 'info')
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
    },
    onError: (err: any) => {
      const msg = err?.response?.data?.detail || 'Fetch cycle failed to start'
      enqueue(msg, 'error')
    },
  })

  const triggerPush = useMutation({
    mutationFn: () => api.post('/schedule/trigger-push'),
    onSuccess: (response: any) => {
      const taskId = response.data.task_id
      subscribe(taskId, 'push')
      enqueue('Push cycle started', 'info')
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
    },
    onError: (err: any) => {
      const msg = err?.response?.data?.detail || 'Push cycle failed to start'
      enqueue(msg, 'error')
    },
  })

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    )
  }

  if (isError) {
    return (
      <Alert severity="error" sx={{ m: 2 }}>
        Failed to load schedule: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  const fetchTask = Object.values(activeTasks).find((t) => t.type === 'fetch')
  const pushTask = Object.values(activeTasks).find((t) => t.type === 'push')

  return (
    <Box>
      <Typography variant="pageTitle" gutterBottom>Schedule Configuration</Typography>

      {fetchTask && (
        <Paper sx={{ p: 2, mb: 2 }}>
          <Typography variant="subtitle1">Fetch Cycle Running</Typography>
          <LinearProgress variant="determinate" value={fetchTask.progress} sx={{ my: 1 }} />
          <Typography variant="body2" color="text.secondary">
            {fetchTask.message || 'Processing...'} ({fetchTask.progress}%)
          </Typography>
        </Paper>
      )}

      {pushTask && (
        <Paper sx={{ p: 2, mb: 2 }}>
          <Typography variant="subtitle1">Push Cycle Running</Typography>
          <LinearProgress variant="determinate" value={pushTask.progress} sx={{ my: 1 }} />
          <Typography variant="body2" color="text.secondary">
            {pushTask.message || 'Processing...'} ({pushTask.progress}%)
          </Typography>
        </Paper>
      )}

      <TableContainer component={Paper} sx={{ mb: 2 }}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Job</TableCell>
              <TableCell>Cron Expression</TableCell>
              <TableCell>Enabled</TableCell>
              <TableCell>Last Run</TableCell>
              <TableCell>Status</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {schedules.map((s: any) => (
              <TableRow key={s.id}>
                <TableCell>{s.job_type}</TableCell>
                <TableCell><Chip label={s.cron_expression} /></TableCell>
                <TableCell>{s.enabled ? 'Yes' : 'No'}</TableCell>
                <TableCell>{formatDate(s.last_run_at, 'Never')}</TableCell>
                <TableCell>
                  {s.last_run_status && (
                    <Chip
                      label={s.last_run_status}
                      color={s.last_run_status === 'success' ? 'success' : s.last_run_status === 'partial' ? 'warning' : 'error'}
                      size="small"
                    />
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
        <Paper sx={{ p: 2, flex: 1 }}>
          <Typography variant="subtitle1">Update Fetch Schedule</Typography>
          <TextField size="small" value={cronFetch} onChange={(e) => setCronFetch(e.target.value)}
            sx={{ mr: 1, minWidth: 200 }} helperText="Cron expression (e.g. 0 */6 * * *)" />
          <Button variant="outlined" onClick={() => updateMutation.mutate({ job_type: 'fetch', cron_expression: cronFetch })}>
            Update
          </Button>
        </Paper>
        <Paper sx={{ p: 2, flex: 1 }}>
          <Typography variant="subtitle1">Update Push Schedule</Typography>
          <TextField size="small" value={cronPush} onChange={(e) => setCronPush(e.target.value)}
            sx={{ mr: 1, minWidth: 200 }} helperText="Cron expression (e.g. 0 */12 * * *)" />
          <Button variant="outlined" onClick={() => updateMutation.mutate({ job_type: 'push', cron_expression: cronPush })}>
            Update
          </Button>
        </Paper>
      </Box>

      <Box sx={{ display: 'flex', gap: 2 }}>
        <Button variant="contained" startIcon={<PlayArrow />}
          onClick={() => triggerFetch.mutate()}
          disabled={hasRunning || triggerFetch.isPending}>
          Trigger Fetch Now
        </Button>
        <Button variant="contained" startIcon={<PlayArrow />}
          onClick={() => triggerPush.mutate()}
          disabled={hasRunning || triggerPush.isPending}>
          Trigger Push Now
        </Button>
      </Box>

      {recentTasks.length > 0 && (
        <Paper sx={{ p: 2, mt: 3 }}>
          <Typography variant="subtitle1" gutterBottom>Recent Tasks</Typography>
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>ID</TableCell>
                  <TableCell>Type</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Progress</TableCell>
                  <TableCell>Triggered By</TableCell>
                  <TableCell>Completed</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {recentTasks.map((t: any) => (
                  <TableRow key={t.id}>
                    <TableCell>{t.id}</TableCell>
                    <TableCell>{t.task_type}</TableCell>
                    <TableCell>
                      <Chip label={t.status} size="small"
                        color={t.status === 'succeeded' ? 'success' : t.status === 'failed' ? 'error' : 'default'} />
                    </TableCell>
                    <TableCell>{t.progress}%</TableCell>
                    <TableCell>{t.triggered_by}</TableCell>
                    <TableCell>{formatDate(t.completed_at)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Paper>
      )}
    </Box>
  )
}