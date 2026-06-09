import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Paper, Typography, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, Chip, CircularProgress, Alert, Button,
  Box, TablePagination, Grid,
} from '@mui/material'
import { ArrowBack } from '@mui/icons-material'
import api from '../api/client'

export default function ASNDetail() {
  const { asnId } = useParams()
  const navigate = useNavigate()

  const [prefixPage, setPrefixPage] = useState(0)
  const [prefixRowsPerPage, setPrefixRowsPerPage] = useState(50)
  const [historyPage, setHistoryPage] = useState(0)
  const [historyRowsPerPage, setHistoryRowsPerPage] = useState(25)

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

  return (
    <div>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
        <Button startIcon={<ArrowBack />} onClick={() => navigate('/asns')}>
          Back to ASNs
        </Button>
        <Typography variant="h5">AS{asn?.asn} — Detail</Typography>
      </Box>

      {/* Overview Card */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h6" gutterBottom>Overview</Typography>
        <Grid container>
          <Grid xs={12} md={6} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>AS-SET</Typography>
            <Typography variant="body1">{asn?.as_set || '—'}</Typography>
          </Grid>
          <Grid xs={12} md={6} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>IRR Sources</Typography>
            <Typography variant="body1">{asn?.irr_sources || 'all'}</Typography>
          </Grid>
          <Grid xs={12} md={6} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Max Prefix Length V4</Typography>
            <Typography variant="body1">/{asn?.max_prefix_length_v4}</Typography>
          </Grid>
          <Grid xs={12} md={6} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Max Prefix Length V6</Typography>
            <Typography variant="body1">/{asn?.max_prefix_length_v6}</Typography>
          </Grid>
          <Grid xs={12} md={6} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Naming Format V4</Typography>
            <Typography variant="body1">{asn?.naming_format_v4}</Typography>
          </Grid>
          <Grid xs={12} md={6} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Naming Format V6</Typography>
            <Typography variant="body1">{asn?.naming_format_v6}</Typography>
          </Grid>
          <Grid xs={12} md={6} sx={{ py: 1 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>Enabled</Typography>
            <Chip label={asn?.enabled ? 'Yes' : 'No'} color={asn?.enabled ? 'success' : 'default'} size="small" />
          </Grid>
        </Grid>
      </Paper>

      {/* Status Summary */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h6" gutterBottom>Prefix Update Status</Typography>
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
      <Paper sx={{ p: 2, mb: 2 }}>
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
                    {p.irr_sources?.split(',').map((s: string) => (
                      <Chip key={s} label={s} size="small" sx={{ mr: 0.5 }} />
                    ))}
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
          onPageChange={(_, newPage) => setPrefixPage(newPage)}
          rowsPerPage={prefixRowsPerPage}
          onRowsPerPageChange={(e) => {
            setPrefixRowsPerPage(parseInt(e.target.value, 10))
            setPrefixPage(0)
          }}
          rowsPerPageOptions={[10, 25, 50, 100]}
        />
      </Paper>

      {/* History Table */}
      <Paper sx={{ p: 2 }}>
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
                    {h.irr_sources?.split(',').map((s: string) => (
                      <Chip key={s} label={s} size="small" sx={{ mr: 0.5 }} />
                    ))}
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
          onPageChange={(_, newPage) => setHistoryPage(newPage)}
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
