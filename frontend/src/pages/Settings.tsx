import { useState } from 'react'
import { Save, ShieldCheck } from 'lucide-react'
import { api } from '../services/api'
import { usePoll } from '../hooks/usePoll'
import type { Thresholds, SettingsData } from '../types/features'
function SettingsForm({ data }: { data: SettingsData }) {
  const [values, setValues] = useState<Thresholds>(data.thresholds)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const fields: { key: keyof Thresholds; label: string; min: number; max: number }[] = [
    { key: 'cpu', label: 'CPU elevada (%)', min: 10, max: 100 },
    { key: 'memory', label: 'RAM elevada (%)', min: 10, max: 100 },
    { key: 'disk_free', label: 'Espaço livre mínimo (%)', min: 1, max: 50 },
    { key: 'sustained_seconds', label: 'CPU sustentada (segundos)', min: 2, max: 60 },
  ]
  async function save() {
    setBusy(true)
    setMessage('')
    try {
      const result = await api<{ message: string }>('/settings', values, 'PUT')
      setMessage(result.message)
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="stack">
      <form
        className="panel"
        onSubmit={(e) => {
          e.preventDefault()
          void save()
        }}
      >
        <h2>Limites do diagnóstico</h2>
        <p>
          Aplicados às próximas análises. Escolha uma janela de coleta maior que o período de CPU sustentada.
        </p>
        <div className="form-row" style={{ margin: '22px 0' }}>
          {fields.map((f) => (
            <label className="form-field" key={f.key}>
              {f.label}
              <input
                required
                type="number"
                min={f.min}
                max={f.max}
                value={values[f.key]}
                onChange={(e) => setValues({ ...values, [f.key]: Number(e.target.value) })}
              />
            </label>
          ))}
        </div>
        <button className="primary-button" disabled={busy}>
          <Save size={15} />
          Salvar limites
        </button>
        {message && <p role="status">{message}</p>}
      </form>
      <section className="panel">
        <div className="panel-heading">
          <h2>Privacidade e autorizações</h2>
          <ShieldCheck color="#5ee0c0" />
        </div>
        <p>
          Backend em 127.0.0.1:8000. Token aleatório por sessão. Nenhuma integração de IA externa; Ollama
          local é opcional.
        </p>
        <div className="summary-row">
          <span>Coleta</span>
          <strong>A cada {data.interval_seconds}s</strong>
        </div>
        <div className="summary-row">
          <span>Retenção</span>
          <strong>Até {data.retention} relatórios e execuções</strong>
        </div>
        <p>Pastas autorizadas: {data.roots.join(', ') || 'nenhuma'}</p>
        <p>Aplicativos autorizados: {data.applications.join(', ') || 'nenhum'}</p>
        <p>Sites cadastrados: {Object.keys(data.websites).join(', ')}</p>
        <p>
          Edite <code>config.local.json</code> e reinicie para alterar autorizações, rotinas e tarefas. As
          autorizações não podem ser ampliadas pelo chat.
        </p>
      </section>
      <section className="panel">
        <h2>Lista de tarefas local</h2>
        {data.tasks.length ? (
          <ul className="results-list">
            {data.tasks.map((task, i) => (
              <li key={i}>{task}</li>
            ))}
          </ul>
        ) : (
          <p>Adicione tarefas à lista “tasks” no arquivo de configuração.</p>
        )}
      </section>
      <section className="panel">
        <h2>Integrações opcionais</h2>
        <p>
          Ollama:{' '}
          {data.ollama.enabled
            ? `habilitado · ${data.ollama.model || 'modelo não selecionado'}`
            : 'desativado — modo de regras ativo'}
          .
        </p>
        <p>
          Histórico resumido de arquivos:{' '}
          {data.file_history_enabled ? 'disponível mediante seleção na análise' : 'desativado'}.
        </p>
        <p>
          Ative no arquivo local de configuração. Nenhum modelo é baixado automaticamente. Consulte README e
          as instruções de execução no README. O NEXUS não precisa de webcam.
        </p>
      </section>
    </div>
  )
}
export default function Settings() {
  const { data, error } = usePoll<SettingsData>('/settings', 10000)
  return error ? (
    <div className="notice error" role="alert">
      {error}
    </div>
  ) : data ? (
    <SettingsForm data={data} />
  ) : (
    <p>Carregando configurações…</p>
  )
}
