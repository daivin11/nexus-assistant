import { useState } from 'react'
import { api } from '../services/api'
export default function RoutineEditor({ catalog }: { catalog: string[] }) {
  const [id, setId] = useState('')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [actions, setActions] = useState<string[]>([])
  const [selected, setSelected] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  async function save() {
    setBusy(true)
    setMessage('')
    try {
      const result = await api<{ message: string }>(
        `/routines/${encodeURIComponent(id)}`,
        { id, name, description, actions },
        'PUT',
      )
      setMessage(result.message)
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <form
      className="panel"
      onSubmit={(e) => {
        e.preventDefault()
        void save()
      }}
    >
      <h2>Criar ou atualizar rotina</h2>
      <p>
        Selecione ações do catálogo já autorizado. A ordem abaixo será preservada. Usar o mesmo identificador
        atualiza a rotina.
      </p>
      <div className="form-row">
        <label className="form-field">
          Identificador
          <input
            required
            pattern="[a-z][a-z0-9-]{0,39}"
            value={id}
            onChange={(e) => setId(e.target.value)}
            placeholder="minha-rotina"
          />
        </label>
        <label className="form-field">
          Nome
          <input required maxLength={60} value={name} onChange={(e) => setName(e.target.value)} />
        </label>
        <label className="form-field">
          Descrição
          <input maxLength={200} value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>
      </div>
      <div className="form-row" style={{ marginTop: 16 }}>
        <label className="form-field">
          Ação autorizada
          <select
            aria-label="Ação autorizada"
            value={selected || catalog[0] || ''}
            onChange={(e) => setSelected(e.target.value)}
          >
            {catalog.map((a) => (
              <option key={a}>{a}</option>
            ))}
          </select>
        </label>
        <button
          type="button"
          className="secondary-button"
          disabled={actions.length >= 10 || !catalog.length}
          onClick={() => setActions([...actions, selected || catalog[0]])}
        >
          Adicionar etapa
        </button>
      </div>
      <ol className="results-list">
        {actions.map((a, i) => (
          <li key={i}>
            {a}{' '}
            <button
              type="button"
              className="text-button inline-button"
              onClick={() => setActions(actions.filter((_, j) => j !== i))}
            >
              Remover etapa {i + 1}
            </button>
          </li>
        ))}
      </ol>
      <button className="primary-button" disabled={busy || !actions.length}>
        Salvar rotina
      </button>
      {message && <p role="status">{message}</p>}
    </form>
  )
}
