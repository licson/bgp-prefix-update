import { Fragment, useState, type ReactNode } from 'react'
import { useNavigate, useLocation, Link as RouterLink } from 'react-router-dom'
import {
  Box,
  Breadcrumbs,
  Button,
  Card,
  CardContent,
  IconButton,
  Link,
  Menu,
  MenuItem,
  Typography,
  useMediaQuery,
  type SxProps,
  type Theme,
} from '@mui/material'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import MoreHorizIcon from '@mui/icons-material/MoreHoriz'

export interface PageHeaderProps {
  /** List (default): title + right-aligned actions, used by all list pages.
   *  Detail: back link above title + meta chip row + actions + breadcrumbs.
   *  Auth: centered title + subtitle, used by Login and Setup. */
  variant?: 'list' | 'detail' | 'auth'
  title: ReactNode
  subtitle?: ReactNode
  /** Detail variant: chips rendered inline next to the title (status, role, etc.) */
  meta?: ReactNode
  /** Right-aligned action buttons. On `<sm, all but the first collapse into a `⋯` menu. */
  actions?: ReactNode[]
  /** Detail variant: back-link target. */
  backTo?: { to: string; label: string }
  /** Optional breadcrumbs override. When omitted, derived from the current
   *  route section + `backTo.label`. */
  breadcrumbs?: ReactNode[]
  sx?: SxProps<Theme>
}

const FIRST_SECTION_LABEL: Record<string, string> = {
  asns: 'ASNs',
  routers: 'Routers',
  vault: 'Vault',
  exclusions: 'Exclusions',
  schedule: 'Schedule',
  'audit-log': 'Audit Log',
  users: 'Users',
  settings: 'Settings',
}

function deriveBreadcrumbs(
  locationPathname: string,
  backTo?: { to: string; label: string }
): ReactNode[] {
  const crumbs: ReactNode[] = []
  const parts = locationPathname.split('/').filter(Boolean)
  if (parts.length > 0) {
    const section = FIRST_SECTION_LABEL[parts[0]] ?? parts[0]
    crumbs.push(
      <Link
        key="section"
        component={RouterLink}
        to={`/${parts[0]}`}
        color="text.secondary"
        underline="hover"
      >
        {section}
      </Link>
    )
  }
  if (backTo) {
    // Dedupe: the back link targeting the section root would emit a
    // useless "Routers › Routers".
    const sectionRoot = parts.length > 0 ? `/${parts[0]}` : null
    const isDuplicate = backTo.to === sectionRoot
    if (!isDuplicate) {
      crumbs.push(
        <Link key="back" component={RouterLink} to={backTo.to} color="text.secondary" underline="hover">
          {backTo.label}
        </Link>
      )
    }
  }
  return crumbs
}

export function PageHeader({
  variant = 'list',
  title,
  subtitle,
  meta,
  actions,
  backTo,
  breadcrumbs,
  sx,
}: PageHeaderProps) {
  const navigate = useNavigate()
  const location = useLocation()
  // String query (not the theme-callback form) so PageHeader works without a
  // ThemeProvider parent.
  const isSmall = useMediaQuery('(max-width:599px)')
  const [menuAnchor, setMenuAnchor] = useState<null | HTMLElement>(null)

  // Auth variant — centered Card with title + optional subtitle. Used by
  // Login and Setup pages (no actions, no back link, no breadcrumbs).
  if (variant === 'auth') {
    return (
      <Card sx={{ maxWidth: 480, width: '100%', mx: 'auto' }}>
        <CardContent sx={{ textAlign: 'center', py: 4 }}>
          <Typography variant="pageTitle" gutterBottom>
            {title}
          </Typography>
          {subtitle && (
            <Typography variant="body2" color="text.secondary">
              {subtitle}
            </Typography>
          )}
        </CardContent>
      </Card>
    )
  }

  // Render actions: on <sm, all but the first collapse into a `⋯` Menu.
  let actionArea: ReactNode = null
  if (actions && actions.length > 0) {
    if (!isSmall || actions.length === 1) {
      actionArea = <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>{actions}</Box>
    } else {
      const [first, ...rest] = actions
      actionArea = (
        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
          {first}
          <IconButton
            aria-label="more actions"
            onClick={(e) => setMenuAnchor(e.currentTarget)}
            size="small"
          >
            <MoreHorizIcon />
          </IconButton>
          <Menu
            anchorEl={menuAnchor}
            open={Boolean(menuAnchor)}
            onClose={() => setMenuAnchor(null)}
            slotProps={{ list: { 'aria-label': 'overflow actions' } }}
          >
            {rest.map((a, i) => (
              <MenuItem
                key={i}
                onClick={() => setMenuAnchor(null)}
                sx={{ display: 'flex', justifyContent: 'flex-end' }}
              >
                {a}
              </MenuItem>
            ))}
          </Menu>
        </Box>
      )
    }
  }

  // Detail variant: back link above title + meta chip row + actions.
  if (variant === 'detail') {
    const crumbNodes = breadcrumbs ?? deriveBreadcrumbs(location.pathname, backTo)
    return (
      <Box sx={{ mb: 2, ...sx }}>
        {backTo && (
          <Button
            size="small"
            variant="text"
            startIcon={<ArrowBackIcon />}
            onClick={() => navigate(backTo.to)}
            sx={{ mb: 0.5, color: 'text.secondary' }}
          >
            {backTo.label}
          </Button>
        )}
        {crumbNodes.length > 0 && (
          <Breadcrumbs
            separator="›"
            sx={{
              mb: 0.5,
              color: 'text.secondary',
              '& .MuiBreadcrumbs-link': { typography: 'caption', color: 'text.secondary' },
              '& .MuiBreadcrumbs-separator': { color: 'text.disabled' },
            }}
          >
            {crumbNodes.map((c, i) => (
              <Fragment key={i}>{c}</Fragment>
            ))}
          </Breadcrumbs>
        )}
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
            <Typography variant="pageTitle">{title}</Typography>
            {meta && <Box sx={{ display: 'flex', gap: 0.5 }}>{meta}</Box>}
          </Box>
          {actionArea}
        </Box>
        {subtitle && (
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            {subtitle}
          </Typography>
        )}
      </Box>
    )
  }

  // List variant (default): title (left) + actions (right).
  return (
    <Box
      sx={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        mb: 2,
        gap: 1,
        flexWrap: 'wrap',
        ...sx,
      }}
    >
      <Box sx={{ display: 'flex', flexDirection: 'column' }}>
        <Typography variant="pageTitle">{title}</Typography>
        {subtitle && (
          <Typography variant="body2" color="text.secondary">
            {subtitle}
          </Typography>
        )}
      </Box>
      {actionArea}
    </Box>
  )
}

export default PageHeader
