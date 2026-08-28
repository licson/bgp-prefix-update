import { useQuery } from '@tanstack/react-query'
import { useState, useEffect, useRef } from 'react'
import {
  Paper, Typography, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, TextField, CircularProgress, Alert, TablePagination,
  Autocomplete, Select, MenuItem, FormControl, InputLabel,
} from '@mui/material'
import { formatDate } from '../lib/formatDate'
import api from '../api/client'

export default function AuditLog() {
  const [username, setUsername] = useState('')
  const [action, setAction] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [page, setPage] = useState(0)
  const [rowsPerPage, setRowsPerPage] = useState(25)
  const [usernameInput, setUsernameInput] = useState('')
  const tableRef = useRef<HTMLDivElement>(null)
  const [usernameSuggestions, setUsernameSuggestions] = useState<string[]>([])

  useEffect(() => {
    const timer = setTimeout(() => {
      if (usernameInput) {
        api.get(`/audit-logs/usernames?search=${encodeURIComponent(usernameInput)}`).then(r => {
          setUsernameSuggestions(r.data)
        })
      } else {
        setUsernameSuggestions([])
      }
    }, 300)
    return () => clearTimeout(timer)
  }, [usernameInput])

  const { data: actions = [] } = useQuery({
    queryKey: ['audit-actions'],
    queryFn: () => api.get('/audit-logs/actions').then(r => r.data),
  })

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['audit-logs', username, action, dateFrom, dateTo, { limit: rowsPerPage, offset: page * rowsPerPage }],
    queryFn: () => {
      const params = new URLSearchParams()
      if (username) params.append('username', username)
      if (action) params.append('action', action)
      if (dateFrom) params.append('date_from', dateFrom)
      if (dateTo) params.append('date_to', dateTo)
      params.append('limit', String(rowsPerPage))
      params.append('offset', String(page * rowsPerPage))
      return api.get(`/audit-logs?${params.toString()}`).then((r) => r.data)
    },
  })
  const logs = data?.items ?? []
  const total = data?.total ?? 0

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
        Failed to load audit logs: {(error as any)?.response?.data?.detail || 'Unknown error'}
      </Alert>
    )
  }

  return (
    <div>
      <Typography variant="pageTitle" gutterBottom>Audit Log</Typography>
      <Paper sx={{ p: 2, mb: 2, display: 'flex', gap: 2, alignItems: 'center', flexWrap: 'wrap' }}>
        <Autocomplete
          freeSolo
          size="small"
          options={usernameSuggestions}
          inputValue={usernameInput}
          onInputChange={(_, v) => { setUsernameInput(v) }}
          onChange={(_, v) => { setUsername(v || ''); setPage(0) }}
          onClose={() => setUsernameSuggestions([])}
          sx={{ minWidth: 200 }}
          renderInput={(params) => <TextField {...params} label="Username" />}
        />
        <FormControl size="small" sx={{ minWidth: 150 }}>
          <InputLabel>Action</InputLabel>
          <Select value={action} label="Action" onChange={(e) => { setAction(e.target.value); setPage(0) }}>
            <MenuItem value="">All</MenuItem>
            {actions.map((a: string) => <MenuItem key={a} value={a}>{a}</MenuItem>)}
          </Select>
        </FormControl>
        <TextField
          size="small"
          label="From"
          type="date"
          value={dateFrom}
          onChange={(e) => { setDateFrom(e.target.value); setPage(0) }}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          size="small"
          label="To"
          type="date"
          value={dateTo}
          onChange={(e) => { setDateTo(e.target.value); setPage(0) }}
          slotProps={{ inputLabel: { shrink: true } }}
        />
      </Paper>
      <TableContainer component={Paper} ref={tableRef}>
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
                <TableCell>{formatDate(log.created_at)}</TableCell>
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