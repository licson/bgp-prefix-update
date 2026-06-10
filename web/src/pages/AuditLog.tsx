import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import {
  Paper, Typography, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, TextField, CircularProgress, Alert, TablePagination
} from '@mui/material'
import api from '../api/client'

export default function AuditLog() {
  const [username, setUsername] = useState('')
  const [action, setAction] = useState('')
  const [page, setPage] = useState(0)
  const [rowsPerPage, setRowsPerPage] = useState(25)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['audit-logs', username, action, { limit: rowsPerPage, offset: page * rowsPerPage }],
    queryFn: () => {
      const params = new URLSearchParams()
      if (username) params.append('username', username)
      if (action) params.append('action', action)
      params.append('limit', String(rowsPerPage))
      params.append('offset', String(page * rowsPerPage))
      return api.get(`/audit-logs?${params.toString()}`).then((r) => r.data)
    },
  })
  const logs = data?.items ?? []
  const total = data?.total ?? 0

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
        Failed to load audit logs: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <div>
      <Typography variant="h5" gutterBottom>Audit Log</Typography>
      <Paper sx={{ p: 2, mb: 2, display: 'flex', gap: 2 }}>
        <TextField
          size="small"
          label="Username"
          value={username}
          onChange={(e) => { setUsername(e.target.value); setPage(0) }}
        />
        <TextField
          size="small"
          label="Action"
          value={action}
          onChange={(e) => { setAction(e.target.value); setPage(0) }}
        />
      </Paper>
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Time</TableCell>
              <TableCell>User</TableCell>
              <TableCell>Role</TableCell>
              <TableCell>Action</TableCell>
              <TableCell>Resource</TableCell>
              <TableCell>Resource ID</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {logs.map((log: any) => (
              <TableRow key={log.id}>
                <TableCell>{log.created_at ? new Date(log.created_at).toLocaleString() : '-'}</TableCell>
                <TableCell>{log.username}</TableCell>
                <TableCell>{log.role}</TableCell>
                <TableCell>{log.action}</TableCell>
                <TableCell>{log.resource_type}</TableCell>
                <TableCell>{log.resource_id}</TableCell>
              </TableRow>
            ))}
            {logs.length === 0 && (
              <TableRow>
                <TableCell colSpan={6} align="center">No audit logs found</TableCell>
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
    </div>
  )
}