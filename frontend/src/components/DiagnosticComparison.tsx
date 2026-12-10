import { useState } from 'react'
import type { Report } from '../types/features'
type Entry = { id: number; created: string; result: Report }
export default function DiagnosticComparison({ history }: { history: Entry[] }) {
  const [beforeId, setBeforeId] = useState('')
  const [afterId, setAfterId] = useState('')
  const before = history.find((h) => String(h.id) === beforeId) ?? history[1]
  const after = history.find((h) => String(h.id) === afterId) ?? history[0]
  if (history.length < 2)
    return (
      <section className="panel">
        <h2>Comparar diagnósticos</h2>
        <p>Faça pelo menos duas análises para comparar médias, picos e alertas.</p>
      </section>
    )
  return (
    <section className="panel">
      <h2>Comparar diagnósticos</h2>
      <div className="form-row" style={{ margin: '18px 0' }}>
        {[
          { label: 'Antes', value: String(before.id), change: setBeforeId },
          { label: 'Depois', value: String(after.id), change: setAfterId },
        ].map((f) => (
          <label className="form-field" key={f.label}>
            {f.label}
            <select value={f.value} onChange={(e) => f.change(e.target.value)}>
              {history.map((h) => (
                <option key={h.id} value={h.id}>
                  {new Date(h.created).toLocaleString('pt-BR')} · #{h.id}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Métrica</th>
              <th>Antes</th>
              <th>Depois</th>
              <th>Diferença</th>
            </tr>
          </thead>
          <tbody>
            {(['cpu', 'memory'] as const).flatMap((metric) =>
              (['average', 'maximum'] as const).map((stat) => (
                <tr key={metric + stat}>
                  <td>
                    {metric === 'cpu' ? 'CPU' : 'RAM'} {stat === 'average' ? 'média' : 'máxima'}
                  </td>
                  <td>{before.result[metric][stat]}%</td>
                  <td>{after.result[metric][stat]}%</td>
                  <td>{(after.result[metric][stat] - before.result[metric][stat]).toFixed(1)} p.p.</td>
                </tr>
              )),
            )}
          </tbody>
        </table>
      </div>
      <p>
        Janelas: {before.result.duration_seconds}s e {after.result.duration_seconds}s. Alertas:{' '}
        {before.result.alerts.length} → {after.result.alerts.length}. A diferença observada não prova
        causalidade; tarefas e limites podem ter mudado.
      </p>
    </section>
  )
}
