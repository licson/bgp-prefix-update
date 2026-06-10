import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useRef } from 'react'
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, TextField, DialogActions,
  Paper, Typography, IconButton, CircularProgress, Alert, TablePagination,
  FormControl, InputLabel, Select, MenuItem,
} from '@mui/material'
import { Delete, Add } from '@mui/icons-material'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'

export default function VaultManagement() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ router_id: 0, username: '', password: '' })
  const [page, setPage] = useState(0)
  const [rowsPerPage, setRowsPerPage] = useState(25)
  const [routerPage, setRouterPage] = useState(0)
  const tableRef = useRef<HTMLDivElement>(null)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['vault', { limit: rowsPerPage, offset: page * rowsPerPage }],
    queryFn: () => {
      const params = new URLSearchParams()
      params.append('limit', String(rowsPerPage))
      params.append('offset', String(page * rowsPerPage))
      return api.get(`/vault?${params.toString()}`).then((r) => r.data)
    },
  })
  const vault = data?.items ?? []
  const vaultTotal = data?.total ?? 0

  const { data: routersData = { items: [] } } = useQuery({
    queryKey: ['routers-for-vault'],
    queryFn: () => api.get('/routers?limit=1000&offset=0').then((r) => r.data),
  })
  const routers = routersData.items ?? []

  const availableRouters = routers.filter((r: any) => !vault.some((v: any) => v.router_id === r.id))

  const createMutation = useMutation({
    mutationFn: () => api.post('/vault', form),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vault'] })
      setOpen(false)
      enqueue('Vault entry created', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to create vault entry', 'error')
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.delete(`/vault/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vault'] })
      enqueue('Vault entry deleted', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to delete vault entry', 'error')
    },
  })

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
        Failed to load vault: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <>
      <Typography variant="h5" gutterBottom>Vault Credentials</Typography>
      <Button variant="contained" startIcon={<Add />} sx={{ mb: 2 }} onClick={() => setOpen(true)}>
        Add Credentials
      </Button>
      <TableContainer component={Paper} ref={tableRef}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Router</TableCell>
              <TableCell>Username</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {vault.map((v: any) => (
              <TableRow key={v.id}>
                <TableCell>{v.router_name || v.router_id}</TableCell>
                <TableCell>{v.username}</TableCell>
                <TableCell>
                  <IconButton color="error" onClick={() => deleteMutation.mutate(v.id)} disabled={deleteMutation.isPending}>
                    <Delete />
                  </IconButton>
                </TableCell>
              </TableRow>
            ))}
            {vault.length === 0 && (
              <TableRow>
                <TableCell colSpan={3} align="center">No vault entries found</TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
        <TablePagination
          component="div"
          count={vaultTotal}
          page={page}
          onPageChange={handleChangePage}
          rowsPerPage={rowsPerPage}
          onRowsPerPageChange={handleChangeRowsPerPage}
          rowsPerPageOptions={[10, 25, 50, 100]}
        />
      </TableContainer>

      <Dialog open={open} onClose={() => setOpen(false)}>
        <DialogTitle>Add Vault Credentials</DialogTitle>
        <DialogContent>
          <FormControl fullWidth margin="dense">
            <InputLabel id="router-select-label">Router</InputLabel>
            <Select
              labelId="router-select-label"
              value={form.router_id || ''}
              label="Router"
              onChange={(e) => setForm({ ...form, router_id: parseInt(e.target.value as string) || 0 })}
            >
              {availableRouters.map((r: any) => (
                <MenuItem key={r.id} value={r.id}>
                  {r.name} ({r.hostname})
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          <TextField fullWidth label="Username" margin="dense"
            onChange={(e) => setForm({ ...form, username: e.target.value })} />
          <TextField fullWidth label="Password" type="password" margin="dense"
            onChange={(e) => setForm({ ...form, password: e.target.value })} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => createMutation.mutate()} disabled={createMutation.isPending}>
            Add
          </Button>
        </DialogActions>
      </Dialog>
    </>
  )
}