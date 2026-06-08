import { create } from 'zustand'

export type NotificationSeverity = 'success' | 'error' | 'info' | 'warning'

export interface Notification {
  id: string
  message: string
  severity: NotificationSeverity
}

interface NotificationState {
  notifications: Notification[]
  enqueue: (message: string, severity?: NotificationSeverity) => void
  close: (id: string) => void
}

let nextId = 1

export const useNotificationStore = create<NotificationState>((set) => ({
  notifications: [],
  enqueue: (message, severity = 'info') => {
    const id = String(nextId++)
    set((state) => ({
      notifications: [...state.notifications, { id, message, severity }],
    }))
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
      set((state) => ({
        notifications: state.notifications.filter((n) => n.id !== id),
      }))
    }, 5000)
  },
  close: (id) =>
    set((state) => ({
      notifications: state.notifications.filter((n) => n.id !== id),
    })),
}))
