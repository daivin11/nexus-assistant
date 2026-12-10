function consumeSessionFragment() {
  const incoming = new URLSearchParams(location.hash.slice(1)).get('token')
  if (incoming) {
    sessionStorage.setItem('nexus-session', incoming)
    history.replaceState(null, '', location.pathname)
  }
}
consumeSessionFragment()
window.addEventListener('hashchange', consumeSessionFragment)
const base = location.port === '5173' ? 'http://127.0.0.1:8000' : ''
export async function api<T>(
  path: string,
  body?: unknown,
  method = 'POST',
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(`${base}/api${path}`, {
    method: body === undefined ? 'GET' : method,
    headers: {
      Authorization: `Bearer ${sessionStorage.getItem('nexus-session') ?? ''}`,
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  })
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(
      typeof error.detail === 'string' ? error.detail : `Não foi possível concluir (${response.status}).`,
    )
  }
  return response.json() as Promise<T>
}
export const bytes = (value: number) => {
  const unit = value >= 1024 ** 3 ? 3 : value >= 1024 ** 2 ? 2 : value >= 1024 ? 1 : 0
  return `${(value / 1024 ** unit).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} ${['B', 'KB', 'MB', 'GB'][unit]}`
}
