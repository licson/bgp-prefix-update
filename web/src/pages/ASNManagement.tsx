import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, TextField, DialogActions,
  Paper, Typography, Chip, IconButton, CircularProgress, Alert,
  Autocomplete, TablePagination, Switch, FormControlLabel, Box,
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
  const [deployAll, setDeployAll] = useState(true)
  const [targetRouters, setTargetRouters] = useState<number[]>([])
  const [targetGroups, setTargetGroups] = useState<number[]>([])
  const [page, setPage] = useState(0)
  const [rowsPerPage, setRowsPerPage] = useState(25)
  const [search, setSearch] = useState('')
  const tableRef = useRef<HTMLDivElement>(null)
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
    setDeployAll(true)
    setTargetRouters([])
    setTargetGroups([])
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

  const { data: routersList } = useQuery({
    queryKey: ['routers-all'],
    queryFn: () => api.get('/routers?limit=500').then((r) => r.data?.items ?? []),
    enabled: open && !deployAll,
  })

  const { data: groupsList } = useQuery({
    queryKey: ['device-groups-all'],
    queryFn: () => api.get('/device-groups?limit=500').then((r) => r.data?.items ?? []),
    enabled: open && !deployAll,
  })

  const createMutation = useMutation({
    mutationFn: () => api.post('/asns', {
      ...form,
      irr_sources: irrSources.length > 0 ? irrSources.join(',') : null,
    }),
    onSuccess: async (res) => {
      const asnId = res.data.id
      if (!deployAll && (targetRouters.length > 0 || targetGroups.length > 0)) {
        const targets = [
          ...targetRouters.map((rid) => ({ target_type: 'router', target_id: rid })),
          ...targetGroups.map((gid) => ({ target_type: 'group', target_id: gid })),
        ]
        await api.put(`/asns/${asnId}/targets`, { targets })
      }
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
        Failed to load ASNs: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <>
      <Typography variant="pageTitle" gutterBottom>ASN Management</Typography>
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
      <TableContainer component={Paper} ref={tableRef}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>ASN</TableCell>
              <TableCell>AS-SET</TableCell>
              <TableCell>Sources</TableCell>
              <TableCell>Targeting</TableCell>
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
                <TableCell><Chip label={a.has_targets ? 'Custom' : 'All routers'} size="small" color={a.has_targets ? 'info' : 'default'} /></TableCell>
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
                <TableCell colSpan={8} align="center">No ASNs found</TableCell>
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
      <Dialog open={open} onClose={() => { setOpen(false); resetForm() }} maxWidth="sm" fullWidth>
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
            renderValue={(value, getItemProps) =>
              value.map((option, index) => (
                <Chip variant="outlined" label={option} {...getItemProps({ index })} key={option} />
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

          <FormControlLabel
            control={<Switch checked={deployAll} onChange={(e) => setDeployAll(e.target.checked)} />}
            label="Deploy to all routers (default)"
            sx={{ mt: 2 }}
          />

          {!deployAll && (
            <Box sx={{ mt: 1 }}>
              <Typography variant="subtitle2" sx={{ mb: 1 }}>Target Routers</Typography>
              <Autocomplete
                multiple
                options={routersList || []}
                getOptionLabel={(opt: any) => `${opt.name} (${opt.hostname})`}
                value={(routersList || []).filter((r: any) => targetRouters.includes(r.id))}
                onChange={(_e, newVal) => setTargetRouters((newVal || []).map((r: any) => r.id))}
                renderValue={(value, getItemProps) =>
                  value.map((option, index) => (
                    <Chip variant="outlined" label={option.name} {...getItemProps({ index })} key={option.id} />
                  ))
                }
                renderInput={(params) => <TextField {...params} label="Select routers" margin="dense" />}
              />
              <Typography variant="subtitle2" sx={{ mt: 2, mb: 1 }}>Target Groups</Typography>
              <Autocomplete
                multiple
                options={groupsList || []}
                getOptionLabel={(opt: any) => opt.name}
                value={(groupsList || []).filter((g: any) => targetGroups.includes(g.id))}
                onChange={(_e, newVal) => setTargetGroups((newVal || []).map((g: any) => g.id))}
                renderValue={(value, getItemProps) =>
                  value.map((option, index) => (
                    <Chip variant="outlined" label={option.name} {...getItemProps({ index })} key={option.id} />
                  ))
                }
                renderInput={(params) => <TextField {...params} label="Select groups" margin="dense" />}
              />
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => { setOpen(false); resetForm() }}>Cancel</Button>
          <Button variant="contained" onClick={() => createMutation.mutate()} disabled={createMutation.isPending}>
            Add
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}