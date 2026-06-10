import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, TextField, DialogActions,
  Paper, Typography, Chip, IconButton, CircularProgress, Alert,
  Autocomplete, TablePagination,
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
  const [irrSources, setIrrSources] = useState<string[]>([])
  const [page, setPage] = useState(0)
  const [rowsPerPage, setRowsPerPage] = useState(25)
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search)
      setPage(0)
    }, 300)
    return () => clearTimeout(timer)
  }, [search])

  const KNOWN_IRR_DBS = ['AfriNIC', 'ALTDB', 'APNIC', 'ARIN', 'NTTCOM', 'LACNIC', 'RADB', 'RIPE']

  function resetForm() {
    setForm({ asn: 0, as_set: '', irr_sources: '', max_prefix_length_v4: 24, max_prefix_length_v6: 48 })
    setIrrSources([])
  }

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['asns', { limit: rowsPerPage, offset: page * rowsPerPage, search: debouncedSearch }],
    queryFn: () => {
      const params = new URLSearchParams()
      params.append('limit', String(rowsPerPage))
      params.append('offset', String(page * rowsPerPage))
      if (debouncedSearch) params.append('search', debouncedSearch)
      return api.get(`/asns?${params.toString()}`).then((r) => r.data)
    },
  })
  const asns = data?.items ?? []
  const total = data?.total ?? 0

  const createMutation = useMutation({
    mutationFn: () => api.post('/asns', {
      ...form,
      irr_sources: irrSources.length > 0 ? irrSources.join(',') : null,
    }),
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

  const handleChangePage = (_: unknown, newPage: number) => {
    setPage(newPage)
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
        Failed to load ASNs: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <>
      <Typography variant="h5" gutterBottom>ASN Management</Typography>
      <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', marginBottom: '1rem' }}>
        <Button variant="contained" startIcon={<Add />} onClick={() => { resetForm(); setOpen(true) }}>
          Add ASN
        </Button>
        <TextField
          size="small"
          placeholder="Search ASN or AS-SET..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          sx={{ minWidth: 250 }}
        />
      </div>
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
                  <IconButton color="error" onClick={(e) => { e.stopPropagation(); deleteMutation.mutate(a.id) }} disabled={deleteMutation.isPending}>
                    <Delete />
                  </IconButton>
                </TableCell>
              </TableRow>
            ))}
            {asns.length === 0 && (
              <TableRow>
                <TableCell colSpan={7} align="center">No ASNs found</TableCell>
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

      <Dialog open={open} onClose={() => { setOpen(false); resetForm() }}>
        <DialogTitle>Add ASN</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="ASN" type="number" margin="dense"
            onChange={(e) => setForm({ ...form, asn: parseInt(e.target.value) || 0 })} />
          <TextField fullWidth label="AS-SET" margin="dense"
            onChange={(e) => setForm({ ...form, as_set: e.target.value })} />
          <Autocomplete
            multiple
            options={KNOWN_IRR_DBS}
            value={irrSources}
            onChange={(_e, newValue) => setIrrSources(newValue)}
            renderTags={(value, getTagProps) =>
              value.map((option, index) => (
                <Chip variant="outlined" label={option} {...getTagProps({ index })} key={option} />
              ))
            }
            renderInput={(params) => (
              <TextField
                {...params}
                label="IRR Sources"
                margin="dense"
                helperText="Leave empty to query all IRR databases"
              />
            )}
          />
          <TextField fullWidth label="Max Prefix Length V4" type="number" margin="dense" defaultValue={24}
            onChange={(e) => setForm({ ...form, max_prefix_length_v4: parseInt(e.target.value) || 24 })} />
          <TextField fullWidth label="Max Prefix Length V6" type="number" margin="dense" defaultValue={48}
            onChange={(e) => setForm({ ...form, max_prefix_length_v6: parseInt(e.target.value) || 48 })} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => { setOpen(false); resetForm() }}>Cancel</Button>
          <Button variant="contained" onClick={() => createMutation.mutate()} disabled={createMutation.isPending}>
            Add
          </Button>
        </DialogActions>
      </Dialog>
    </>
  )
}