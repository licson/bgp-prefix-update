import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Paper, Typography, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, Chip, CircularProgress, Alert, Button,
  Box, TablePagination, Grid, TextField, Switch, LinearProgress,
  IconButton,
} from '@mui/material'
import { ArrowBack, Edit, Cancel, Save } from '@mui/icons-material'
import api from '../api/client'
import { useAuthStore } from '../store/auth'
import { useTaskStore } from '../store/tasks'
import { useNotificationStore } from '../store/notifications'

export default function ASNDetail() {
  const { asnId } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const userRole = useAuthStore((s) => s.role)
  const isOperator = userRole === 'operator' || userRole === 'admin'
  const enqueue = useNotificationStore((s) => s.enqueue)
  const activeTasks = useTaskStore((s) => s.activeTasks)
  const subscribe = useTaskStore((s) => s.subscribe)

  const [prefixPage, setPrefixPage] = useState(0)
  const [prefixRowsPerPage, setPrefixRowsPerPage] = useState(50)
  const [historyPage, setHistoryPage] = useState(0)
  const [historyRowsPerPage, setHistoryRowsPerPage] = useState(25)
  const prefixTableRef = useRef<HTMLDivElement>(null)
  const historyTableRef = useRef<HTMLDivElement>(null)
  const [editing, setEditing] = useState(false)
  const [editForm, setEditForm] = useState<any>({})

  const {
    data: asn,
    isLoading: asnLoading,
    isError: asnError,
    error: asnErr,
  } = useQuery({
    queryKey: ['asn', asnId],
    queryFn: () => api.get(`/asns/${asnId}`).then((r) => r.data),
    enabled: !!asnId,
  })

  const {
    data: status,
    isLoading: statusLoading,
    isError: statusError,
    error: statusErr,
  } = useQuery({
    queryKey: ['asn-status', asnId],
    queryFn: () => api.get(`/asns/${asnId}/status`).then((r) => r.data),
    enabled: !!asnId,
  })

  const {
    data: prefixesData,
    isLoading: prefixesLoading,
    isError: prefixesError,
    error: prefixesErr,
  } = useQuery({
    queryKey: ['asn-prefixes', asnId, prefixPage, prefixRowsPerPage],
    queryFn: () =>
      api
        .get(`/asns/${asnId}/prefixes?limit=${prefixRowsPerPage}&offset=${prefixPage * prefixRowsPerPage}`)
        .then((r) => r.data),
    enabled: !!asnId,
  })

  const {
    data: historyData,
    isLoading: historyLoading,
    isError: historyError,
    error: historyErr,
  } = useQuery({
    queryKey: ['asn-history', asnId, historyPage, historyRowsPerPage],
    queryFn: () =>
      api
        .get(`/asns/${asnId}/history?limit=${historyRowsPerPage}&offset=${historyPage * historyRowsPerPage}`)
        .then((r) => r.data),
    enabled: !!asnId,
  })

  const updateMutation = useMutation({
    mutationFn: (data: any) => api.put(`/asns/${asnId}`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['asn', asnId] })
      setEditing(false)
      enqueue('ASN configuration updated', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to update ASN', 'error')
    },
  })

  const fetchMutation = useMutation({
    mutationFn: () => api.post(`/asns/${asnId}/fetch`),
    onSuccess: (response: any) => {
      subscribe(response.data.task_id, 'fetch_single')
      enqueue('Per-ASN fetch started', 'info')
      queryClient.invalidateQueries({ queryKey: ['asn-status', asnId] })
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Fetch failed to start', 'error')
    },
  })

  const pushMutation = useMutation({
    mutationFn: () => api.post(`/asns/${asnId}/push`),
    onSuccess: (response: any) => {
      subscribe(response.data.task_id, 'push_single')
      enqueue('Per-ASN push started', 'info')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Push failed to start', 'error')
    },
  })

  const hasRunningFetch = Object.values(activeTasks).some(
    (t) => t.type === 'fetch_single' && t.status !== 'succeeded' && t.status !== 'failed'
  )
  const hasRunningPush = Object.values(activeTasks).some(
    (t) => t.type === 'push_single' && t.status !== 'succeeded' && t.status !== 'failed'
  )
  const fetchTask = Object.values(activeTasks).find((t) => t.type === 'fetch_single')
  const pushTask = Object.values(activeTasks).find((t) => t.type === 'push_single')

  if (asnLoading || statusLoading || prefixesLoading || historyLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', padding: '2rem' }}>
        <CircularProgress />
      </div>
    )
  }

  const error = asnErr || statusErr || prefixesErr || historyErr
  if (asnError || statusError || prefixesError || historyError) {
    return (
      <Alert severity="error" sx={{ m: 2 }}>
        Failed to load ASN details: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  const prefixes = prefixesData?.items || []
  const prefixTotal = prefixesData?.total || 0
  const history = historyData?.items || []
  const historyTotal = historyData?.total || 0

  const rpkiColors: Record<string, 'success' | 'error' | 'warning' | 'default'> = {
    Valid: 'success',
    Invalid: 'error',
    NotFound: 'warning',
  }

  const startEditing = () => {
    setEditForm({
      as_set: asn?.as_set || '',
      irr_sources: asn?.irr_sources || '',
      max_prefix_length_v4: asn?.max_prefix_length_v4 ?? 24,
      max_prefix_length_v6: asn?.max_prefix_length_v6 ?? 48,
      naming_format_v4: asn?.naming_format_v4 || 'AS%d-PO',
      naming_format_v6: asn?.naming_format_v6 || 'AS%d-PO-v6',
      enabled: asn?.enabled ?? true,
    })
    setEditing(true)
  }

  const cancelEditing = () => {
    setEditing(false)
  }

  const saveEditing = () => {
    const payload: Record<string, any> = {}
    const fields = ['as_set', 'irr_sources', 'max_prefix_length_v4', 'max_prefix_length_v6', 'naming_format_v4', 'naming_format_v6', 'enabled']
    for (const f of fields) {
      if (editForm[f] !== (asn as any)?.[f]) {
        payload[f] = editForm[f]
      }
    }
    if (Object.keys(payload).length === 0) {
      setEditing(false)
      return
    }
    updateMutation.mutate(payload)
  }

  return (
    <div>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
        <Button startIcon={<ArrowBack />} onClick={() => navigate('/asns')}>
          Back to ASNs
        </Button>
        <Typography variant="h5">AS{asn?.asn} — Detail</Typography>
        {isOperator && (
          <Box sx={{ marginLeft: 'auto', display: 'flex', gap: 1 }}>
            <Button variant="contained" color="primary" size="small"
              onClick={() => fetchMutation.mutate()}
              disabled={hasRunningFetch || fetchMutation.isPending}>
              {hasRunningFetch ? 'Fetch Running...' : 'Fetch Now'}
            </Button>
            <Button variant="contained" color="secondary" size="small"
              onClick={() => pushMutation.mutate()}
              disabled={hasRunningPush || pushMutation.isPending}>
              {hasRunningPush ? 'Push Running...' : 'Push Now'}
            </Button>
          </Box>
        )}
      </Box>

      {/* Overview Card */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
          <Typography variant="h6">Overview</Typography>
          {isOperator && !editing && (
            <Button size="small" startIcon={<Edit />} onClick={startEditing}>Edit</Button>
          )}
        </Box>
        <Grid container>
          <Grid size={{ xs: 12, md: 6 }} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>AS-SET</Typography>
            {editing ? (
              <TextField size="small" fullWidth value={editForm.as_set}
                onChange={(e) => setEditForm({ ...editForm, as_set: e.target.value })} />
            ) : (
              <Typography variant="body1">{asn?.as_set || '—'}</Typography>
            )}
          </Grid>
          <Grid size={{ xs: 12, md: 6 }} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>IRR Sources</Typography>
            {editing ? (
              <TextField size="small" fullWidth value={editForm.irr_sources}
                onChange={(e) => setEditForm({ ...editForm, irr_sources: e.target.value })}
                helperText="Comma-separated (e.g. RADB,RIPE)" />
            ) : (
              <Typography variant="body1">{asn?.irr_sources || 'all'}</Typography>
            )}
          </Grid>
          <Grid size={{ xs: 12, md: 6 }} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Max Prefix Length V4</Typography>
            {editing ? (
              <TextField size="small" type="number" value={editForm.max_prefix_length_v4}
                slotProps={{ htmlInput: { min: 1, max: 32 } }}
                onChange={(e) => setEditForm({ ...editForm, max_prefix_length_v4: parseInt(e.target.value) || 24 })} />
            ) : (
              <Typography variant="body1">/{asn?.max_prefix_length_v4}</Typography>
            )}
          </Grid>
          <Grid size={{ xs: 12, md: 6 }} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Max Prefix Length V6</Typography>
            {editing ? (
              <TextField size="small" type="number" value={editForm.max_prefix_length_v6}
                slotProps={{ htmlInput: { min: 1, max: 128 } }}
                onChange={(e) => setEditForm({ ...editForm, max_prefix_length_v6: parseInt(e.target.value) || 48 })} />
            ) : (
              <Typography variant="body1">/{asn?.max_prefix_length_v6}</Typography>
            )}
          </Grid>
          <Grid size={{ xs: 12, md: 6 }} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Naming Format V4</Typography>
            {editing ? (
              <TextField size="small" fullWidth value={editForm.naming_format_v4}
                onChange={(e) => setEditForm({ ...editForm, naming_format_v4: e.target.value })} />
            ) : (
              <Typography variant="body1">{asn?.naming_format_v4}</Typography>
            )}
          </Grid>
          <Grid size={{ xs: 12, md: 6 }} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Naming Format V6</Typography>
            {editing ? (
              <TextField size="small" fullWidth value={editForm.naming_format_v6}
                onChange={(e) => setEditForm({ ...editForm, naming_format_v6: e.target.value })} />
            ) : (
              <Typography variant="body1">{asn?.naming_format_v6}</Typography>
            )}
          </Grid>
          <Grid size={{ xs: 12, md: 6 }} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Enabled</Typography>
            {editing ? (
              <Switch checked={editForm.enabled}
                onChange={(e) => setEditForm({ ...editForm, enabled: e.target.checked })} />
            ) : (
              <Chip label={asn?.enabled ? 'Yes' : 'No'} color={asn?.enabled ? 'success' : 'default'} size="small" />
            )}
          </Grid>
        </Grid>
        {editing && (
          <Box sx={{ display: 'flex', gap: 1, mt: 2, justifyContent: 'flex-end' }}>
            <Button variant="outlined" startIcon={<Cancel />} onClick={cancelEditing}
              disabled={updateMutation.isPending}>Cancel</Button>
            <Button variant="contained" startIcon={<Save />} onClick={saveEditing}
              disabled={updateMutation.isPending}>Save</Button>
          </Box>
        )}
      </Paper>

      {/* Status Summary */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h6" gutterBottom>Prefix Update Status</Typography>

        {fetchTask && (
          <Paper sx={{ p: 1, mb: 2, bgcolor: 'action.hover' }}>
            <Typography variant="subtitle2">Fetch In Progress</Typography>
            <LinearProgress variant="determinate" value={fetchTask.progress} sx={{ my: 1 }} />
            <Typography variant="body2" color="text.secondary">
              {fetchTask.message || 'Processing...'} ({fetchTask.progress}%)
            </Typography>
          </Paper>
        )}

        {pushTask && (
          <Paper sx={{ p: 1, mb: 2, bgcolor: 'action.hover' }}>
            <Typography variant="subtitle2">Push In Progress</Typography>
            <LinearProgress variant="determinate" value={pushTask.progress} sx={{ my: 1 }} />
            <Typography variant="body2" color="text.secondary">
              {pushTask.message || 'Processing...'} ({pushTask.progress}%)
            </Typography>
          </Paper>
        )}

        <Typography variant="body2" color="text.secondary" gutterBottom>
          Last Updated: {status?.last_updated ? new Date(status.last_updated).toLocaleString() : 'Never'}
        </Typography>
        <Typography variant="body2" color="text.secondary" gutterBottom>
          Total Prefixes: {status?.total_prefixes || 0}
        </Typography>

        <Typography variant="subtitle2" sx={{ mt: 1 }}>RPKI</Typography>
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mb: 1 }}>
          <Chip label={`Valid: ${status?.rpki?.valid || 0}`} color="success" size="small" />
          <Chip label={`Invalid: ${status?.rpki?.invalid || 0}`} color="error" size="small" />
          <Chip label={`Not Found: ${status?.rpki?.not_found || 0}`} color="warning" size="small" />
          <Chip label={`RPKI Only: ${status?.rpki?.rpki_only || 0}`} color="info" size="small" />
        </Box>

        <Typography variant="subtitle2">IRR Sources</Typography>
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
          {status?.irr_sources && Object.entries(status.irr_sources).map(([source, count]) => (
            <Chip key={source} label={`${source}: ${count as number}`} size="small" variant="outlined" />
          ))}
        </Box>
      </Paper>

      

      {/* Prefixes Table */}
      <Paper sx={{ p: 2, mb: 2 }} ref={prefixTableRef}>
        <Typography variant="h6" gutterBottom>Prefixes</Typography>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Prefix</TableCell>
                <TableCell>Origin ASN</TableCell>
                <TableCell>IP Version</TableCell>
                <TableCell>RPKI Status</TableCell>
                <TableCell>IRR Sources</TableCell>
                <TableCell>Last Seen</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {prefixes.map((p: any) => (
                <TableRow key={p.id}>
                  <TableCell>{p.prefix}</TableCell>
                  <TableCell>AS{p.origin_asn}</TableCell>
                  <TableCell>IPv{p.ip_version}</TableCell>
                  <TableCell>
                    {p.rpki_status ? (
                      <Chip label={p.rpki_status} size="small" color={rpkiColors[p.rpki_status] || 'default'} />
                    ) : (
                      '—'
                    )}
                  </TableCell>
                  <TableCell>
                    {p.irr_sources ? p.irr_sources.split(',').filter(Boolean).map((s: string) => (
                      <Chip key={s} label={s} size="small" sx={{ mr: 0.5 }} />
                    )) : '—'}
                  </TableCell>
                  <TableCell>{p.last_seen ? new Date(p.last_seen).toLocaleString() : '—'}</TableCell>
                </TableRow>
              ))}
              {prefixes.length === 0 && (
                <TableRow>
                  <TableCell colSpan={6} align="center">No prefixes found</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <TablePagination
          component="div"
          count={prefixTotal}
          page={prefixPage}
          onPageChange={(_, newPage) => {
            setPrefixPage(newPage)
            setTimeout(() => prefixTableRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 0)
          }}
          rowsPerPage={prefixRowsPerPage}
          onRowsPerPageChange={(e) => {
            setPrefixRowsPerPage(parseInt(e.target.value, 10))
            setPrefixPage(0)
          }}
          rowsPerPageOptions={[10, 25, 50, 100]}
        />
      </Paper>

      {/* History Table */}
      <Paper sx={{ p: 2 }} ref={historyTableRef}>
        <Typography variant="h6" gutterBottom>Recent Changes</Typography>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Action</TableCell>
                <TableCell>Prefix</TableCell>
                <TableCell>Origin ASN</TableCell>
                <TableCell>IP Version</TableCell>
                <TableCell>IRR Sources</TableCell>
                <TableCell>RPKI Status</TableCell>
                <TableCell>Timestamp</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {history.map((h: any) => (
                <TableRow key={h.id}>
                  <TableCell>
                    <Chip
                      label={h.action}
                      size="small"
                      color={h.action === 'added' ? 'success' : h.action === 'removed' ? 'error' : 'warning'}
                    />
                  </TableCell>
                  <TableCell>{h.prefix}</TableCell>
                  <TableCell>AS{h.origin_asn}</TableCell>
                  <TableCell>IPv{h.ip_version}</TableCell>
                  <TableCell>
                    {h.irr_sources ? h.irr_sources.split(',').filter(Boolean).map((s: string) => (
                      <Chip key={s} label={s} size="small" sx={{ mr: 0.5 }} />
                    )) : '—'}
                  </TableCell>
                  <TableCell>
                    {h.rpki_status ? (
                      <Chip label={h.rpki_status} size="small" color={rpkiColors[h.rpki_status] || 'default'} />
                    ) : (
                      '—'
                    )}
                  </TableCell>
                  <TableCell>{h.changed_at ? new Date(h.changed_at).toLocaleString() : '—'}</TableCell>
                </TableRow>
              ))}
              {history.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7} align="center">No history found</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <TablePagination
          component="div"
          count={historyTotal}
          page={historyPage}
          onPageChange={(_, newPage) => {
            setHistoryPage(newPage)
            setTimeout(() => historyTableRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 0)
          }}
          rowsPerPage={historyRowsPerPage}
          onRowsPerPageChange={(e) => {
            setHistoryRowsPerPage(parseInt(e.target.value, 10))
            setHistoryPage(0)
          }}
          rowsPerPageOptions={[10, 25, 50, 100]}
        />
      </Paper>
    </div>
  )
}