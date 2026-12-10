import { useState } from 'react'
import { Send, Terminal } from 'lucide-react'
import { api, bytes } from '../services/api'
import type { ChatResult, Report } from '../types/features'
import { JobStatus } from '../components/JobStatus'
import { ReportView } from './Diagnostics'
export type Message = { role: 'user' | 'nexus'; text: string; source?: string; result?: ChatResult }
export default function Assistant({
  messages,
  setMessages,
}: {
  messages: Message[]
  setMessages: (messages: Message[]) => void
}) {
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  async function send(value: string) {
    if (!value.trim() || busy) return
    const next: Message[] = [...messages, { role: 'user', text: value }]
    setMessages(next)
    setText('')
    setBusy(true)
    try {
      const result = await api<ChatResult>('/assistant', { text: value })
      setMessages(
        [...next, { role: 'nexus', text: result.message, source: result.source, result }].slice(
          -40,
        ) as Message[],
      )
    } catch (e) {
      setMessages([...next, { role: 'nexus', text: (e as Error).message }])
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <h2>Assistente NEXUS</h2>
          <p>Comandos em português · dados reais · IA local opcional</p>
        </div>
        <Terminal color="#5ee0c0" />
      </div>
      <div className="stack" aria-live="polite">
        {messages.map((m, i) => (
          <div key={i}>
            <div className={`chat-message ${m.role === 'user' ? 'user' : ''}`}>
              <strong>
                {m.role === 'user'
                  ? 'VOCÊ'
                  : m.source === 'ollama'
                    ? 'NEXUS · IA LOCAL'
                    : 'NEXUS · SISTEMA / REGRAS'}
              </strong>
              {m.text}
              {m.source === 'ollama' && (
                <p>Explicação gerada por IA local; confira os dados. Nenhuma ação foi executada.</p>
              )}
              {m.result?.processes?.map((p) => (
                <div className="summary-row" key={p.pid}>
                  <span>
                    {p.name} #{p.pid}
                  </span>
                  <span>
                    {p.cpu_percent ?? '—'}% · {bytes(p.memory_bytes)}
                  </span>
                </div>
              ))}
              {m.result?.items?.map((item) => (
                <p key={item.target}>
                  {item.ok ? '✓' : '!'} {item.target}: {item.message}
                </p>
              ))}
            </div>
            {m.result?.job && (
              <div style={{ marginTop: 16 }}>
                <JobStatus<Report> id={m.result.job.id}>
                  {(report) => <ReportView report={report} />}
                </JobStatus>
              </div>
            )}
          </div>
        ))}
      </div>
      <div className="suggestions">
        {['Processos por memória', 'Analise meu computador', 'Modo desenvolvimento'].map((s) => (
          <button className="secondary-button" key={s} disabled={busy} onClick={() => void send(s)}>
            {s}
          </button>
        ))}
      </div>
      <form
        className="chat-form"
        onSubmit={(e) => {
          e.preventDefault()
          void send(text)
        }}
      >
        <input
          aria-label="Comando para NEXUS"
          value={text}
          onChange={(e) => setText(e.target.value)}
          maxLength={300}
          placeholder="O que você quer fazer no seu computador?"
        />
        <button className="primary-button" disabled={busy || !text.trim()}>
          <Send size={16} />
          {busy ? 'Executando…' : 'Enviar'}
        </button>
      </form>
      <p>
        O chat não interpreta scripts nem executa comandos arbitrários. As últimas 40 mensagens ficam neste
        computador.
      </p>
      <button
        className="secondary-button"
        disabled={busy}
        onClick={() => {
          void api('/conversation/clear', {})
            .then(() => setMessages([]))
            .catch((e) => setMessages([...messages, { role: 'nexus', text: (e as Error).message }]))
        }}
      >
        Limpar histórico local
      </button>
    </section>
  )
}
