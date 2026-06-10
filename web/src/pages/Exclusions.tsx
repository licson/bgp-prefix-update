import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  Paper, Typography, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, Button, TextField, Box, Chip, CircularProgress,
  Alert, LinearProgress, Tabs, Tab
} from '@mui/material'
import { Sync } from '@mui/icons-material'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'
import { useTaskStore } from '../store/tasks'

interface TabPanelProps {
  children: React.ReactNode
  index: number
  value: number
}

function TabPanel({ children, value, index }: TabPanelProps) {
  if (value !== index) return null
  return <Box sx={{ pt: 2 }}>{children}</Box>
}

export default function Exclusions() {
  const queryClient = useQueryClient()
  const enqueue = useNotificationStore((s) => s.enqueue)
  const activeTasks = useTaskStore((s) => s.activeTasks)
  const subscribe = useTaskStore((s) => s.subscribe)
  const [tab, setTab] = useState(0)

  const [prefix, setPrefix] = useState('')
  const [asn, setAsn] = useState('')

  const { data: exclusions = [], isLoading: exclLoading, isError: exclError, error: exclErr } = useQuery({
    queryKey: ['exclusions'],
    queryFn: () => api.get('/exclusions').then((r) => r.data),
  })

  const { data: asnExclusions = [], isLoading: asnLoading } = useQuery({
    queryKey: ['asn-exclusions'],
    queryFn: () => api.get('/exclusions/asns').then((r) => r.data),
  })

  const { data: bogonStatus, isLoading: bogonLoading } = useQuery({
    queryKey: ['bogons'],
    queryFn: () => api.get('/bogons/status').then((r) => r.data),
  })

  const createExclusion = useMutation({
    mutationFn: () => api.post('/exclusions', { prefix }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['exclusions'] })
      setPrefix('')
      enqueue('Exclusion added', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to add exclusion', 'error')
    },
  })

  const deleteExclusion = useMutation({
    mutationFn: (id: number) => api.delete(`/exclusions/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['exclusions'] })
      enqueue('Exclusion removed', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to remove exclusion', 'error')
    },
  })

  const createAsnExclusion = useMutation({
    mutationFn: () => api.post('/exclusions/asns', { asn: Number(asn) }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['asn-exclusions'] })
      setAsn('')
      enqueue('ASN exclusion added', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to add ASN exclusion', 'error')
    },
  })

  const deleteAsnExclusion = useMutation({
    mutationFn: (asn: number) => api.delete(`/exclusions/asns/${asn}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['asn-exclusions'] })
      enqueue('ASN exclusion removed', 'success')
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Failed to remove ASN exclusion', 'error')
    },
  })

  const bogonSync = useMutation({
    mutationFn: () => api.post('/bogons/sync'),
    onSuccess: (response: any) => {
      const taskId = response.data.task_id
      subscribe(taskId, 'bogon_sync')
      enqueue('Bogon sync started', 'info')
      queryClient.invalidateQueries({ queryKey: ['bogons'] })
    },
    onError: (err: any) => {
      enqueue(err?.response?.data?.detail || 'Bogon sync failed', 'error')
    },
  })

  const bogonSyncTask = Object.values(activeTasks).find((t) => t.type === 'bogon_sync')

  if (exclLoading || bogonLoading || asnLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    )
  }

  if (exclError) {
    return (
      <Alert severity="error" sx={{ m: 2 }}>
        Failed to load exclusions: {(exclErr as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <Box>
      <Typography variant="h5" gutterBottom>Exclusions & Bogons</Typography>

      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)}>
          <Tab label="Prefix Exclusions" />
          <Tab label="ASN Exclusions" />
          <Tab label="Bogon Status" />
        </Tabs>
      </Box>

      <TabPanel value={tab} index={0}>
        <Paper sx={{ p: 2, mb: 2 }}>
          <Typography variant="subtitle1" gutterBottom>Add Exclusion</Typography>
          <TextField
            size="small"
            label="Prefix (e.g. 192.0.2.0/24)"
            value={prefix}
            onChange={(e) => setPrefix(e.target.value)}
            sx={{ mr: 1, minWidth: 250 }}
          />
          <Button variant="contained" onClick={() => createExclusion.mutate()} disabled={createExclusion.isPending}>
            Add
          </Button>
        </Paper>

        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Prefix</TableCell>
                <TableCell>IP Version</TableCell>
                <TableCell>Added By</TableCell>
                <TableCell>Added At</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {exclusions.map((e: any) => (
                <TableRow key={e.id}>
                  <TableCell>{e.prefix}</TableCell>
                  <TableCell>{e.ip_version}</TableCell>
                  <TableCell>{e.added_by}</TableCell>
                  <TableCell>{e.added_at ? new Date(e.added_at).toLocaleString() : '-'}</TableCell>
                  <TableCell>
                    <Button size="small" color="error" onClick={() => deleteExclusion.mutate(e.id)} disabled={deleteExclusion.isPending}>
                      Remove
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
              {exclusions.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} align="center">No prefix exclusions</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </TabPanel>

      <TabPanel value={tab} index={1}>
        <Paper sx={{ p: 2, mb: 2 }}>
          <Typography variant="subtitle1" gutterBottom>Add ASN Exclusion</Typography>
          <TextField
            size="small"
            label="ASN (e.g. 64501)"
            value={asn}
            onChange={(e) => setAsn(e.target.value.replace(/\D/g, '').slice(0, 10))}
            sx={{ mr: 1, minWidth: 250 }}
          />
          <Button
            variant="contained"
            onClick={() => createAsnExclusion.mutate()}
            disabled={createAsnExclusion.isPending || !asn}
          >
            Add
          </Button>
        </Paper>

        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>ASN</TableCell>
                <TableCell>Added By</TableCell>
                <TableCell>Added At</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {asnExclusions.map((e: any) => (
                <TableRow key={e.id}>
                  <TableCell>AS{e.asn}</TableCell>
                  <TableCell>{e.added_by}</TableCell>
                  <TableCell>{e.added_at ? new Date(e.added_at).toLocaleString() : '-'}</TableCell>
                  <TableCell>
                    <Button size="small" color="error" onClick={() => deleteAsnExclusion.mutate(e.asn)} disabled={deleteAsnExclusion.isPending}>
                      Remove
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
              {asnExclusions.length === 0 && (
                <TableRow>
                  <TableCell colSpan={4} align="center">No ASN exclusions</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </TabPanel>

      <TabPanel value={tab} index={2}>
        <Paper sx={{ p: 2 }}>
          <Typography variant="subtitle1" gutterBottom>Bogon Prefix Status</Typography>
          {bogonSyncTask && (
            <Box sx={{ mb: 1 }}>
              <LinearProgress variant="determinate" value={bogonSyncTask.progress} sx={{ my: 0.5, height: 6, borderRadius: 1 }} />
              <Typography variant="caption" color="text.secondary">
                {bogonSyncTask.message || 'Syncing...'} ({bogonSyncTask.progress}%)
              </Typography>
            </Box>
          )}
          <Typography variant="body2">
            Count: {bogonStatus?.count ?? '-'} | Last Sync: {bogonStatus?.last_sync ? new Date(bogonStatus.last_sync).toLocaleString() : 'Never'}
          </Typography>
          <Button
            variant="outlined"
            startIcon={<Sync />}
            sx={{ mt: 1 }}
            onClick={() => bogonSync.mutate()}
            disabled={!!bogonSyncTask || bogonSync.isPending}
          >
            Sync Bogons Now
          </Button>
        </Paper>
      </TabPanel>
    </Box>
  )
}