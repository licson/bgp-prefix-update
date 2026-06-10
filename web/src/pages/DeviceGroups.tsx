import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, TextField, DialogActions,
  Paper, Typography, Chip, IconButton, CircularProgress, Alert, TablePagination,
} from '@mui/material'
import { Delete, Add, Edit } from '@mui/icons-material'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'

export default function DeviceGroups() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const [open, setOpen] = useState(false)
  const [editGroup, setEditGroup] = useState<any | null>(null)
  const [form, setForm] = useState({ name: '', description: '' })
  const [routerDlgOpen, setRouterDlgOpen] = useState(false)
  const [routerDlgGroup, setRouterDlgGroup] = useState<any | null>(null)
  const [page, setPage] = useState(0)
  const [rowsPerPage, setRowsPerPage] = useState(25)

  function resetForm() {
    setForm({ name: '', description: '' })
    setEditGroup(null)
  }

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['device-groups', { limit: rowsPerPage, offset: page * rowsPerPage }],
    queryFn: () => {
      const params = new URLSearchParams()
      params.append('limit', String(rowsPerPage))
      params.append('offset', String(page * rowsPerPage))
      return api.get(`/device-groups?${params.toString()}`).then((r) => r.data)
    },
  })
  const groups = data?.items ?? []
  const total = data?.total ?? 0

  const { data: allRouters } = useQuery({
    queryKey: ['routers-all'],
    queryFn: () => api.get('/routers?limit=500').then((r) => r.data?.items ?? []),
    enabled: routerDlgOpen,
  })

  const { data: groupDetail } = useQuery({
    queryKey: ['device-group', routerDlgGroup?.id],
    queryFn: () => api.get(`/device-groups/${routerDlgGroup.id}`).then((r) => r.data),
    enabled: routerDlgOpen && !!routerDlgGroup?.id,
  })

  const createMutation = useMutation({
    mutationFn: () => {
      if (editGroup) {
        return api.put(`/device-groups/${editGroup.id}`, form)
      }
      return api.post('/device-groups', form)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['device-groups'] })
      setOpen(false)
      resetForm()
      enqueue(editGroup ? 'Group updated' : 'Group created', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Operation failed', 'error')
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.delete(`/device-groups/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['device-groups'] })
      enqueue('Group deleted', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Delete failed', 'error')
    },
  })

  const addRouterMutation = useMutation({
    mutationFn: ({ groupId, routerId }: { groupId: number; routerId: number }) =>
      api.post(`/device-groups/${groupId}/routers/${routerId}`),
    onSuccess: () => enqueue('Router added to group', 'success'),
    onError: (err: any) => enqueue(err?.response?.data?.detail || 'Failed', 'error'),
  })

  const removeRouterMutation = useMutation({
    mutationFn: ({ groupId, routerId }: { groupId: number; routerId: number }) =>
      api.delete(`/device-groups/${groupId}/routers/${routerId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['device-group', routerDlgGroup?.id] })
      enqueue('Router removed from group', 'success')
    },
    onError: (err: any) => enqueue(err?.response?.data?.detail || 'Failed', 'error'),
  })

  function openEdit(group: any) {
    setEditGroup(group)
    setForm({ name: group.name, description: group.description || '' })
    setOpen(true)
  }

  function openRouterDlg(group: any) {
    setRouterDlgGroup(group)
    setRouterDlgOpen(true)
  }

  const groupRouterIds = new Set((groupDetail?.routers || []).map((r: any) => r.id))
  const availableRouters = (allRouters || []).filter((r: any) => !groupRouterIds.has(r.id))
  const currentRouters = groupDetail?.routers || []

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
        Failed to load groups: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <>
      <Typography variant="h5" gutterBottom>Device Groups</Typography>
      <Button variant="contained" startIcon={<Add />} sx={{ mb: 2 }} onClick={() => { resetForm(); setOpen(true) }}>
        Add Group
      </Button>

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Description</TableCell>
              <TableCell>Routers</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {groups.map((g: any) => (
              <TableRow key={g.id}>
                <TableCell>{g.name}</TableCell>
                <TableCell>{g.description || '-'}</TableCell>
                <TableCell>
                  <Button size="small" onClick={() => openRouterDlg(g)}>
                    {g.router_count ?? 0} router(s)
                  </Button>
                </TableCell>
                <TableCell>
                  <IconButton onClick={() => openEdit(g)}><Edit /></IconButton>
                  <IconButton color="error" onClick={() => deleteMutation.mutate(g.id)}><Delete /></IconButton>
                </TableCell>
              </TableRow>
            ))}
            {groups.length === 0 && (
              <TableRow>
                <TableCell colSpan={4} align="center">No device groups found</TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
        <TablePagination
          component="div" count={total} page={page} onPageChange={(_, p) => setPage(p)}
          rowsPerPage={rowsPerPage} onRowsPerPageChange={(e) => { setRowsPerPage(parseInt(e.target.value, 10)); setPage(0) }}
          rowsPerPageOptions={[10, 25, 50, 100]}
        />
      </TableContainer>

      <Dialog open={open} onClose={() => { setOpen(false); resetForm() }}>
        <DialogTitle>{editGroup ? 'Edit Group' : 'Add Group'}</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="Name" margin="dense" value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <TextField fullWidth label="Description" margin="dense" value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })} multiline rows={2} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => { setOpen(false); resetForm() }}>Cancel</Button>
          <Button variant="contained" onClick={() => createMutation.mutate()} disabled={createMutation.isPending}>
            {editGroup ? 'Save' : 'Add'}
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={routerDlgOpen} onClose={() => { setRouterDlgOpen(false); setRouterDlgGroup(null) }} maxWidth="md" fullWidth>
        <DialogTitle>Manage Routers — {routerDlgGroup?.name}</DialogTitle>
        <DialogContent>
          <Typography variant="subtitle2" sx={{ mt: 2, mb: 1 }}>Routers in this group:</Typography>
          {currentRouters.length === 0 && <Typography variant="body2" color="text.secondary">No routers assigned</Typography>}
          {currentRouters.map((r: any) => (
            <Chip key={r.id} label={`${r.name} (${r.hostname})`} onDelete={() => removeRouterMutation.mutate({ groupId: routerDlgGroup.id, routerId: r.id })} sx={{ m: 0.5 }} />
          ))}
          <Typography variant="subtitle2" sx={{ mt: 3, mb: 1 }}>Available routers:</Typography>
          {availableRouters.length === 0 && <Typography variant="body2" color="text.secondary">All routers already in group</Typography>}
          {availableRouters.map((r: any) => (
            <Chip key={r.id} label={`${r.name} (${r.hostname})`} variant="outlined"
              onClick={() => {
                addRouterMutation.mutate({ groupId: routerDlgGroup.id, routerId: r.id })
                queryClient.invalidateQueries({ queryKey: ['device-group', routerDlgGroup?.id] })
              }}
              sx={{ m: 0.5, cursor: 'pointer' }} />
          ))}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => { setRouterDlgOpen(false); setRouterDlgGroup(null) }}>Close</Button>
        </DialogActions>
      </Dialog>
    </>
  )
}