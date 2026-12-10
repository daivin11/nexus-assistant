import { useState } from 'react'
import { usePoll } from '../hooks/usePoll'
import { api } from '../services/api'
import type { AutomationResult } from '../types/features'
type Pending = { id: string; routine: string; targets: string[]; source: string }
export default function ActionReview() {
  const { data } = usePoll<Pending[]>('/actions')
  const [handled, setHandled] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<AutomationResult | null>(null)
  const [error, setError] = useState('')
  async function respond(item: Pending, confirm: boolean) {
    setBusy(true)
    setError('')
    try {
      setResult(
        await api<AutomationResult>(
          `/actions/${item.id}/${confirm ? 'confirm' : 'cancel'}`,
          confirm ? { confirmed: true } : {},
        ),
      )
      setHandled((old) => [...old.slice(-20), item.id])
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  const pending = data?.filter((p) => !handled.includes(p.id)) ?? []
  if (!pending.length && !result && !error) return null
  return (
    <section className="panel action-review" aria-label="Revisão de ações">
      <h2>Ações autorizadas por você</h2>
      {pending.map((item) => (
        <div key={item.id}>
          <h3>Confirmar: {item.routine}</h3>
          <p>
            Origem: {item.source}. Estes destinos serão abertos nesta ordem. A solicitação expira em 2
            minutos.
          </p>
          <ol className="results-list">
            {item.targets.map((target, i) => (
              <li key={i}>{target}</li>
            ))}
          </ol>
          <div className="form-row">
            <button disabled={busy} className="primary-button" onClick={() => void respond(item, true)}>
              Confirmar execução
            </button>
            <button disabled={busy} className="secondary-button" onClick={() => void respond(item, false)}>
              Cancelar
            </button>
          </div>
        </div>
      ))}
      {result && (
        <div role="status">
          <h3>{result.message}</h3>
          {result.items?.map((step, i) => (
            <p key={i}>
              {step.ok ? '✓' : '!'} {step.target}: {step.message}
            </p>
          ))}
          <button className="text-button" onClick={() => setResult(null)}>
            Dispensar resultado
          </button>
        </div>
      )}
      {error && (
        <p className="error" role="alert">
          {error}
          <button className="text-button" onClick={() => setError('')}>
            Dispensar
          </button>
        </p>
      )}
    </section>
  )
}
