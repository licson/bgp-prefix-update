import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import {
  Paper, Typography, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, Chip, CircularProgress, Alert
} from '@mui/material'
import api from '../api/client'

export default function DiffViewer() {
  const { asnId } = useParams()

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['diff', asnId],
    queryFn: () => api.get(`/asns/${asnId}/diff`).then((r) => r.data),
    enabled: !!asnId,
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
        Failed to load diff: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  const added = data?.added || []
  const removed = data?.removed || []

  return (
    <div>
      <Typography variant="pageTitle" gutterBottom>Prefix Diff for ASN {asnId}</Typography>

      <Typography variant="h6" gutterBottom>Added ({added.length})</Typography>
      <TableContainer component={Paper} sx={{ mb: 2 }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Prefix</TableCell>
              <TableCell>Origin ASN</TableCell>
              <TableCell>IP Version</TableCell>
              <TableCell>IRR Sources</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {added.map((p: any, idx: number) => (
              <TableRow key={idx}>
                <TableCell>{p.prefix}</TableCell>
                <TableCell>AS{p.origin_asn}</TableCell>
                <TableCell>{p.ip_version}</TableCell>
                <TableCell>
                  {p.irr_sources ? p.irr_sources.split(',').filter(Boolean).map((s: string) => (
                    <Chip key={s} label={s} size="small" sx={{ mr: 0.5 }} />
                  )) : '—'}
                </TableCell>
              </TableRow>
            ))}
            {added.length === 0 && (
              <TableRow>
                <TableCell colSpan={4} align="center">No prefixes added</TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>

      <Typography variant="h6" gutterBottom>Removed ({removed.length})</Typography>
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Prefix</TableCell>
              <TableCell>Origin ASN</TableCell>
              <TableCell>IP Version</TableCell>
              <TableCell>IRR Sources</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {removed.map((p: any, idx: number) => (
              <TableRow key={idx}>
                <TableCell>{p.prefix}</TableCell>
                <TableCell>AS{p.origin_asn}</TableCell>
                <TableCell>{p.ip_version}</TableCell>
                <TableCell>
                  {p.irr_sources ? p.irr_sources.split(',').filter(Boolean).map((s: string) => (
                    <Chip key={s} label={s} size="small" sx={{ mr: 0.5 }} />
                  )) : '—'}
                </TableCell>
              </TableRow>
            ))}
            {removed.length === 0 && (
              <TableRow>
                <TableCell colSpan={4} align="center">No prefixes removed</TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
    </div>
  )
}
