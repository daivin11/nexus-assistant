import { useState } from 'react'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { Cpu, MemoryStick, HardDrive, Layers, Search } from 'lucide-react'
import type { System, ProcessList } from '../types'
import { bytes } from '../services/api'
import { usePoll } from '../hooks/usePoll'
export function Metrics({ data }: { data: System }) {
  const disk = data.disks[0]
  const metrics = [
    {
      name: 'CPU',
      value: data.cpu.percent === null ? '—' : `${data.cpu.percent.toFixed(1)}%`,
      detail: `${data.cpu.physical ?? '—'} núcleos · ${data.cpu.logical} processadores lógicos`,
      Icon: Cpu,
      percent: data.cpu.percent,
      color: 'teal',
    },
    {
      name: 'MEMÓRIA RAM',
      value: `${data.memory.percent.toFixed(1)}%`,
      detail: `${bytes(data.memory.used)} de ${bytes(data.memory.total)}`,
      Icon: MemoryStick,
      percent: data.memory.percent,
      color: 'blue',
    },
    {
      name: 'ARMAZENAMENTO',
      value: disk ? `${disk.percent.toFixed(1)}%` : '—',
      detail: disk ? `${disk.mount} · ${bytes(disk.free)} livres` : 'Nenhuma unidade acessível',
      Icon: HardDrive,
      percent: disk?.percent,
      color: 'amber',
    },
    {
      name: 'PROCESSOS ATIVOS',
      value: data.process_count,
      detail: 'Inclui processos protegidos pelo Windows',
      Icon: Layers,
      percent: null,
      color: 'muted',
    },
  ]
  return (
    <div className="metrics">
      {metrics.map(({ name, value, detail, Icon, percent, color }) => (
        <section className={`panel metric ${color}`} key={name}>
          <div className="eyebrow">
            <span>{name}</span>
            <Icon size={17} />
          </div>
          <strong>{value}</strong>
          <p>{detail}</p>
          {percent != null && (
            <div className="meter">
              <span style={{ width: `${percent}%` }} />
            </div>
          )}
        </section>
      ))}
    </div>
  )
}
export function ResourceChart({ data }: { data: System }) {
  return (
    <section className="panel chart-panel">
      <div className="panel-heading">
        <div>
          <h2>Atividade do sistema</h2>
          <p>CPU e memória · amostras a cada 2 segundos</p>
        </div>
        <span className="legend">
          <i /> CPU <i className="blue-dot" /> RAM
        </span>
      </div>
      <div className="chart">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data.history} margin={{ top: 10, right: 8, left: -24, bottom: 0 }}>
            <defs>
              <linearGradient id="cpuFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#5ee0c0" stopOpacity={0.22} />
                <stop offset="100%" stopColor="#5ee0c0" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#252d39" vertical={false} strokeDasharray="3 5" />
            <XAxis
              dataKey="timestamp"
              tickFormatter={(v) => new Date(v).toLocaleTimeString('pt-BR')}
              minTickGap={65}
              tick={{ fill: '#8b98ab', fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              domain={[0, 100]}
              tickFormatter={(v) => `${v}%`}
              tick={{ fill: '#8b98ab', fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              labelFormatter={(v) => new Date(String(v)).toLocaleTimeString('pt-BR')}
              contentStyle={{ background: '#171e29', borderColor: '#303b4a', borderRadius: 8 }}
            />
            <Area
              type="monotone"
              dataKey="memory"
              name="RAM %"
              stroke="#77aafb"
              fill="transparent"
              strokeWidth={2}
              isAnimationActive={false}
            />
            <Area
              type="monotone"
              dataKey="cpu"
              name="CPU %"
              stroke="#5ee0c0"
              fill="url(#cpuFill)"
              strokeWidth={2}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
}
export function Storage({ data }: { data: System }) {
  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <h2>Unidades de armazenamento</h2>
          <p>Capacidade e espaço disponível</p>
        </div>
        <HardDrive size={20} />
      </div>
      {data.disks.map((d) => (
        <div className="disk-row" key={d.mount}>
          <div className="row-between">
            <strong>{d.mount}</strong>
            <span>{d.percent}% utilizado</span>
          </div>
          <div className="meter amber">
            <span style={{ width: `${d.percent}%` }} />
          </div>
          <p>
            {bytes(d.free)} livres de {bytes(d.total)}
          </p>
        </div>
      ))}
      {!data.disks.length && <p>Nenhuma unidade acessível.</p>}
    </section>
  )
}
export function Processes({ compact = false }: { compact?: boolean }) {
  const [sort, setSort] = useState('memory')
  const [filter, setFilter] = useState('')
  const { data, error } = usePoll<ProcessList>(`/processes?sort=${sort}&limit=${compact ? 5 : 500}`)
  const items = data?.items.filter(
    (p) => p.name.toLowerCase().includes(filter.toLowerCase()) || String(p.pid).includes(filter),
  )
  return (
    <section className="panel process-panel">
      <div className="panel-heading">
        <div>
          <h2>{compact ? 'Processos em destaque' : 'Processos do sistema'}</h2>
          <p>
            {data ? `${data.total} ativos · CPU normalizada pelo total de núcleos` : 'Aguardando medições…'}
          </p>
        </div>
        <label className="sort-label">
          Ordenar por
          <select aria-label="Ordenar processos" value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="memory">Memória</option>
            <option value="cpu">CPU</option>
          </select>
        </label>
      </div>
      {!compact && (
        <label className="search">
          <Search size={16} />
          <input
            aria-label="Buscar processo"
            placeholder="Buscar por nome ou PID…"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />
        </label>
      )}
      {error && (
        <p role="alert" className="error">
          {error} Dados anteriores podem estar desatualizados.
        </p>
      )}
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>PROCESSO</th>
              <th>PID</th>
              <th>CPU</th>
              <th>MEMÓRIA</th>
            </tr>
          </thead>
          <tbody>
            {items?.map((p) => (
              <tr key={p.pid}>
                <td>
                  <span className="process-icon">
                    <Layers size={14} />
                  </span>
                  {p.name}
                </td>
                <td className="mono muted">{p.pid}</td>
                <td className="mono">
                  {p.cpu_percent === null ? 'Aguardando' : `${p.cpu_percent.toFixed(1)}%`}
                </td>
                <td className="mono">{bytes(p.memory_bytes)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {items?.length === 0 && <p className="empty">Nenhum processo encontrado.</p>}
    </section>
  )
}
