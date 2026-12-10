import { useEffect, useState } from 'react'
import { api } from '../services/api'
export function usePoll<T>(path: string | null, interval = 2000, stopOnJobEnd = false) {
  const [state, setState] = useState<{ path: string | null; data: T | null; error: string }>({
    path: null,
    data: null,
    error: '',
  })
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    async function update() {
      if (!document.hidden) {
        try {
          const next = await api<T>(path!, undefined, 'GET', controller.signal)
          if (!controller.signal.aborted) setState({ path, data: next, error: '' })
          if (stopOnJobEnd && ['completed', 'failed'].includes((next as { status?: string }).status ?? ''))
            return
        } catch (e) {
          if (!controller.signal.aborted)
            setState((old) => ({
              path,
              data: old.path === path ? old.data : null,
              error: (e as Error).message,
            }))
        }
      }
      if (!controller.signal.aborted) timer = setTimeout(update, interval)
    }
    void update()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [path, interval, stopOnJobEnd])
  return state.path === path ? { data: state.data, error: state.error } : { data: null, error: '' }
}
