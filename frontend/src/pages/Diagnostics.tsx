import { useState } from 'react'
import { ScanLine, Download } from 'lucide-react'
import { api, bytes } from '../services/api'
import { usePoll } from '../hooks/usePoll'
import type { Report } from '../types/features'
import { JobStatus } from '../components/JobStatus'
import DiagnosticComparison from '../components/DiagnosticComparison'

export function ReportView({ report }: { report: Report }) {
  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' }))
    const link = document.createElement('a')
    link.href = url
    link.download = 'nexus-diagnostico.json'
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return (
    <div className="stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <span className="badge">RELATÓRIO CONCLUÍDO</span>
            <h3>Seu sistema durante a análise</h3>
            <p>
              {new Date(report.started).toLocaleString('pt-BR')} · {report.duration_seconds}s observados ·{' '}
              {report.sample_count} amostras
            </p>
          </div>
          <button className="secondary-button" onClick={download}>
            <Download size={15} /> Exportar JSON
          </button>
        </div>
        <div className="two-columns">
          <div className="summary-row">
            <span>CPU média / máxima</span>
            <strong>
              {report.cpu.average}% / {report.cpu.maximum}%
            </strong>
          </div>
          <div className="summary-row">
            <span>RAM média / máxima</span>
            <strong>
              {report.memory.average}% / {report.memory.maximum}%
            </strong>
          </div>
        </div>
      </section>
      {report.alerts.length ? (
        report.alerts.map((a, i) => (
          <section className="panel report warning" key={i}>
            <h3>{a.title}</h3>
            <p>{a.detail}</p>
          </section>
        ))
      ) : (
        <section className="panel report">
          <h3>Nenhum limite excedido na janela observada</h3>
          <p>Repita a análise durante a atividade que deseja investigar.</p>
        </section>
      )}
      <div className="two-columns">
        {[
          ['Maior CPU média', report.top_processes],
          ['Maior pico de memória', report.top_memory],
        ].map(([title, items]) => (
          <section className="panel" key={String(title)}>
            <h2>{String(title)}</h2>
            {(items as Report['top_processes']).map((p) => (
              <div className="summary-row" key={p.pid}>
                <span>
                  {p.name} <small>#{p.pid}</small>
                </span>
                <strong>
                  {title === 'Maior CPU média' ? `${p.cpu_average ?? '—'}%` : bytes(p.memory_maximum)}
                </strong>
              </div>
            ))}
          </section>
        ))}
      </div>
      <section className="panel">
        <h2>Como interpretar este relatório</h2>
        <p>{report.limitations}</p>
      </section>
    </div>
  )
}
export default function Diagnostics({ job, setJob }: { job: string | null; setJob: (id: string) => void }) {
  const [duration, setDuration] = useState(10)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [selected, setSelected] = useState<Report | null>(null)
  const { data: history, error: historyError } = usePoll<{ id: number; created: string; result: Report }[]>(
    '/diagnostics',
    5000,
  )
  async function analyze() {
    setBusy(true)
    setError('')
    setSelected(null)
    try {
      const next = await api<{ id: string }>('/diagnostics', { duration })
      setJob(next.id)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Entenda o desempenho do seu computador</h2>
            <p>Regras transparentes, métricas reais e recomendações contextualizadas. Sem IA generativa.</p>
          </div>
          <ScanLine color="#5ee0c0" />
        </div>
        <div className="form-row">
          <label className="form-field">
            Janela de análise
            <select value={duration} onChange={(e) => setDuration(Number(e.target.value))}>
              <option value={6}>6 segundos</option>
              <option value={10}>10 segundos</option>
              <option value={30}>30 segundos</option>
              <option value={60}>60 segundos</option>
            </select>
          </label>
          <button className="primary-button" disabled={busy} onClick={() => void analyze()}>
            <ScanLine size={16} /> Analisar meu computador
          </button>
        </div>
        <p>Uma análise por vez. A coleta pode levar até 2 segundos adicionais para completar a janela.</p>
      </section>
      {(error || historyError) && (
        <div className="notice error" role="alert">
          {error || historyError}
        </div>
      )}
      {selected ? (
        <ReportView report={selected} />
      ) : (
        job && <JobStatus<Report> id={job}>{(report) => <ReportView report={report} />}</JobStatus>
      )}
      <section className="panel">
        <h2>Histórico de diagnósticos</h2>
        {history?.length ? (
          history.map((h) => (
            <button className="history-button" key={h.id} onClick={() => setSelected(h.result)}>
              {new Date(h.created).toLocaleString('pt-BR')}{' '}
              <span className="muted">
                {' '}
                · {h.result.duration_seconds}s · {h.result.alerts.length} alertas
              </span>
            </button>
          ))
        ) : (
          <p>Nenhum diagnóstico salvo. Sua primeira análise aparecerá aqui.</p>
        )}
      </section>
      {history && <DiagnosticComparison history={history} />}
      {history && (
        <section className="panel">
          <h2>Histórico de alertas</h2>
          {history.flatMap((h) =>
            h.result.alerts.map((a, i) => (
              <div className="disk-row" key={`${h.id}-${i}`}>
                <strong>{a.title}</strong>
                <p>
                  {new Date(h.created).toLocaleString('pt-BR')} · {a.detail}
                </p>
              </div>
            )),
          )}
          {!history.some((h) => h.result.alerts.length) && (
            <p>Nenhum alerta registrado nas análises disponíveis.</p>
          )}
        </section>
      )}
    </div>
  )
}
