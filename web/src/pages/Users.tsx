import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, TextField, DialogActions,
  Paper, Typography, IconButton, CircularProgress, Alert,
  Select, MenuItem, FormControl, InputLabel
} from '@mui/material'
import { Delete, Add, Key } from '@mui/icons-material'
import { formatDate } from '../lib/formatDate'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'

export default function Users() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ username: '', password: '', role: 'viewer', full_name: '', email: '' })

  const [editDialogOpen, setEditDialogOpen] = useState(false)
  const [editUser, setEditUser] = useState<any>(null)
  const [editForm, setEditForm] = useState({ full_name: '', email: '', role: 'viewer' })

  const [passwordDialogOpen, setPasswordDialogOpen] = useState(false)
  const [passwordUserId, setPasswordUserId] = useState<number | null>(null)
  const [passwordForm, setPasswordForm] = useState({ password: '', confirm: '' })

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

  const editMutation = useMutation({
    mutationFn: ({ id, ...data }: { id: number; full_name?: string | null; email?: string | null; role?: string }) =>
      api.put(`/auth/users/${id}`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      setEditDialogOpen(false)
      setEditUser(null)
      enqueue('User updated successfully', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to update user', 'error')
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

  const passwordMutation = useMutation({
    mutationFn: ({ id, password }: { id: number; password: string }) =>
      api.put(`/auth/users/${id}/password`, { password }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      setPasswordDialogOpen(false)
      setPasswordForm({ password: '', confirm: '' })
      setPasswordUserId(null)
      enqueue('Password updated successfully', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to update password', 'error')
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
      <Typography variant="pageTitle" gutterBottom>User Management</Typography>
      <Button variant="contained" startIcon={<Add />} sx={{ mb: 2 }} onClick={() => setOpen(true)}>
        Add User
      </Button>
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Username</TableCell>
              <TableCell>Full Name</TableCell>
              <TableCell>Email</TableCell>
              <TableCell>Role</TableCell>
              <TableCell>Created</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {users.map((u: any) => (
              <TableRow key={u.id}>
                <TableCell>{u.username}</TableCell>
                <TableCell>{u.full_name || '-'}</TableCell>
                <TableCell>{u.email || '-'}</TableCell>
                <TableCell>{u.role}</TableCell>
                <TableCell>{formatDate(u.created_at)}</TableCell>
                <TableCell>
                  <IconButton
                    color="primary"
                    onClick={() => { setPasswordUserId(u.id); setPasswordDialogOpen(true) }}
                    disabled={passwordMutation.isPending}
                  >
                    <Key />
                  </IconButton>
                  <IconButton
                    color="secondary"
                    onClick={() => { setEditUser(u); setEditForm({ full_name: u.full_name || '', email: u.email || '', role: u.role }); setEditDialogOpen(true) }}
                    disabled={editMutation.isPending}
                  >
                    <svg width="24" height="24" viewBox="0 0 24 24"><path fill="currentColor" d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a1 1 0 000-1.41l-2.34-2.34a1 1 0 00-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/></svg>
                  </IconButton>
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
          <TextField fullWidth label="Full Name" margin="dense"
            onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          <TextField fullWidth label="Email" type="email" margin="dense"
            onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <FormControl fullWidth margin="dense">
            <InputLabel id="role-label">Role</InputLabel>
            <Select
              labelId="role-label"
              label="Role"
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value })}
            >
              <MenuItem value="admin">Admin</MenuItem>
              <MenuItem value="operator">Operator</MenuItem>
              <MenuItem value="viewer">Viewer</MenuItem>
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => createMutation.mutate()} disabled={createMutation.isPending}>
            Add
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={editDialogOpen} onClose={() => setEditDialogOpen(false)}>
        <DialogTitle>Edit User{editUser ? `: ${editUser.username}` : ''}</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="Full Name" margin="dense" value={editForm.full_name}
            onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })} />
          <TextField fullWidth label="Email" type="email" margin="dense" value={editForm.email}
            onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} />
          <FormControl fullWidth margin="dense">
            <InputLabel id="edit-role-label">Role</InputLabel>
            <Select
              labelId="edit-role-label"
              label="Role"
              value={editForm.role}
              onChange={(e) => setEditForm({ ...editForm, role: e.target.value })}
            >
              <MenuItem value="admin">Admin</MenuItem>
              <MenuItem value="operator">Operator</MenuItem>
              <MenuItem value="viewer">Viewer</MenuItem>
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditDialogOpen(false)}>Cancel</Button>
          <Button
            variant="contained"
            onClick={() => {
              if (editUser) {
                editMutation.mutate({ id: editUser.id, full_name: editForm.full_name || null, email: editForm.email || null, role: editForm.role })
              }
            }}
            disabled={editMutation.isPending}
          >
            Save
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={passwordDialogOpen} onClose={() => setPasswordDialogOpen(false)}>
        <DialogTitle>Change Password</DialogTitle>
        <DialogContent>
          <TextField
            fullWidth
            label="New Password"
            type="password"
            margin="dense"
            value={passwordForm.password}
            onChange={(e) => setPasswordForm({ ...passwordForm, password: e.target.value })}
          />
          <TextField
            fullWidth
            label="Confirm Password"
            type="password"
            margin="dense"
            value={passwordForm.confirm}
            error={passwordForm.confirm !== '' && passwordForm.password !== passwordForm.confirm}
            helperText={
              passwordForm.confirm !== '' && passwordForm.password !== passwordForm.confirm
                ? 'Passwords do not match'
                : ''
            }
            onChange={(e) => setPasswordForm({ ...passwordForm, confirm: e.target.value })}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPasswordDialogOpen(false)}>Cancel</Button>
          <Button
            variant="contained"
            disabled={
              passwordMutation.isPending ||
              !passwordForm.password ||
              passwordForm.password !== passwordForm.confirm
            }
            onClick={() => {
              if (passwordUserId !== null) {
                passwordMutation.mutate({ id: passwordUserId, password: passwordForm.password })
              }
            }}
          >
            Update
          </Button>
        </DialogActions>
      </Dialog>
    </>
  )
}
