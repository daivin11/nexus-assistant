import { useState } from 'react'
import { FolderSearch, FolderOpen } from 'lucide-react'
import { api, bytes } from '../services/api'
import { usePoll } from '../hooks/usePoll'
import { JobStatus } from '../components/JobStatus'
import type { FilesReport, SettingsData } from '../types/features'
function Result({ result }: { result: FilesReport }) {
  const [message, setMessage] = useState('')
  async function open(relative: string) {
    try {
      const response = await api<{ message: string }>('/files/location', { root: result.root, relative })
      setMessage(response.message)
    } catch (e) {
      setMessage((e as Error).message)
    }
  }
  return (
    <div className="stack">
      <section className="panel">
        <span className="badge">{result.partial ? 'ANÁLISE PARCIAL' : 'ANÁLISE CONCLUÍDA'}</span>
        <h3>
          {result.file_count.toLocaleString('pt-BR')} arquivos · {bytes(result.total_bytes)}
        </h3>
        <p>
          {result.root} · {result.duration_seconds}s · {result.skipped} itens ignorados · {result.unhashed}{' '}
          candidatos sem hash
        </p>
        <p>{result.limitations}</p>
      </section>
      <div className="two-columns">
        <section className="panel">
          <h2>Extensões mais comuns</h2>
          {Object.entries(result.extensions)
            .slice(0, 12)
            .map(([ext, count]) => (
              <div className="summary-row" key={ext}>
                <span>{ext}</span>
                <strong>{count} arquivos</strong>
              </div>
            ))}
        </section>
        <section className="panel">
          <h2>Possíveis duplicados</h2>
          <p>{result.duplicate_groups} grupos com SHA-256 idêntico. Até 100 exibidos.</p>
          {result.duplicates.map((group, i) => (
            <div key={i}>
              <strong className="mono">{bytes(group.size)} por arquivo</strong>
              <ul className="results-list">
                {group.files.map((f) => (
                  <li className="file-path" key={f}>
                    {f}
                  </li>
                ))}
              </ul>
            </div>
          ))}
          {!result.duplicates.length && <p>Nenhum duplicado encontrado entre os arquivos comparados.</p>}
        </section>
      </div>
      <section className="panel">
        <h2>Maiores arquivos</h2>
        {message && <p role="status">{message}</p>}
        {result.largest.map((f) => (
          <div className="summary-row" key={f.path}>
            <span className="file-path">{f.path}</span>
            <div className="form-row">
              <strong>{bytes(f.size)}</strong>
              <button
                className="secondary-button"
                onClick={() => void open(f.path)}
                aria-label={`Abrir localização de ${f.path}`}
              >
                <FolderOpen size={14} />
              </button>
            </div>
          </div>
        ))}
      </section>
    </div>
  )
}
export default function Files({ job, setJob }: { job: string | null; setJob: (id: string) => void }) {
  const { data, error } = usePoll<SettingsData>('/settings', 10000)
  const [root, setRoot] = useState('')
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const [saveHistory, setSaveHistory] = useState(false)
  const { data: history } = usePoll<
    {
      id: number
      created: string
      result: { root: string; file_count: number; total_bytes: number; partial: boolean }
    }[]
  >('/files/history', 5000)
  const selected = root || data?.roots[0] || ''
  async function scan() {
    setBusy(true)
    setFailure('')
    try {
      const response = await api<{ id: string }>('/files/analyze', {
        root: selected,
        save_history: saveHistory,
      })
      setJob(response.id)
    } catch (e) {
      setFailure((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Conheça o que ocupa seu espaço</h2>
            <p>Analise apenas pastas que você autorizou. Nenhum arquivo será movido ou excluído.</p>
          </div>
          <FolderSearch color="#5ee0c0" />
        </div>
        {data?.roots.length ? (
          <div className="form-row">
            <label className="form-field">
              Pasta autorizada
              <select value={selected} onChange={(e) => setRoot(e.target.value)}>
                {data.roots.map((r) => (
                  <option key={r}>{r}</option>
                ))}
              </select>
            </label>
            <button className="primary-button" disabled={busy} onClick={() => void scan()}>
              <FolderSearch size={16} /> Analisar pasta
            </button>
          </div>
        ) : (
          <div className="empty">
            Nenhuma pasta autorizada.
            <p>
              Adicione uma raiz em <code>config.local.json</code> seguindo o README e reinicie o backend.
            </p>
          </div>
        )}
      </section>
      {(error || failure) && (
        <div className="notice error" role="alert">
          {error || failure}
        </div>
      )}
      {job && <JobStatus<FilesReport> id={job}>{(result) => <Result result={result} />}</JobStatus>}
      {data?.file_history_enabled && (
        <label className="form-row">
          <input type="checkbox" checked={saveHistory} onChange={(e) => setSaveHistory(e.target.checked)} />
          Salvar resumo da próxima análise (sem nomes de arquivos)
        </label>
      )}
      <section className="panel">
        <h2>Histórico resumido de arquivos</h2>
        {history?.length ? (
          history.map((h) => (
            <div className="summary-row" key={h.id}>
              <span>
                {h.result.root} · {new Date(h.created).toLocaleString('pt-BR')}
              </span>
              <span>
                {h.result.file_count} arquivos · {bytes(h.result.total_bytes)}{' '}
                {h.result.partial ? '· parcial' : ''}
              </span>
            </div>
          ))
        ) : (
          <p>Nenhum resumo salvo. O histórico é opcional e começa desativado.</p>
        )}
      </section>
    </div>
  )
}
