import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useRef, useEffect } from 'react'
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, TextField, DialogActions,
  Paper, Typography, Chip, IconButton, CircularProgress, Alert, LinearProgress,
  Select, MenuItem, FormControl, InputLabel
} from '@mui/material'
import { Delete, Add, PlayArrow, ToggleOn, ToggleOff, Visibility } from '@mui/icons-material'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'
import { useAuthStore } from '../store/auth'
import ConfigPreviewDialog from '../components/ConfigPreviewDialog'

export default function RouterManagement() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ name: '', hostname: '', platform: 'iosxr', port: 22, dry_run: true })
  const [activeTask, setActiveTask] = useState<{ id: number; routerId: number } | null>(null)
  const [taskProgress, setTaskProgress] = useState<{ progress: number; message: string; status: string } | null>(null)
  const [previewRouter, setPreviewRouter] = useState<{ id: number; name: string } | null>(null)
  const eventSourceRef = useRef<EventSource | null>(null)

  const { data: routers = [], isLoading, isError, error } = useQuery({
    queryKey: ['routers'],
    queryFn: () => api.get('/routers').then((r) => r.data),
  })

  const createMutation = useMutation({
    mutationFn: () => api.post('/routers', form),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['routers'] })
      setOpen(false)
      enqueue('Router created successfully', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to create router', 'error')
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.delete(`/routers/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['routers'] })
      enqueue('Router deleted successfully', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to delete router', 'error')
    },
  })

  const toggleDryRun = useMutation({
    mutationFn: ({ id, dry_run }: { id: number; dry_run: boolean }) =>
      api.post(`/routers/${id}/dry-run?dry_run=${dry_run}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['routers'] })
      enqueue('Dry-run toggled', 'success')
    },
  })

  const forceUpdate = useMutation({
    mutationFn: (id: number) => api.post(`/routers/${id}/force-update`),
    onSuccess: (response: any, routerId: number) => {
      const taskId = response.data.task_id
      setActiveTask({ id: taskId, routerId })
      enqueue(`Force update started for router ${routerId}`, 'info')
      openEventSource(taskId, routerId)
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Force update failed', 'error')
    },
  })

  function openEventSource(taskId: number, routerId: number) {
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
        enqueue(`Force update complete for router ${routerId}`, 'success')
        setActiveTask(null)
        es.close()
        queryClient.invalidateQueries({ queryKey: ['routers'] })
      } else if (data.status === 'failed') {
        enqueue(`Force update failed for router ${routerId}: ${data.error || 'Unknown error'}`, 'error')
        setActiveTask(null)
        es.close()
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
      <div style={{ display: 'flex', justifyContent: 'center', padding: '2rem' }}>
        <CircularProgress />
      </div>
    )
  }

  if (isError) {
    return (
      <Alert severity="error" sx={{ m: 2 }}>
        Failed to load routers: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <>
      <Typography variant="h5" gutterBottom>Router Management</Typography>
      <Button variant="contained" startIcon={<Add />} sx={{ mb: 2 }} onClick={() => setOpen(true)}>
        Add Router
      </Button>

      {activeTask && taskProgress && (
        <Paper sx={{ p: 2, mb: 2 }}>
          <Typography variant="subtitle1">Force Update Running (Router {activeTask.routerId})</Typography>
          <LinearProgress variant="determinate" value={taskProgress.progress} sx={{ my: 1 }} />
          <Typography variant="body2" color="text.secondary">
            {taskProgress.message || 'Processing...'} ({taskProgress.progress}%)
          </Typography>
        </Paper>
      )}

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Hostname</TableCell>
              <TableCell>Platform</TableCell>
              <TableCell>Dry Run</TableCell>
              <TableCell>Last Push</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {routers.map((r: any) => (
              <TableRow key={r.id}>
                <TableCell>{r.name}</TableCell>
                <TableCell>{r.hostname}</TableCell>
                <TableCell>{r.platform}</TableCell>
                <TableCell>
                  <IconButton onClick={() => toggleDryRun.mutate({ id: r.id, dry_run: !r.dry_run })}>
                    {r.dry_run ? <ToggleOn color="primary" /> : <ToggleOff />}
                  </IconButton>
                </TableCell>
                <TableCell>
                  {r.last_push_at ? new Date(r.last_push_at).toLocaleString() : 'Never'}
                  {r.last_push_result && (
                    <Chip label={r.last_push_result} size="small" sx={{ ml: 1 }}
                      color={r.last_push_result === 'success' ? 'success' : 'error'} />
                  )}
                </TableCell>
                <TableCell>
                  {r.dry_run ? (
                    <IconButton
                      color="info"
                      onClick={() => setPreviewRouter({ id: r.id, name: r.name })}
                    >
                      <Visibility />
                    </IconButton>
                  ) : (
                    <IconButton
                      color="primary"
                      onClick={() => forceUpdate.mutate(r.id)}
                      disabled={!!activeTask || forceUpdate.isPending}
                    >
                      <PlayArrow />
                    </IconButton>
                  )}
                  <IconButton color="error" onClick={() => deleteMutation.mutate(r.id)} disabled={deleteMutation.isPending}>
                    <Delete />
                  </IconButton>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={open} onClose={() => setOpen(false)}>
        <DialogTitle>Add Router</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="Name" margin="dense"
            onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <TextField fullWidth label="Hostname" margin="dense"
            onChange={(e) => setForm({ ...form, hostname: e.target.value })} />
          <FormControl fullWidth margin="dense">
            <InputLabel id="platform-label">Platform</InputLabel>
            <Select
              labelId="platform-label"
              label="Platform"
              value={form.platform}
              onChange={(e) => setForm({ ...form, platform: e.target.value })}
            >
              <MenuItem value="iosxr">Cisco IOS XR</MenuItem>
              <MenuItem value="junos">Juniper Junos</MenuItem>
              <MenuItem value="eos">Arista EOS</MenuItem>
            </Select>
          </FormControl>
          <TextField fullWidth label="Port" type="number" margin="dense" defaultValue={22}
            onChange={(e) => setForm({ ...form, port: parseInt(e.target.value) || 22 })} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => createMutation.mutate()} disabled={createMutation.isPending}>
            Add
          </Button>
        </DialogActions>
      </Dialog>

      <ConfigPreviewDialog
        open={previewRouter !== null}
        routerId={previewRouter?.id ?? null}
        routerName={previewRouter?.name ?? ''}
        onClose={() => setPreviewRouter(null)}
      />
    </>
  )
}
