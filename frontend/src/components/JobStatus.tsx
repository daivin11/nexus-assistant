import { Activity } from 'lucide-react'
import { usePoll } from '../hooks/usePoll'
import type { Job } from '../types/features'
import type { ReactNode } from 'react'
export function JobStatus<T>({ id, children }: { id: string; children: (result: T) => ReactNode }) {
  const { data, error } = usePoll<Job<T>>(`/jobs/${id}`, 2000, true)
  if (error)
    return (
      <div className="notice error" role="alert">
        {error}
      </div>
    )
  if (data?.status === 'failed')
    return (
      <div className="notice error" role="alert">
        {data.error}
      </div>
    )
  if (data?.status === 'completed' && data.result) return <>{children(data.result)}</>
  return (
    <div className="panel form-row" role="status">
      <Activity size={20} color="#5ee0c0" />
      <div>
        <h2>Operação em andamento</h2>
        <p>Coletando dados reais. Você pode continuar usando o painel.</p>
      </div>
    </div>
  )
}
