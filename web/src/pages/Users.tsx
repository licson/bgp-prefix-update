import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, TextField, DialogActions,
  Paper, Typography, IconButton, CircularProgress, Alert
} from '@mui/material'
import { Delete, Add } from '@mui/icons-material'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'

export default function Users() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ username: '', password: '', role: 'viewer' })

  const { data: users = [], isLoading, isError, error } = useQuery({
    queryKey: ['users'],
    queryFn: () => api.get('/auth/users').then((r) => r.data),
  })

  const createMutation = useMutation({
    mutationFn: () => api.post('/auth/users', form),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      setOpen(false)
      enqueue('User created successfully', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to create user', 'error')
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.delete(`/auth/users/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      enqueue('User deleted successfully', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to delete user', 'error')
    },
  })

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
        Failed to load users: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <>
      <Typography variant="h5" gutterBottom>User Management</Typography>
      <Button variant="contained" startIcon={<Add />} sx={{ mb: 2 }} onClick={() => setOpen(true)}>
        Add User
      </Button>
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Username</TableCell>
              <TableCell>Role</TableCell>
              <TableCell>Created</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {users.map((u: any) => (
              <TableRow key={u.id}>
                <TableCell>{u.username}</TableCell>
                <TableCell>{u.role}</TableCell>
                <TableCell>{u.created_at ? new Date(u.created_at).toLocaleString() : '-'}</TableCell>
                <TableCell>
                  <IconButton color="error" onClick={() => deleteMutation.mutate(u.id)} disabled={deleteMutation.isPending}>
                    <Delete />
                  </IconButton>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={open} onClose={() => setOpen(false)}>
        <DialogTitle>Add User</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="Username" margin="dense"
            onChange={(e) => setForm({ ...form, username: e.target.value })} />
          <TextField fullWidth label="Password" type="password" margin="dense"
            onChange={(e) => setForm({ ...form, password: e.target.value })} />
          <TextField fullWidth label="Role" margin="dense" defaultValue="viewer"
            helperText="admin, operator, or viewer"
            onChange={(e) => setForm({ ...form, role: e.target.value })} />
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
