import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, TextField, DialogActions,
  Paper, Typography, Chip, IconButton, CircularProgress, Alert, LinearProgress, TablePagination,
  Select, MenuItem, FormControl, InputLabel
} from '@mui/material'
import { Delete, Add, PlayArrow, ToggleOn, ToggleOff, Visibility } from '@mui/icons-material'
import { formatDate } from '../lib/formatDate'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'
import { useTaskStore } from '../store/tasks'
import ConfigPreviewDialog from '../components/ConfigPreviewDialog'

export default function RouterManagement() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const activeTasks = useTaskStore((s) => s.activeTasks)
  const subscribe = useTaskStore((s) => s.subscribe)
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ name: '', hostname: '', platform: 'iosxr', port: 22, dry_run: true })
  const [previewRouter, setPreviewRouter] = useState<{ id: number; name: string } | null>(null)
  const [page, setPage] = useState(0)
  const [rowsPerPage, setRowsPerPage] = useState(25)
  const tableRef = useRef<HTMLDivElement>(null)

  const hasRunningForceUpdate = Object.values(activeTasks).some(
    (t) => t.type === 'force_update' && t.status !== 'succeeded' && t.status !== 'failed'
  )

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['routers', { limit: rowsPerPage, offset: page * rowsPerPage }],
    queryFn: () => {
      const params = new URLSearchParams()
      params.append('limit', String(rowsPerPage))
      params.append('offset', String(page * rowsPerPage))
      return api.get(`/routers?${params.toString()}`).then((r) => r.data)
    },
  })
  const routers = data?.items ?? []
  const total = data?.total ?? 0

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
      subscribe(taskId, 'force_update')
      enqueue(`Force update started for router ${routerId}`, 'info')
      queryClient.invalidateQueries({ queryKey: ['routers'] })
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Force update failed', 'error')
    },
  })

  const forceUpdateTask = Object.values(activeTasks).find((t) => t.type === 'force_update')

  const handleChangePage = (_: unknown, newPage: number) => {
    setPage(newPage)
    setTimeout(() => tableRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 0)
  }

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10))
    setPage(0)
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
        Failed to load routers: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <>
      <Typography variant="pageTitle" gutterBottom>Router Management</Typography>
      <Button variant="contained" startIcon={<Add />} sx={{ mb: 2 }} onClick={() => setOpen(true)}>
        Add Router
      </Button>

      {forceUpdateTask && (
        <Paper sx={{ p: 2, mb: 2 }}>
          <Typography variant="subtitle1">Force Update Running</Typography>
          <LinearProgress variant="determinate" value={forceUpdateTask.progress} sx={{ my: 1 }} />
          <Typography variant="body2" color="text.secondary">
            {forceUpdateTask.message || 'Processing...'} ({forceUpdateTask.progress}%)
          </Typography>
        </Paper>
      )}

      <TableContainer component={Paper} ref={tableRef}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Hostname</TableCell>
              <TableCell>Platform</TableCell>
              <TableCell>Groups</TableCell>
              <TableCell>Dry Run</TableCell>
              <TableCell>Last Push</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {routers.map((r: any) => (
              <TableRow
                key={r.id}
                onClick={() => navigate(`/routers/${r.id}`)}
                sx={{ cursor: 'pointer', '&:hover': { backgroundColor: 'action.hover' } }}
              >
                <TableCell>{r.name}</TableCell>
                <TableCell>{r.hostname}</TableCell>
                <TableCell>{r.platform}</TableCell>
                <TableCell>{r.groups || '-'}</TableCell>
                <TableCell>
                  <IconButton onClick={(e) => { e.stopPropagation(); toggleDryRun.mutate({ id: r.id, dry_run: !r.dry_run }) }}>
                    {r.dry_run ? <ToggleOn color="primary" /> : <ToggleOff />}
                  </IconButton>
                </TableCell>
                <TableCell>
                  {formatDate(r.last_push_at, 'Never')}
                  {r.last_push_result && (
                    <Chip label={r.last_push_result} size="small" sx={{ ml: 1 }}
                      color={r.last_push_result === 'success' ? 'success' : 'error'} />
                  )}
                </TableCell>
                <TableCell onClick={(e) => e.stopPropagation()}>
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
                      disabled={hasRunningForceUpdate || forceUpdate.isPending}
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
            {routers.length === 0 && (
              <TableRow>
                <TableCell colSpan={7} align="center">No routers found</TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
        <TablePagination
          component="div"
          count={total}
          page={page}
          onPageChange={handleChangePage}
          rowsPerPage={rowsPerPage}
          onRowsPerPageChange={handleChangeRowsPerPage}
          rowsPerPageOptions={[10, 25, 50, 100]}
        />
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