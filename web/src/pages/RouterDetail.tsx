import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Box, Paper, Typography, Button, TextField, Chip, Grid, Dialog, DialogTitle,
  DialogContent, DialogActions, Alert, CircularProgress, Card, CardContent,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow, IconButton,
} from '@mui/material'
import { Edit as EditIcon, ArrowBack, PlayArrow, Refresh, Delete } from '@mui/icons-material'
import api from '../api/client'
import { useTaskStore } from '../store/tasks'
import { useNotificationStore } from '../store/notifications'
import ConfigPreviewDialog from '../components/ConfigPreviewDialog'

export default function RouterDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const activeTasks = useTaskStore((s) => s.activeTasks)
  const subscribe = useTaskStore((s) => s.subscribe)
  const routerId = parseInt(id || '0', 10)

  const [editOpen, setEditOpen] = useState(false)
  const [editForm, setEditForm] = useState({ name: '', hostname: '' })
  const [previewOpen, setPreviewOpen] = useState(false)
  const [stalePreview, setStalePreview] = useState<string | null>(null)
  const [staleDlgOpen, setStaleDlgOpen] = useState(false)

  const { data: router, isLoading, isError, error } = useQuery({
    queryKey: ['router', routerId],
    queryFn: () => api.get(`/routers/${routerId}/status`).then((r) => r.data),
    enabled: routerId > 0,
  })

  const { data: scan } = useQuery({
    queryKey: ['router-scan', routerId],
    queryFn: () => api.get(`/routers/${routerId}/status`).then(async (r) => {
      try {
        const s = await api.get(`/routers/${routerId}/stale-preview`).then((res) => res.data)
        return s
      } catch {
        return null
      }
    }),
    enabled: routerId > 0,
  })

  const updateMutation = useMutation({
    mutationFn: () => api.put(`/routers/${routerId}`, editForm),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['router', routerId] })
      queryClient.invalidateQueries({ queryKey: ['routers'] })
      setEditOpen(false)
      enqueue('Router updated', 'success')
    },
    onError: (err: any) => enqueue(err?.response?.data?.detail || 'Update failed', 'error'),
  })

  const forceUpdate = useMutation({
    mutationFn: () => api.post(`/routers/${routerId}/force-update`),
    onSuccess: (res: any) => {
      subscribe(res.data.task_id, 'force_update')
      enqueue('Force update started', 'info')
    },
    onError: (err: any) => enqueue(err?.response?.data?.detail || 'Force update failed', 'error'),
  })

  const scanMutation = useMutation({
    mutationFn: () => api.post(`/routers/${routerId}/scan`),
    onSuccess: (res: any) => {
      subscribe(res.data.task_id, 'router_scan')
      enqueue('Router scan started', 'info')
    },
    onError: (err: any) => enqueue(err?.response?.data?.detail || 'Scan failed', 'error'),
  })

  function openStalePreview() {
    api.get(`/routers/${routerId}/stale-preview`).then((res) => {
      const data = res.data
      if (!data.preview) {
        enqueue('No stale prefix lists to remove', 'info')
        return
      }
      setStalePreview(data.preview)
      setStaleDlgOpen(true)
    }).catch((err) => {
      enqueue(err?.response?.data?.detail || 'Failed to load preview', 'error')
    })
  }

  const removeStaleMutation = useMutation({
    mutationFn: () => api.post(`/routers/${routerId}/remove-stale`),
    onSuccess: (res: any) => {
      subscribe(res.data.task_id, 'remove_stale')
      setStaleDlgOpen(false)
      enqueue('Stale removal started', 'info')
    },
    onError: (err: any) => enqueue(err?.response?.data?.detail || 'Failed', 'error'),
  })

  if (isLoading) {
    return <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}><CircularProgress /></Box>
  }

  if (isError || !router) {
    return <Alert severity="error" sx={{ m: 2 }}>Router not found: {(error as any)?.response?.data?.detail || 'Unknown error'}</Alert>
  }

  const hasRunningOps = Object.values(activeTasks).some(
    (t) => (t.type === 'force_update' || t.type === 'router_scan' || t.type === 'remove_stale') && t.status !== 'succeeded' && t.status !== 'failed'
  )

  return (
    <>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
        <IconButton onClick={() => navigate('/routers')}><ArrowBack /></IconButton>
        <Typography variant="h5" sx={{ flexGrow: 1 }}>Router: {router.name}</Typography>
        <Button variant="outlined" startIcon={<EditIcon />} onClick={() => { setEditForm({ name: router.name, hostname: router.hostname }); setEditOpen(true) }}>
          Edit
        </Button>
      </Box>

      <Paper sx={{ p: 3, mb: 2 }}>
        <Grid container spacing={2}>
          <Grid item xs={6}><Typography variant="body2" color="text.secondary">Hostname</Typography><Typography>{router.hostname}</Typography></Grid>
          <Grid item xs={6}><Typography variant="body2" color="text.secondary">Platform</Typography><Chip label={router.platform} size="small" /></Grid>
          <Grid item xs={6}><Typography variant="body2" color="text.secondary">Port</Typography><Typography>{router.port}</Typography></Grid>
          <Grid item xs={6}><Typography variant="body2" color="text.secondary">Dry Run</Typography><Chip label={router.dry_run ? 'Enabled' : 'Disabled'} color={router.dry_run ? 'warning' : 'default'} /></Grid>
          <Grid item xs={6}><Typography variant="body2" color="text.secondary">Last Push</Typography><Typography>{router.last_push_at ? new Date(router.last_push_at).toLocaleString() : 'Never'}</Typography></Grid>
          <Grid item xs={6}><Typography variant="body2" color="text.secondary">Last Result</Typography>
            {router.last_push_result ? <Chip label={router.last_push_result} color={router.last_push_result === 'success' ? 'success' : 'error'} size="small" /> : '-'}
          </Grid>
        </Grid>
      </Paper>

      <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Typography variant="h4">{scan?.stale_count !== undefined ? (scan?.managed_count ?? '?') : '?'}</Typography>
            <Typography variant="body2" color="text.secondary">Managed Prefix Lists</Typography>
          </CardContent>
        </Card>
        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Typography variant="h4" color={scan?.stale_count > 0 ? 'error.main' : 'text.primary'}>
              {scan?.stale_count !== undefined ? scan.stale_count : '?'}
            </Typography>
            <Typography variant="body2" color="text.secondary">Stale Prefix Lists</Typography>
          </CardContent>
        </Card>
        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Typography variant="body2" color="text.secondary">Last scanned</Typography>
            <Typography variant="body2">{scan?.scanned_at ? new Date(scan.scanned_at).toLocaleString() : 'Never'}</Typography>
            {scan?.error_message && <Alert severity="error" sx={{ mt: 1 }}>{scan.error_message}</Alert>}
          </CardContent>
        </Card>
      </Box>

      <Box sx={{ display: 'flex', gap: 1, mb: 2, flexWrap: 'wrap' }}>
        <Button variant="contained" startIcon={<Refresh />} onClick={() => scanMutation.mutate()} disabled={hasRunningOps || scanMutation.isPending}>
          {scanMutation.isPending ? 'Scanning...' : 'Scan Device'}
        </Button>
        <Button variant="outlined" startIcon={<Delete />} onClick={openStalePreview} disabled={hasRunningOps || router.dry_run}>
          Remove Stale
        </Button>
        {router.dry_run ? (
          <Button variant="outlined" startIcon={<PlayArrow />} onClick={() => setPreviewOpen(true)}>
            Preview Config
          </Button>
        ) : (
          <Button variant="contained" color="primary" startIcon={<PlayArrow />} onClick={() => forceUpdate.mutate()} disabled={hasRunningOps || forceUpdate.isPending}>
            Force Push
          </Button>
        )}
      </Box>

      <Dialog open={editOpen} onClose={() => setEditOpen(false)}>
        <DialogTitle>Edit Router</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="Name" margin="dense" value={editForm.name}
            onChange={(e) => setEditForm({ ...editForm, name: e.target.value })} />
          <TextField fullWidth label="Hostname" margin="dense" value={editForm.hostname}
            onChange={(e) => setEditForm({ ...editForm, hostname: e.target.value })} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => updateMutation.mutate()} disabled={updateMutation.isPending}>Save</Button>
        </DialogActions>
      </Dialog>

      <ConfigPreviewDialog
        open={previewOpen}
        routerId={routerId}
        routerName={router.name || ''}
        onClose={() => setPreviewOpen(false)}
      />

      <Dialog open={staleDlgOpen} onClose={() => setStaleDlgOpen(false)} maxWidth="lg" fullWidth>
        <DialogTitle>Remove Stale Prefix Lists — {router.name}</DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            The following commands will be sent to the router:
          </Typography>
          <Paper variant="outlined" sx={{ p: 2, bgcolor: 'grey.900', color: 'green', fontFamily: 'monospace', whiteSpace: 'pre-wrap', maxHeight: 400, overflow: 'auto' }}>
            {stalePreview || '(none)'}
          </Paper>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setStaleDlgOpen(false)}>Cancel</Button>
          <Button variant="contained" color="error" onClick={() => removeStaleMutation.mutate()} disabled={removeStaleMutation.isPending}>
            Confirm & Remove
          </Button>
        </DialogActions>
      </Dialog>
    </>
  )
}