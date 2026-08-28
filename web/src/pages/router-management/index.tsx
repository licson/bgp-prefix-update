import { useState } from 'react'
import { Box, Typography, Tabs, Tab } from '@mui/material'
import RoutersTab from './RoutersTab'
import DeviceGroupsTab from './DeviceGroupsTab'

interface TabPanelProps {
  children: React.ReactNode
  index: number
  value: number
}

function TabPanel({ children, value, index }: TabPanelProps) {
  if (value !== index) return null
  return <Box sx={{ pt: 2 }}>{children}</Box>
}

export default function RouterManagement() {
  const [tab, setTab] = useState(0)

  return (
    <Box>
      <Typography variant="pageTitle" gutterBottom>Router Management</Typography>
      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)}>
          <Tab label="Routers" />
          <Tab label="Device Groups" />
        </Tabs>
      </Box>
      <TabPanel value={tab} index={0}>
        <RoutersTab />
      </TabPanel>
      <TabPanel value={tab} index={1}>
        <DeviceGroupsTab />
      </TabPanel>
    </Box>
  )
}