import { create } from 'zustand'
import api from '../api/client'
import { useAuthStore } from './auth'
import { useNotificationStore } from './notifications'

export interface TaskProgress {
  id: number
  type: string
  progress: number
  message: string
  status: string
  step?: string | null
}

interface TaskState {
  activeTasks: Record<number, TaskProgress>
  subscribe: (taskId: number, taskType: string) => void
  unsubscribe: (taskId: number) => void
  removeTask: (taskId: number) => void
  _updateTask: (taskId: number, data: Partial<TaskProgress>) => void
}

const _eventSources: Record<number, EventSource> = {}

function _rehydrate() {
  api.get('/tasks?status=running').then((res) => {
    const tasks: any[] = res.data
    for (const task of tasks) {
      useTaskStore.getState().subscribe(task.id, task.task_type || 'unknown')
    }
  }).catch(() => {})
}

export const useTaskStore = create<TaskState>((set, get) => ({
  activeTasks: {},

  _updateTask: (taskId, data) => {
    set((state) => ({
      activeTasks: {
        ...state.activeTasks,
        [taskId]: { ...state.activeTasks[taskId], ...data },
      },
    }))
  },

  subscribe: (taskId, taskType) => {
    if (_eventSources[taskId]) return

    set((state) => ({
      activeTasks: {
        ...state.activeTasks,
        [taskId]: { id: taskId, type: taskType, progress: 0, message: 'Starting...', status: 'pending' },
      },
    }))

    const token = useAuthStore.getState().token || ''
    const es = new EventSource(`/api/tasks/${taskId}/stream?token=${token}`)
    _eventSources[taskId] = es

    es.onmessage = (event) => {
      const data = JSON.parse(event.data)
      get()._updateTask(taskId, {
        progress: data.progress,
        message: data.message || '',
        status: data.status,
        step: data.step,
      })
      if (data.status === 'succeeded' || data.status === 'failed') {
        const enqueue = useNotificationStore.getState().enqueue
        const severity = data.status === 'succeeded' ? 'success' : 'error'
        const msg = data.status === 'succeeded'
          ? `${taskType === 'fetch' ? 'Fetch' : taskType === 'push' || taskType === 'force_update' ? 'Push' : taskType === 'bogon_sync' ? 'Bogon sync' : 'Task'} complete`
          : `${taskType === 'fetch' ? 'Fetch' : taskType === 'push' || taskType === 'force_update' ? 'Push' : taskType === 'bogon_sync' ? 'Bogon sync' : 'Task'} failed: ${data.error || 'Unknown error'}`
        enqueue(msg, severity)
        es.close()
        delete _eventSources[taskId]
        setTimeout(() => get().removeTask(taskId), 2000)
      }
    }

    es.onerror = () => {
      es.close()
      delete _eventSources[taskId]
    }
  },

  unsubscribe: (taskId) => {
    if (_eventSources[taskId]) {
      _eventSources[taskId].close()
      delete _eventSources[taskId]
    }
  },

  removeTask: (taskId) => {
    get().unsubscribe(taskId)
    set((state) => {
      const { [taskId]: _, ...rest } = state.activeTasks
      return { activeTasks: rest }
    })
  },
}))

const initialToken = useAuthStore.getState().token
if (initialToken) {
  _rehydrate()
}

useAuthStore.subscribe((state, prevState) => {
  if (!prevState.token && state.token) {
    _rehydrate()
  } else if (prevState.token && !state.token) {
    for (const taskId of Object.keys(_eventSources)) {
      _eventSources[Number(taskId)]?.close()
      delete _eventSources[Number(taskId)]
    }
    useTaskStore.setState({ activeTasks: {} })
  }
})