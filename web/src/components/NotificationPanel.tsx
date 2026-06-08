import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Popover, List, ListItem, ListItemText, ListItemIcon,
  Button, Typography, Box, Chip
} from '@mui/material'
import { Info, Warning, Error as ErrorIcon } from '@mui/icons-material'
import api from '../api/client'

export default function NotificationPanel({ anchorEl, open, onClose }: any) {
  const queryClient = useQueryClient()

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
        <Typography variant="subtitle1" gutterBottom>Notifications</Typography>
        <List dense>
          {notifications.filter((n: any) => !n.dismissed).slice(0, 20).map((n: any) => (
            <ListItem key={n.id} secondaryAction={
              <Button size="small" onClick={() => dismissMutation.mutate(n.id)}>Dismiss</Button>
            }>
              <ListItemIcon>{iconMap[n.notif_type]}</ListItemIcon>
              <ListItemText primary={n.message} secondary={n.created_at} />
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