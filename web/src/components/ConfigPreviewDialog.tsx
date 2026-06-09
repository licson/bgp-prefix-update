import { useQuery } from '@tanstack/react-query'
import {
  Dialog, DialogTitle, DialogContent, IconButton, Typography,
  Alert, CircularProgress, Box
} from '@mui/material'
import { Close } from '@mui/icons-material'
import api from '../api/client'
import VirtualizedCodeBlock from './VirtualizedCodeBlock'

interface ConfigPreviewDialogProps {
  open: boolean
  routerId: number | null
  routerName: string
  onClose: () => void
}

export default function ConfigPreviewDialog({
  open,
  routerId,
  routerName,
  onClose,
}: ConfigPreviewDialogProps) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['config-preview', routerId],
    queryFn: () => api.get(`/routers/${routerId}/preview`).then((r) => r.data),
    enabled: open && routerId !== null,
    staleTime: 30_000,
  })

  return (
    <Dialog open={open} onClose={onClose} maxWidth="lg" fullWidth>
      <DialogTitle sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <Typography variant="h6">
          Config Preview — {routerName}
        </Typography>
        <IconButton onClick={onClose} size="small">
          <Close />
        </IconButton>
      </DialogTitle>
      <DialogContent>
        {isLoading && (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
            <CircularProgress />
          </Box>
        )}
        {isError && (
          <Alert severity="error">
            Failed to load config preview: {(error as any)?.response?.data?.detail || 'Unknown error'}
          </Alert>
        )}
        {data && !data.preview?.trim() && (
          <Alert severity="info">
            No prefixes configured — config is empty.
          </Alert>
        )}
        {data?.preview?.trim() && (
          <VirtualizedCodeBlock code={data.preview} maxHeight={600} isDryRun />
        )}
      </DialogContent>
    </Dialog>
  )
}