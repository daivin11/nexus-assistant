import type { Process } from './index'
export type Report = {
  id?: number
  started: string
  finished: string
  duration_seconds: number
  sample_count: number
  cpu: { average: number; maximum: number }
  memory: { average: number; maximum: number }
  alerts: { code: string; title: string; detail: string }[]
  top_processes: {
    pid: number
    name: string
    cpu_average: number | null
    memory_maximum: number
    samples: number
  }[]
  top_memory: Report['top_processes']
  limitations: string
}
export type Job<T> = {
  id: string
  status: 'running' | 'completed' | 'failed'
  result: T | null
  error: string | null
}
export type Thresholds = { cpu: number; memory: number; disk_free: number; sustained_seconds: number }
export type SettingsData = {
  ollama: { enabled: boolean; model: string }
  gesture_enabled: boolean
  file_history_enabled: boolean
  thresholds: Thresholds
  roots: string[]
  applications: string[]
  websites: Record<string, string>
  tasks: string[]
  interval_seconds: number
  retention: number
}
export type AutomationResult = { message: string; items: { target: string; ok: boolean; message: string }[] }
export type ChatResult = {
  source?: 'system' | 'ollama'
  notice?: string
  message: string
  job?: { id: string }
  processes?: Process[]
  items?: AutomationResult['items']
}
export type FilesReport = {
  root: string
  file_count: number
  total_bytes: number
  extensions: Record<string, number>
  largest: { path: string; size: number }[]
  duplicates: { size: number; files: string[] }[]
  duplicate_groups: number
  skipped: number
  unhashed: number
  partial: boolean
  duration_seconds: number
  limitations: string
}
