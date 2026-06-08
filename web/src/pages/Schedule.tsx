import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useRef, useEffect } from 'react'
import {
  Paper, Typography, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, Button, TextField, Box, Chip, LinearProgress,
  Alert, CircularProgress
} from '@mui/material'
import { PlayArrow } from '@mui/icons-material'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'
import { useAuthStore } from '../store/auth'

export default function Schedule() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const [cronFetch, setCronFetch] = useState('0 */6 * * *')
  const [cronPush, setCronPush] = useState('0 */12 * * *')
  const [activeTask, setActiveTask] = useState<{ id: number; type: string } | null>(null)
  const [taskProgress, setTaskProgress] = useState<{ progress: number; message: string; status: string } | null>(null)
  const eventSourceRef = useRef<EventSource | null>(null)

  const { data: schedules = [], isLoading, isError, error } = useQuery({
    queryKey: ['schedule'],
    queryFn: () => api.get('/schedule').then((r) => r.data),
  })

  const { data: recentTasks = [] } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => api.get('/tasks?task_type=fetch&limit=5').then((r) => r.data),
    refetchInterval: activeTask ? 3000 : false,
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
      setActiveTask({ id: taskId, type: 'fetch' })
      enqueue('Fetch cycle started', 'info')
      openEventSource(taskId)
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
      setActiveTask({ id: taskId, type: 'push' })
      enqueue('Push cycle started', 'info')
      openEventSource(taskId)
    },
    onError: (err: any) => {
      const msg = err?.response?.data?.detail || 'Push cycle failed to start'
      enqueue(msg, 'error')
    },
  })

  function openEventSource(taskId: number) {
    if (eventSourceRef.current) {
      eventSourceRef.current.close()
    }
    const token = useAuthStore.getState().token || ''
    const es = new EventSource(`/api/tasks/${taskId}/stream?token=${token}`)
    eventSourceRef.current = es

    es.onmessage = (event) => {
      const data = JSON.parse(event.data)
      setTaskProgress({
        progress: data.progress,
        message: data.message,
        status: data.status,
      })
      if (data.status === 'succeeded') {
        enqueue(`${activeTask?.type === 'fetch' ? 'Fetch' : 'Push'} cycle complete`, 'success')
        setActiveTask(null)
        es.close()
        queryClient.invalidateQueries({ queryKey: ['schedule'] })
        queryClient.invalidateQueries({ queryKey: ['tasks'] })
      } else if (data.status === 'failed') {
        enqueue(`${activeTask?.type === 'fetch' ? 'Fetch' : 'Push'} cycle failed: ${data.error || 'Unknown error'}`, 'error')
        setActiveTask(null)
        es.close()
        queryClient.invalidateQueries({ queryKey: ['tasks'] })
      }
    }

    es.onerror = () => {
      es.close()
    }
  }

  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close()
      }
    }
  }, [])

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

  return (
    <Box>
      <Typography variant="h5" gutterBottom>Schedule Configuration</Typography>

      {activeTask && taskProgress && (
        <Paper sx={{ p: 2, mb: 2 }}>
          <Typography variant="subtitle1">
            {activeTask.type === 'fetch' ? 'Fetch Cycle' : 'Push Cycle'} Running
          </Typography>
          <LinearProgress variant="determinate" value={taskProgress.progress} sx={{ my: 1 }} />
          <Typography variant="body2" color="text.secondary">
            {taskProgress.message || 'Processing...'} ({taskProgress.progress}%)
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
                <TableCell>{s.last_run_at ? new Date(s.last_run_at).toLocaleString() : 'Never'}</TableCell>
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

      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="subtitle1">Update Fetch Schedule</Typography>
        <TextField size="small" value={cronFetch} onChange={(e) => setCronFetch(e.target.value)}
          sx={{ mr: 1, minWidth: 200 }} helperText="Cron expression (e.g. 0 */6 * * *)" />
        <Button variant="outlined" onClick={() => updateMutation.mutate({ job_type: 'fetch', cron_expression: cronFetch })}>
          Update
        </Button>
      </Paper>

      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="subtitle1">Update Push Schedule</Typography>
        <TextField size="small" value={cronPush} onChange={(e) => setCronPush(e.target.value)}
          sx={{ mr: 1, minWidth: 200 }} helperText="Cron expression (e.g. 0 */12 * * *)" />
        <Button variant="outlined" onClick={() => updateMutation.mutate({ job_type: 'push', cron_expression: cronPush })}>
          Update
        </Button>
      </Paper>

      <Box sx={{ display: 'flex', gap: 2 }}>
        <Button variant="contained" startIcon={<PlayArrow />}
          onClick={() => triggerFetch.mutate()}
          disabled={!!activeTask || triggerFetch.isPending}>
          Trigger Fetch Now
        </Button>
        <Button variant="contained" startIcon={<PlayArrow />}
          onClick={() => triggerPush.mutate()}
          disabled={!!activeTask || triggerPush.isPending}>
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
                    <TableCell>{t.completed_at ? new Date(t.completed_at).toLocaleString() : '-'}</TableCell>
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
