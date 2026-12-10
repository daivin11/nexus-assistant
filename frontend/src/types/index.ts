export type Process = { pid: number; name: string; cpu_percent: number | null; memory_bytes: number }
export type Disk = { mount: string; total: number; used: number; free: number; percent: number }
export type System = {
  system_info: { os: string; release: string; version: string; architecture: string }
  nexus: { cpu_percent: number | null; memory_bytes: number | null; collection_ms: number }
  alerts: { metric: string; observed: number; threshold: number; detail: string }[]
  timestamp: string
  cpu: { percent: number | null; physical: number | null; logical: number }
  memory: { total: number; used: number; available: number; percent: number }
  disks: Disk[]
  process_count: number
  uptime_seconds: number
  collector_error: boolean
  stale: boolean
  history: { timestamp: string; cpu: number | null; memory: number }[]
}
export type ProcessList = { items: Process[]; total: number; timestamp: string }
