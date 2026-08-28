import { useConfigStore } from '../store/config'

export function formatDate(value: string | null | undefined, fallback = '—'): string {
  if (!value) return fallback
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return fallback
  const tz = useConfigStore.getState().timezone || 'UTC'
  return d.toLocaleString('en-CA', {
    timeZone: tz,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}
