import { useState } from 'react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../services/api'
import { usePoll } from '../hooks/usePoll'

type Session = {
  id: string
  name: string
  context: string
  status: string
  started: string
  baseline: { cpu: number; memory: number }
  elapsed_seconds?: number
  sample_count?: number
  events: { text: string; seconds: number }[]
  timeline: { seconds: number; cpu: number | null; memory: number }[]
  report?: {
    cpu: { average: number; maximum: number }
    memory: { average: number; maximum: number }
    sample_count: number
    alerts: { title: string; detail: string }[]
  } | null
  warning?: string
}
type State = { active: Session | null; history: Session[]; error: string | null; ready: boolean }
const percent = (v: number) => `${v.toFixed(1)}%`

export default function Activities() {
  const { data, error } = usePoll<State>('/activities')
  const [name, setName] = useState('Build do projeto')
  const [context, setContext] = useState('')
  const [marker, setMarker] = useState('')
  const [selected, setSelected] = useState('')
  const [comparison, setComparison] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [local, setLocal] = useState<Session | null>(null)
  const active = data?.active
  const shown =
    (selected ? (data?.history.find((s) => s.id === selected) ?? local) : (active ?? data?.history[0])) ??
    local
  const other = data?.history.find(
    (s) =>
      s.id === comparison &&
      s.id !== shown?.id &&
      s.name.toLocaleLowerCase() === shown?.name.toLocaleLowerCase(),
  )
  async function run(action: () => Promise<void>) {
    setBusy(true)
    setMessage('')
    try {
      await action()
    } catch (e) {
      setMessage(e instanceof Error ? e.message : 'Falha na operação.')
    } finally {
      setBusy(false)
    }
  }
  function download(s: Session) {
    const url = URL.createObjectURL(new Blob([JSON.stringify(s, null, 2)], { type: 'application/json' }))
    const a = document.createElement('a')
    a.href = url
    a.download = `nexus-sessao-${s.id}.json`
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return (
    <div className="page-stack activities-page">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Sessões por atividade</h2>
            <p>Registre o que você fez e compare o consumo do computador entre execuções.</p>
          </div>
          <span className="badge">LOCAL · SEM WEBCAM</span>
        </div>
        <p>
          1. Inicie antes da tarefa. 2. Marque os acontecimentos. 3. Encerre e repita nas mesmas condições.
        </p>
        {!active ? (
          <form
            onSubmit={(e) => {
              e.preventDefault()
              void run(async () => {
                const s = await api<Session>('/activities', { name, context })
                setLocal(s)
                setSelected('')
                setComparison('')
                setMessage('Sessão iniciada. Execute sua atividade normalmente.')
              })
            }}
            className="activity-form"
          >
            <label>
              Nome da atividade
              <input required maxLength={80} value={name} onChange={(e) => setName(e.target.value)} />
            </label>
            <label>
              Contexto desta execução
              <textarea
                maxLength={500}
                placeholder="Ex.: mesmo projeto, navegador aberto, primeiro build sem cache"
                value={context}
                onChange={(e) => setContext(e.target.value)}
              />
            </label>
            <button className="primary-button" disabled={busy || !data?.ready || !!error}>
              Iniciar sessão
            </button>
            {!data?.ready && <p role="status">Aguardando uma medição válida de CPU…</p>}
          </form>
        ) : (
          <div className="activity-form">
            <p role="status">
              <strong>Gravando: {active.name}</strong> · {active.elapsed_seconds?.toFixed(0)}s ·{' '}
              {active.sample_count} amostras
            </p>
            <form
              onSubmit={(e) => {
                e.preventDefault()
                void run(async () => {
                  await api(`/activities/${active.id}/markers`, { text: marker })
                  setMarker('')
                  setMessage('Marcador registrado.')
                })
              }}
            >
              <label>
                Marcador de evento
                <input
                  required
                  maxLength={160}
                  value={marker}
                  placeholder="Ex.: iniciei o build"
                  onChange={(e) => setMarker(e.target.value)}
                />
              </label>
              <button className="secondary-button" disabled={busy}>
                Marcar evento
              </button>
            </form>
            <button
              className="primary-button"
              disabled={busy}
              onClick={() =>
                void run(async () => {
                  const s = await api<Session>(`/activities/${active.id}/finish`, {})
                  setLocal(s)
                  setSelected(s.id)
                  setMessage('Sessão encerrada e salva neste computador.')
                })
              }
            >
              Encerrar sessão
            </button>
            <button className="text-button" onClick={() => setSelected('')}>
              Ver sessão em andamento
            </button>
          </div>
        )}
        <p className="muted">
          Limite: 30 minutos e 100 marcadores. Últimas 30 sessões armazenadas localmente. A gravação continua
          ao trocar de página.
        </p>
        {(message || error || data?.error) && (
          <p role="status" className="notice">
            {error || data?.error || message}
          </p>
        )}
      </section>
      <section className="panel activity-form">
        <h2>Histórico e comparação</h2>
        <label>
          Sessão exibida
          <select
            value={selected}
            onChange={(e) => {
              setSelected(e.target.value)
              setComparison('')
            }}
          >
            <option value="">{active ? 'Em andamento' : 'Mais recente'}</option>
            {data?.history.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name} · {new Date(s.started).toLocaleString('pt-BR')}
                {s.status === 'interrupted' ? ' · interrompida' : ''}
              </option>
            ))}
          </select>
        </label>
        {!shown && <p>Inicie sua primeira sessão para criar uma referência.</p>}
        {shown && (
          <>
            <div className="panel-heading">
              <div>
                <h3>{shown.name}</h3>
                <p>{shown.context || 'Sem contexto adicional.'}</p>
              </div>
              <button className="secondary-button" onClick={() => download(shown)}>
                Exportar sessão JSON
              </button>
            </div>
            <p>
              Base inicial: CPU {percent(shown.baseline.cpu)} · RAM {percent(shown.baseline.memory)}.{' '}
              {shown.status === 'interrupted' ? 'Sessão interrompida.' : ''}
            </p>
            <div className="chart" aria-label="Gráfico de CPU e memória da sessão">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={shown.timeline} margin={{ left: 0, right: 12 }}>
                  <CartesianGrid stroke="#252d39" vertical={false} />
                  <XAxis dataKey="seconds" unit="s" />
                  <YAxis domain={[0, 100]} unit="%" />
                  <Tooltip contentStyle={{ background: '#171e29', borderColor: '#303b4a' }} />
                  <Area
                    dataKey="cpu"
                    name="CPU %"
                    stroke="#5ee0c0"
                    fill="#5ee0c020"
                    isAnimationActive={false}
                  />
                  <Area
                    dataKey="memory"
                    name="RAM %"
                    stroke="#77aafb"
                    fill="transparent"
                    isAnimationActive={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
            <h3>Eventos registrados</h3>
            <ul className="results-list">
              {shown.events.map((event, i) => (
                <li key={i}>
                  <strong>{event.seconds}s</strong> — {event.text}
                </li>
              ))}
            </ul>
            {!shown.events.length && <p>Nenhum marcador registrado.</p>}
            {shown.report ? (
              <>
                <p>
                  <strong>CPU média: {percent(shown.report.cpu.average)}</strong> · pico{' '}
                  {percent(shown.report.cpu.maximum)} · RAM média {percent(shown.report.memory.average)} ·
                  pico {percent(shown.report.memory.maximum)}
                </p>
                <p>
                  Variação em relação à base inicial: CPU{' '}
                  {(shown.report.cpu.average - shown.baseline.cpu).toFixed(1)} p.p. · RAM{' '}
                  {(shown.report.memory.average - shown.baseline.memory).toFixed(1)} p.p.
                </p>
                {shown.report.alerts.map((a, i) => (
                  <div className="notice" key={i}>
                    <strong>{a.title}</strong>
                    <p>{a.detail}</p>
                  </div>
                ))}
                {!shown.report.alerts.length && (
                  <p>
                    Nenhum limite configurado foi ultrapassado nas amostras coletadas. Isso não garante
                    ausência de problemas.
                  </p>
                )}
                <label>
                  Comparar com outra execução desta atividade
                  <select value={comparison} onChange={(e) => setComparison(e.target.value)}>
                    <option value="">Selecione uma sessão</option>
                    {data?.history
                      .filter(
                        (s) =>
                          s.id !== shown.id &&
                          s.name.toLocaleLowerCase() === shown.name.toLocaleLowerCase() &&
                          s.report &&
                          s.status === 'completed',
                      )
                      .map((s) => (
                        <option key={s.id} value={s.id}>
                          {new Date(s.started).toLocaleString('pt-BR')} · {s.context || 'sem contexto'}
                        </option>
                      ))}
                  </select>
                </label>
                {other?.report && (
                  <div className="table-scroll">
                    <table aria-label="Comparação de sessões">
                      <thead>
                        <tr>
                          <th>Métrica</th>
                          <th>Exibida</th>
                          <th>Referência</th>
                          <th>Diferença</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(['cpu', 'memory'] as const).map((k) => (
                          <tr key={k}>
                            <td>{k === 'cpu' ? 'CPU média' : 'RAM média'}</td>
                            <td>{percent(shown.report![k].average)}</td>
                            <td>{percent(other.report![k].average)}</td>
                            <td>{(shown.report![k].average - other.report![k].average).toFixed(1)} p.p.</td>
                          </tr>
                        ))}
                        <tr>
                          <td>Duração registrada</td>
                          <td>{shown.elapsed_seconds}s</td>
                          <td>{other.elapsed_seconds}s</td>
                          <td>Verifique condições equivalentes</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                )}
              </>
            ) : (
              <p>
                {shown.status === 'recording'
                  ? 'O relatório será calculado ao encerrar.'
                  : 'Amostras insuficientes para o relatório. Grave por pelo menos 10 segundos e tente novamente.'}
              </p>
            )}
            <p className="muted">
              {shown.warning || 'Medições do computador inteiro. Marcadores não comprovam causalidade.'}{' '}
              Compare a mesma tarefa, duração, cache e aplicativos abertos. Menor uso de CPU não significa
              necessariamente melhor desempenho.
            </p>
          </>
        )}
      </section>
    </div>
  )
}
