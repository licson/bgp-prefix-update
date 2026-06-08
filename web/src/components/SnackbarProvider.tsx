import { Snackbar, Alert } from '@mui/material'
import { useNotificationStore } from '../store/notifications'

export default function SnackbarProvider() {
  const notifications = useNotificationStore((s) => s.notifications)
  const close = useNotificationStore((s) => s.close)

  return (
    <>
      {notifications.map((n) => (
        <Snackbar
          key={n.id}
          open
          autoHideDuration={5000}
          onClose={() => close(n.id)}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
          style={{ position: 'fixed', bottom: `${notifications.indexOf(n) * 60 + 24}px`, right: '24px' }}
        >
          <Alert severity={n.severity} onClose={() => close(n.id)} sx={{ width: '100%' }}>
            {n.message}
          </Alert>
        </Snackbar>
      ))}
    </>
  )
}
