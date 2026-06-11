import { useRef, useState } from 'react'
import { useVirtualizer } from '@tanstack/react-virtual'
import {
  Box, IconButton, Typography, Tooltip, Chip, Paper, Snackbar
} from '@mui/material'
import { ContentCopy } from '@mui/icons-material'

interface VirtualizedCodeBlockProps {
  code: string
  maxHeight?: number
  showLineCount?: boolean
  isDryRun?: boolean
}

export default function VirtualizedCodeBlock({
  code,
  maxHeight = 500,
  showLineCount = true,
  isDryRun = true,
}: VirtualizedCodeBlockProps) {
  const lines = code ? code.split('\n') : []
  const parentRef = useRef<HTMLDivElement>(null)
  const [snackbarOpen, setSnackbarOpen] = useState(false)
  const [snackbarMessage, setSnackbarMessage] = useState('')

  const virtualizer = useVirtualizer({
    count: lines.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 20,
    overscan: 10,
  })

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code)
      setSnackbarMessage('Copied to clipboard')
    } catch {
      setSnackbarMessage('Failed to copy to clipboard')
    }
    setSnackbarOpen(true)
  }

  return (
    <Box>
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          bgcolor: (t) => t.palette.mode === 'dark' ? 'rgb(46,46,46)' : 'grey.100',
          px: 2,
          py: 0.5,
          border: 1,
          borderColor: 'divider',
          borderBottom: 0,
          borderTopLeftRadius: 4,
          borderTopRightRadius: 4,
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          {showLineCount && (
            <Typography variant="caption" color="text.secondary">
              {lines.length.toLocaleString()} lines
            </Typography>
          )}
          {isDryRun && (
            <Chip label="dry-run / NOT committed" size="small" color="warning" variant="outlined" />
          )}
        </Box>
        <Tooltip title="Copy to clipboard">
          <IconButton size="small" onClick={handleCopy}>
            <ContentCopy fontSize="small" />
          </IconButton>
        </Tooltip>
      </Box>
      <Paper
        ref={parentRef}
        sx={{
          overflow: 'auto',
          maxHeight,
          border: 1,
          borderColor: 'divider',
          borderTop: 0,
          borderBottomLeftRadius: 4,
          borderBottomRightRadius: 4,
          bgcolor: (t) => t.palette.mode === 'dark' ? 'rgb(46,46,46)' : 'grey.100',
          fontFamily: '"Roboto Mono", "Consolas", "Liberation Mono", monospace',
          fontSize: '13px',
          lineHeight: '20px',
        }}
        component="div"
      >
        <Box sx={{ position: 'relative', height: `${virtualizer.getTotalSize()}px`, minWidth: '100%' }}>
          {virtualizer.getVirtualItems().map((virtualItem) => (
            <Box
              key={virtualItem.key}
              sx={{
                position: 'absolute',
                top: 0,
                left: 0,
                height: `${virtualItem.size}px`,
                transform: `translateY(${virtualItem.start}px)`,
              }}
            >
              <Box
                component="span"
                sx={{
                  display: 'inline-block',
                  width: '4.5rem',
                  textAlign: 'right',
                  pr: 2,
                  color: 'text.disabled',
                  userSelect: 'none',
                }}
              >
                {virtualItem.index + 1}
              </Box>
              <Box
                component="span"
                sx={{ whiteSpace: 'pre' }}
              >
                {lines[virtualItem.index]}
              </Box>
            </Box>
          ))}
        </Box>
      </Paper>
      <Snackbar
        open={snackbarOpen}
        autoHideDuration={2000}
        onClose={() => setSnackbarOpen(false)}
        message={snackbarMessage}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      />
    </Box>
  )
}