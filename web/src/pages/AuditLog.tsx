import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import {
  Paper, Typography, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, TextField, CircularProgress, Alert
} from '@mui/material'
import api from '../api/client'

export default function AuditLog() {
  const [username, setUsername] = useState('')
  const [action, setAction] = useState('')

  const { data: logs = [], isLoading, isError, error } = useQuery({
    queryKey: ['audit-logs', username, action],
    queryFn: () => {
      const params = new URLSearchParams()
      if (username) params.append('username', username)
      if (action) params.append('action', action)
      return api.get(`/audit-logs?${params.toString()}`).then((r) => r.data)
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
          onChange={(e) => setUsername(e.target.value)}
        />
        <TextField
          size="small"
          label="Action"
          value={action}
          onChange={(e) => setAction(e.target.value)}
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
      </TableContainer>
    </div>
  )
}
