import { ReactNode, useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import { useConfigStore } from '../store/config'
import {
  AppBar, Toolbar, Typography, Drawer, List, ListItem, ListItemButton,
  ListItemIcon, ListItemText, Box, IconButton, Badge,
  Dialog, DialogTitle, DialogContent, DialogActions, TextField, Button
} from '@mui/material'
import {
  TravelExplore, Router, Security, Block, Schedule,
  History, People, Logout, Notifications, Settings, Folder
} from '@mui/icons-material'
import NotificationPanel from './NotificationPanel'
import { useTaskStore } from '../store/tasks'
import api from '../api/client'
import { useNotificationStore } from '../store/notifications'

const drawerWidth = 240

const navItems = [
  { label: 'ASNs', path: '/asns', icon: <TravelExplore />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Routers', path: '/routers', icon: <Router />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Device Groups', path: '/device-groups', icon: <Folder />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Vault', path: '/vault', icon: <Security />, roles: ['admin'] },
  { label: 'Exclusions', path: '/exclusions', icon: <Block />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Schedule', path: '/schedule', icon: <Schedule />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Audit Log', path: '/audit-log', icon: <History />, roles: ['admin', 'operator', 'viewer'] },
  { label: 'Users', path: '/users', icon: <People />, roles: ['admin'] },
  { label: 'Settings', path: '/settings', icon: <Settings />, roles: ['admin'] },
]

export default function Layout({ children }: { children: ReactNode }) {
  const navigate = useNavigate()
  const location = useLocation()
  const { username, role, fullName, email, setProfile, logout } = useAuthStore()
  const displayName = useConfigStore((s) => s.displayName)
  const enqueue = useNotificationStore((s) => s.enqueue)
  const activeTaskCount = Object.keys(useTaskStore((s) => s.activeTasks)).length
  const [notifAnchor, setNotifAnchor] = useState<HTMLElement | null>(null)
  const [profileOpen, setProfileOpen] = useState(false)
  const [profileForm, setProfileForm] = useState({ full_name: '', email: '' })
  const [profileSaving, setProfileSaving] = useState(false)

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

  const openProfile = () => {
    setProfileForm({ full_name: fullName || '', email: email || '' })
    setProfileOpen(true)
  }

  const saveProfile = async () => {
    setProfileSaving(true)
    try {
      const { data } = await api.put('/auth/me', {
        full_name: profileForm.full_name || null,
        email: profileForm.email || null,
      })
      setProfile(data.full_name, data.email)
      enqueue('Profile updated', 'success')
      setProfileOpen(false)
    } catch (err: any) {
      enqueue(err?.response?.data?.detail || 'Failed to update profile', 'error')
    } finally {
      setProfileSaving(false)
    }
  }

  return (
    <Box sx={{ display: 'flex' }}>
      <AppBar position="fixed" sx={{ zIndex: (t) => t.zIndex.drawer + 1 }}>
        <Toolbar>
          <Typography variant="h6" noWrap sx={{ flexGrow: 1 }}>
            {displayName}
          </Typography>
          <IconButton color="inherit" onClick={handleNotifOpen}>
            <Badge badgeContent={activeTaskCount} color="error">
              <Notifications />
            </Badge>
          </IconButton>
          <Typography
            variant="body2"
            sx={{ mx: 2, cursor: 'pointer', '&:hover': { textDecoration: 'underline' } }}
            onClick={openProfile}
          >
            {username} ({fullName || role})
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

      <Dialog open={profileOpen} onClose={() => setProfileOpen(false)}>
        <DialogTitle>My Profile</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="Username" margin="dense" value={username} disabled />
          <TextField fullWidth label="Role" margin="dense" value={role} disabled />
          <TextField fullWidth label="Full Name" margin="dense" value={profileForm.full_name}
            onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })} />
          <TextField fullWidth label="Email" type="email" margin="dense" value={profileForm.email}
            onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setProfileOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={saveProfile} disabled={profileSaving}>
            Save
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  )
}