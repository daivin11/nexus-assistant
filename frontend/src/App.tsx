import { useEffect, useState } from 'react'
import {
  Activity,
  LayoutDashboard,
  Cpu,
  Layers,
  ShieldCheck,
  ArrowUpRight,
  Hexagon,
  ScanLine,
  MessageSquare,
  Zap,
  FolderOpen,
  Settings as SettingsIcon,
} from 'lucide-react'
import { MotionConfig, motion } from 'motion/react'
import { usePoll } from './hooks/usePoll'
import type { System } from './types'
import { Metrics, ResourceChart, Storage, Processes } from './components/Monitoring'
import Diagnostics from './pages/Diagnostics'
import Activities from './pages/Activities'
import Assistant from './pages/Assistant'
import type { Message } from './pages/Assistant'
import AutomationCenter from './pages/AutomationCenter'
import Files from './pages/Files'
import Settings from './pages/Settings'
import ActionReview from './components/ActionReview'
import { api, bytes } from './services/api'
const pages = [
  { name: 'Overview', label: 'Visão geral', icon: LayoutDashboard },
  { name: 'Performance', label: 'Desempenho', icon: Activity },
  { name: 'Processes', label: 'Processos', icon: Layers },
  { name: 'Diagnostics', label: 'Diagnósticos', icon: ScanLine },
  { name: 'Activities', label: 'Sessões por atividade', icon: Activity },
  { name: 'Assistant', label: 'Assistente', icon: MessageSquare },
  { name: 'Automation', label: 'Automation Center', icon: Zap },
  { name: 'Files', label: 'Explorador de arquivos', icon: FolderOpen },
  { name: 'Settings', label: 'Configurações', icon: SettingsIcon },
]
function App() {
  const [page, setPage] = useState('Overview')
  const [diagnosticJob, setDiagnosticJob] = useState<string | null>(null)
  const [filesJob, setFilesJob] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'nexus',
      text: 'Olá! Posso consultar processos, analisar o computador e executar rotinas cadastradas. Escolha um comando abaixo ou escreva em português.',
    },
  ])
  const { data, error } = usePoll<System>('/system')
  useEffect(() => {
    void api<Message[]>('/conversation')
      .then((saved) => {
        if (saved.length) setMessages((current) => (current.length === 1 ? saved : current))
      })
      .catch(() => {})
  }, [])
  const online = data && !error && !data.collector_error && !data.stale
  return (
    <MotionConfig reducedMotion="user">
      <div className="app-shell">
        <aside className="sidebar">
          <a
            className="brand"
            href="#"
            onClick={(e) => {
              e.preventDefault()
              setPage('Overview')
            }}
          >
            <span className="brand-icon">
              <Hexagon size={29} />
              <Activity size={15} />
            </span>
            <span>
              <strong>NEXUS</strong>
              <small>AI Desktop Assistant</small>
            </span>
          </a>
          <div className="workspace">
            <span className="device-icon">
              <Cpu size={18} />
            </span>
            <div>
              <strong>Meu computador</strong>
              <small>Ambiente local · Windows</small>
            </div>
            <span className={`status-dot ${online ? '' : 'offline'}`} />
          </div>
          <p className="nav-caption">WORKSPACE</p>
          <nav aria-label="Navegação principal">
            {pages.map(({ name, label, icon: Icon }) => (
              <button
                key={name}
                className={page === name ? 'nav-item active' : 'nav-item'}
                onClick={() => setPage(name)}
                aria-current={page === name ? 'page' : undefined}
              >
                <Icon size={18} />
                <span>{label}</span>
                {page === name && <span className="active-dot" />}
              </button>
            ))}
          </nav>
          <div className="privacy">
            <ShieldCheck size={21} />
            <strong>Seu computador. Seus dados.</strong>
            <p>Métricas processadas localmente, sem envio para a nuvem.</p>
            <span>
              LOCAL FIRST <span className="status-dot" />
            </span>
          </div>
          <div className="sidebar-footer">
            NEXUS <span>v0.3.0</span>
          </div>
        </aside>
        <div className="main-shell">
          <header className="topbar">
            <span>
              Workspace <span className="muted">/</span>{' '}
              <strong>{pages.find((p) => p.name === page)?.label}</strong>
            </span>
            <span className={`connection ${online ? '' : 'disconnected'}`}>
              <span className="status-dot" />
              {online ? 'Monitoramento ativo' : 'Aguardando conexão'}
            </span>
          </header>
          <main>
            <ActionReview />
            <div className="page-heading">
              <div>
                <div className="eyebrow">SEU SISTEMA, EM PERSPECTIVA</div>
                <h1>{pages.find((p) => p.name === page)?.label}</h1>
                <p>Acompanhe o que acontece no seu computador, em tempo real.</p>
              </div>
              <span className="update-label">
                <Activity size={15} /> Atualização a cada 2s
              </span>
            </div>
            {error && (
              <div role="alert" className="notice error">
                <strong>Não foi possível atualizar.</strong> {error} Inicie com{' '}
                <code>python backend/run.py</code>. {data && 'Os valores abaixo são da última coleta.'}
              </div>
            )}
            {!data && !error && <div className="panel empty">Conectando ao monitor local…</div>}
            {data?.stale && (
              <div className="notice error" role="alert">
                Coleta desatualizada. Os valores abaixo não representam o estado atual do computador.
              </div>
            )}
            {data && (
              <motion.div
                key={page}
                initial={{ opacity: 0, y: 5 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.18 }}
              >
                {(page === 'Overview' || page === 'Performance') && (
                  <>
                    <Metrics data={data} />
                    <div className="overview-grid">
                      <ResourceChart data={data} />
                      <section className="panel system-summary">
                        <div className="panel-heading">
                          <h2>Sessão atual</h2>
                          <ShieldCheck size={19} />
                        </div>
                        <div className="system-orbit">
                          <Cpu size={36} />
                        </div>
                        <h3>
                          {data.system_info.os} {data.system_info.release}
                        </h3>
                        <p>Medições diretas do sistema operacional.</p>
                        <p>
                          {data.system_info.architecture} · NEXUS: {data.nexus.cpu_percent ?? '—'}% CPU ·{' '}
                          {bytes(data.nexus.memory_bytes ?? 0)} RAM
                        </p>
                        <div className="summary-row">
                          <span>Tempo ligado</span>
                          <strong>
                            {Math.floor(data.uptime_seconds / 3600)}h{' '}
                            {Math.floor(data.uptime_seconds / 60) % 60}min
                          </strong>
                        </div>
                        <div className="summary-row">
                          <span>Última amostra</span>
                          <strong>{new Date(data.timestamp).toLocaleTimeString('pt-BR')}</strong>
                        </div>
                        <button className="text-button" onClick={() => setPage('Diagnostics')}>
                          Analisar meu computador <ArrowUpRight size={16} />
                        </button>
                      </section>
                    </div>
                  </>
                )}
                {page === 'Performance' && <Storage data={data} />}
                {page === 'Overview' && data.alerts.length > 0 && (
                  <section className="notice">
                    <h2>Alertas da última amostra</h2>
                    {data.alerts.map((a, i) => (
                      <p key={i}>
                        {a.metric}: {a.observed}% · limite {a.threshold}%. {a.detail}
                      </p>
                    ))}
                  </section>
                )}
                {(page === 'Overview' || page === 'Processes') && <Processes compact={page === 'Overview'} />}
                {page === 'Diagnostics' && <Diagnostics job={diagnosticJob} setJob={setDiagnosticJob} />}
                {page === 'Assistant' && <Assistant messages={messages} setMessages={setMessages} />}
                {page === 'Automation' && <AutomationCenter />}
                {page === 'Files' && <Files job={filesJob} setJob={setFilesJob} />}
                {page === 'Settings' && <Settings />}
                {page === 'Activities' && <Activities />}
              </motion.div>
            )}
            <footer className="main-footer">
              <span>
                <ShieldCheck size={13} /> Somente neste dispositivo
              </span>
              <span>NEXUS / LABORATÓRIO PESSOAL</span>
            </footer>
          </main>
        </div>
      </div>
    </MotionConfig>
  )
}
export default App
