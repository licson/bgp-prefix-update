import { ReactNode, useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import {
  AppBar, Toolbar, Typography, Drawer, List, ListItem, ListItemButton,
  ListItemIcon, ListItemText, Box, IconButton, Badge
} from '@mui/material'
import {
  TravelExplore, Router, Security, Block, Schedule,
  History, People, Logout, Notifications
} from '@mui/icons-material'
import NotificationPanel from './NotificationPanel'
import { useTaskStore } from '../store/tasks'

const drawerWidth = 240

const navItems = [
  { label: 'ASNs', path: '/asns', icon: <TravelExplore />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Routers', path: '/routers', icon: <Router />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Vault', path: '/vault', icon: <Security />, roles: ['admin'] },
  { label: 'Exclusions', path: '/exclusions', icon: <Block />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Schedule', path: '/schedule', icon: <Schedule />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Audit Log', path: '/audit-log', icon: <History />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Users', path: '/users', icon: <People />, roles: ['admin'] },
]

export default function Layout({ children }: { children: ReactNode }) {
  const navigate = useNavigate()
  const location = useLocation()
  const { username, role, logout } = useAuthStore()
  const activeTaskCount = Object.keys(useTaskStore((s) => s.activeTasks)).length
  const [notifAnchor, setNotifAnchor] = useState<HTMLElement | null>(null)

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  const handleNotifOpen = (e: React.MouseEvent<HTMLElement>) => {
    setNotifAnchor(e.currentTarget)
  }

  const handleNotifClose = () => {
    setNotifAnchor(null)
  }

  return (
    <Box sx={{ display: 'flex' }}>
      <AppBar position="fixed" sx={{ zIndex: (t) => t.zIndex.drawer + 1 }}>
        <Toolbar>
          <Typography variant="h6" noWrap sx={{ flexGrow: 1 }}>
            IRR/RPKI Router Sync
          </Typography>
          <IconButton color="inherit" onClick={handleNotifOpen}>
            <Badge badgeContent={activeTaskCount} color="error">
              <Notifications />
            </Badge>
          </IconButton>
          <Typography variant="body2" sx={{ mx: 2 }}>
            {username} ({role})
          </Typography>
          <IconButton color="inherit" onClick={handleLogout}>
            <Logout />
          </IconButton>
        </Toolbar>
      </AppBar>
      <NotificationPanel
        anchorEl={notifAnchor}
        open={Boolean(notifAnchor)}
        onClose={handleNotifClose}
      />
      <Drawer variant="permanent" sx={{
        width: drawerWidth,
        '& .MuiDrawer-paper': { width: drawerWidth, boxSizing: 'border-box' },
      }}>
        <Toolbar />
        <List>
          {navItems
            .filter((item) => item.roles.includes(role || ''))
            .map((item) => (
              <ListItem key={item.path} disablePadding>
                <ListItemButton
                  selected={location.pathname.startsWith(item.path)}
                  onClick={() => navigate(item.path)}
                >
                  <ListItemIcon>{item.icon}</ListItemIcon>
                  <ListItemText primary={item.label} />
                </ListItemButton>
              </ListItem>
            ))}
        </List>
      </Drawer>
      <Box component="main" sx={{ flexGrow: 1, p: 3 }}>
        <Toolbar />
        {children}
      </Box>
    </Box>
  )
}