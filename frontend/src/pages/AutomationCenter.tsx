import { useState } from 'react'
import { Code2, BookOpen, Zap, Play } from 'lucide-react'
import { usePoll } from '../hooks/usePoll'
import { api } from '../services/api'
import type { AutomationResult } from '../types/features'
import RoutineEditor from '../components/RoutineEditor'
type Routines = {
  items: {
    id: string
    name: string
    description: string
    targets: string[]
    available: boolean
    problems: string[]
  }[]
  catalog: string[]
  history: { id: number; created: string; result: { routine: string; ok: boolean } }[]
}
const labels: Record<string, string> = {
  development: 'Modo Desenvolvimento',
  study: 'Modo Estudos',
  productivity: 'Modo Produtividade',
  work: 'Modo Trabalho',
}
export default function AutomationCenter() {
  const { data, error } = usePoll<Routines>('/automations', 5000)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<AutomationResult | null>(null)
  const [failure, setFailure] = useState('')
  async function run(key: string) {
    setBusy(true)
    setFailure('')
    setResult(null)
    try {
      setResult(await api<AutomationResult>(`/automations/${encodeURIComponent(key)}`, {}))
    } catch (e) {
      setFailure((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="stack">
      <section className="panel">
        <h2>Seu ambiente, pronto para começar</h2>
        <p>
          Revise os destinos abaixo. Ao executar, o NEXUS abre somente aplicativos, sites e pastas cadastrados
          em <code>config.local.json</code>. Nenhuma rotina executa scripts.
        </p>
      </section>
      {(error || failure) && (
        <div className="notice error" role="alert">
          {error || failure}
        </div>
      )}
      <div className="routine-grid">
        {data?.items.map((r) => {
          const Icon = r.id === 'development' ? Code2 : r.id === 'study' ? BookOpen : Zap
          return (
            <section className="panel" key={r.id}>
              <div className="routine-icon">
                <Icon size={24} />
              </div>
              <h3>{labels[r.id] ?? r.name}</h3>
              <p>{r.description}</p>
              <ul className="results-list">
                {r.targets.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ul>
              {r.problems.map((p) => (
                <p className="error" key={p}>
                  {p}
                </p>
              ))}
              <button
                className="primary-button"
                style={{ marginTop: 18 }}
                disabled={busy || !r.available}
                onClick={() => void run(r.id)}
              >
                <Play size={14} />
                {r.available ? 'Executar rotina' : 'Configuração necessária'}
              </button>
            </section>
          )
        })}
      </div>
      {result && (
        <section className="panel" role="status">
          <h2>{result.message}</h2>
          {result.items?.map((item) => (
            <p key={item.target}>
              {item.ok ? '✓' : '!'} {item.target} — {item.message}
            </p>
          ))}
        </section>
      )}
      <section className="panel">
        <h2>Histórico de execuções</h2>
        {data?.history.length ? (
          data.history.map((h) => (
            <div className="summary-row" key={h.id}>
              <span>{labels[h.result.routine] ?? h.result.routine}</span>
              <span>
                {new Date(h.created).toLocaleString('pt-BR')} · {h.result.ok ? 'Solicitada' : 'Falha'}
              </span>
            </div>
          ))
        ) : (
          <p>Nenhuma rotina executada.</p>
        )}
      </section>
      {data && <RoutineEditor catalog={data.catalog} />}
    </div>
  )
}
