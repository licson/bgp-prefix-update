import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, TextField, DialogActions,
  Paper, Typography, Chip, IconButton, CircularProgress, Alert
} from '@mui/material'
import { Delete, Add } from '@mui/icons-material'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'

export default function ASNManagement() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ asn: 0, as_set: '', irr_sources: '', max_prefix_length_v4: 24, max_prefix_length_v6: 48 })

  const { data: asns = [], isLoading, isError, error } = useQuery({
    queryKey: ['asns'],
    queryFn: () => api.get('/asns').then((r) => r.data),
  })

  const createMutation = useMutation({
    mutationFn: () => api.post('/asns', form),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['asns'] })
      setOpen(false)
      enqueue('ASN created successfully', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to create ASN', 'error')
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.delete(`/asns/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['asns'] })
      enqueue('ASN deleted successfully', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to delete ASN', 'error')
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
        Failed to load ASNs: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <>
      <Typography variant="h5" gutterBottom>ASN Management</Typography>
      <Button variant="contained" startIcon={<Add />} sx={{ mb: 2 }} onClick={() => setOpen(true)}>
        Add ASN
      </Button>
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>ASN</TableCell>
              <TableCell>AS-SET</TableCell>
              <TableCell>Sources</TableCell>
              <TableCell>Max V4</TableCell>
              <TableCell>Max V6</TableCell>
              <TableCell>Enabled</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {asns.map((a: any) => (
              <TableRow
                key={a.id}
                onClick={() => navigate(`/asns/${a.id}`)}
                sx={{ cursor: 'pointer', '&:hover': { backgroundColor: 'action.hover' } }}
              >
                <TableCell>AS{a.asn}</TableCell>
                <TableCell>{a.as_set}</TableCell>
                <TableCell>{a.irr_sources || 'all'}</TableCell>
                <TableCell>/{a.max_prefix_length_v4}</TableCell>
                <TableCell>/{a.max_prefix_length_v6}</TableCell>
                <TableCell><Chip label={a.enabled ? 'Yes' : 'No'} color={a.enabled ? 'success' : 'default'} /></TableCell>
                <TableCell>
                  <IconButton color="error" onClick={() => deleteMutation.mutate(a.id)} disabled={deleteMutation.isPending}>
                    <Delete />
                  </IconButton>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={open} onClose={() => setOpen(false)}>
        <DialogTitle>Add ASN</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="ASN" type="number" margin="dense"
            onChange={(e) => setForm({ ...form, asn: parseInt(e.target.value) || 0 })} />
          <TextField fullWidth label="AS-SET" margin="dense"
            onChange={(e) => setForm({ ...form, as_set: e.target.value })} />
          <TextField fullWidth label="IRR Sources (comma-separated, e.g. RIPE,RADB)" margin="dense"
            onChange={(e) => setForm({ ...form, irr_sources: e.target.value })} />
          <TextField fullWidth label="Max Prefix Length V4" type="number" margin="dense" defaultValue={24}
            onChange={(e) => setForm({ ...form, max_prefix_length_v4: parseInt(e.target.value) || 24 })} />
          <TextField fullWidth label="Max Prefix Length V6" type="number" margin="dense" defaultValue={48}
            onChange={(e) => setForm({ ...form, max_prefix_length_v6: parseInt(e.target.value) || 48 })} />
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
