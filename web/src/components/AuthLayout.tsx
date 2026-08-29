import type { ReactNode } from 'react'
import useMediaQuery from '@mui/material/useMediaQuery'
import { Box, Typography, useTheme } from '@mui/material'
import TravelExploreIcon from '@mui/icons-material/TravelExplore'
import pkg from '../../package.json'
import { useConfigStore } from '../store/config'

interface AuthLayoutProps {
  brand?: ReactNode
  children: ReactNode
}

/**
 * Split-screen layout for auth pages (Login, Setup). At >=md a brand panel
 * (40% width) sits left of the form panel; below md only the form panel
 * renders, full-width.
 *
 * The brand panel stacks (bottom → top): a solid brand fallback/gradient
 * background, a 50%-opacity theme-primary overlay (::before), and a single
 * glass-reflection gradient (::after) — a diagonal sheen mimicking light
 * reflecting off a glass pane. The panel background is the banner asset
 * (web/public/banner.jpg). Brand content sits on top (z-index 1) in a
 * high-contrast, mode-dependent colour.
 */
export default function AuthLayout({ brand, children }: AuthLayoutProps) {
  const wide = useMediaQuery('(min-width:900px)')
  const theme = useTheme()
  const displayName = useConfigStore((s) => s.displayName)
  const dark = theme.palette.mode === 'dark'
  // Explicit contrast colours rather than getContrastText: the 50% overlay
  // sits over the brand fill, so a near-black/near-white plus a soft
  // text-shadow stays legible in both modes.
  const brandColor = dark ? '#F3F4F6' : '#0F1419'
  // Single-gradient glass reflection: bright band from the top-left fading
  // across the pane with a faint counter-sheen bottom-right.
  const glassReflection =
    'linear-gradient(160deg, rgba(255,255,255,0.30) 0%, rgba(255,255,255,0.08) 32%, rgba(255,255,255,0) 55%, rgba(255,255,255,0.10) 100%)'

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      {wide && (
        <Box
          data-testid="auth-brand-panel"
          sx={{
            flex: '0 0 40%',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            p: 6,
            position: 'relative',
            // Solid fallback behind the gradient.
            bgcolor: 'primary.dark',
            // Banner artwork (web/public/banner.jpg); primary.dark is the
            // fallback while the image loads. The ::before overlay and
            // ::after glass sheen render on top of the photo.
            backgroundImage: 'url(/banner.jpg)',
            backgroundSize: 'cover',
            backgroundPosition: 'center',
            '&::before': {
              content: '""',
              position: 'absolute',
              inset: 0,
              backgroundColor: 'primary.main',
              opacity: 0.5,
              pointerEvents: 'none',
            },
            '&::after': {
              content: '""',
              position: 'absolute',
              inset: 0,
              background: glassReflection,
              pointerEvents: 'none',
            },
          }}
        >
          <Box
            sx={{
              position: 'relative',
              zIndex: 1,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 1,
              color: brandColor,
              textShadow: dark
                ? '0 1px 8px rgba(0,0,0,0.55)'
                : '0 1px 8px rgba(255,255,255,0.55)',
            }}
          >
            {brand ?? (
              <>
                <TravelExploreIcon sx={{ fontSize: 80 }} />
                <Typography variant="h4" sx={{ fontWeight: 700 }} align="center">
                  {displayName}
                </Typography>
                <Typography variant="body2">IRR / RPKI Router Sync</Typography>
                <Typography variant="caption">v{pkg.version}</Typography>
              </>
            )}
          </Box>
        </Box>
      )}
      <Box
        component="main"
        sx={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          p: { xs: 3, md: 6 },
        }}
      >
        {children}
      </Box>
    </Box>
  )
}
