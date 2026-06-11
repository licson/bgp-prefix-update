import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Popover, List, ListItem, ListItemText, ListItemIcon,
  Button, Typography, Box, LinearProgress
} from '@mui/material'
import { Info, Warning, Error as ErrorIcon } from '@mui/icons-material'
import { formatDate } from '../lib/formatDate'
import api from '../api/client'
import { useTaskStore } from '../store/tasks'

const taskTypeLabels: Record<string, string> = {
  fetch: 'Fetch Cycle',
  push: 'Push Cycle',
  force_update: 'Force Update',
  bogon_sync: 'Bogon Sync',
}

export default function NotificationPanel({ anchorEl, open, onClose }: any) {
  const queryClient = useQueryClient()
  const activeTasks = useTaskStore((s) => s.activeTasks)
  const activeEntries = Object.values(activeTasks)

  const { data: notifications = [] } = useQuery({
    queryKey: ['notifications'],
    queryFn: () => api.get('/notifications').then((r) => r.data),
  })

  const dismissMutation = useMutation({
    mutationFn: (id: number) => api.post(`/notifications/${id}/dismiss`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })

  const iconMap: any = { info: <Info color="info" />, warning: <Warning color="warning" />, error: <ErrorIcon color="error" /> }

  return (
    <Popover open={open} anchorEl={anchorEl} onClose={onClose} anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}>
      <Box sx={{ width: 360, maxHeight: 400, p: 2 }}>
        {activeEntries.length > 0 && (
          <Box sx={{ mb: 2 }}>
            <Typography variant="subtitle2" gutterBottom sx={{ fontWeight: 600 }}>Running Tasks</Typography>
            {activeEntries.map((task) => (
              <Box key={task.id} sx={{ mb: 1.5 }}>
                <Typography variant="body2" sx={{ fontWeight: 500 }}>
                  {taskTypeLabels[task.type] || task.type}
                </Typography>
                <LinearProgress variant="determinate" value={task.progress} sx={{ my: 0.5, height: 6, borderRadius: 1 }} />
                <Typography variant="body2" color="text.secondary">
                  {task.message || 'Processing...'} ({task.progress}%)
                </Typography>
              </Box>
            ))}
          </Box>
        )}
        <Typography variant="subtitle1" gutterBottom>Notifications</Typography>
        <List dense>
          {notifications.filter((n: any) => !n.dismissed).slice(0, 20).map((n: any) => (
            <ListItem key={n.id} secondaryAction={
              <Button size="small" onClick={() => dismissMutation.mutate(n.id)}>Dismiss</Button>
            }>
              <ListItemIcon>{iconMap[n.notif_type]}</ListItemIcon>
              <ListItemText primary={n.message} secondary={formatDate(n.created_at)} />
            </ListItem>
          ))}
          {notifications.filter((n: any) => !n.dismissed).length === 0 && (
            <ListItem><ListItemText primary="No new notifications" /></ListItem>
          )}
        </List>
      </Box>
    </Popover>
  )
}