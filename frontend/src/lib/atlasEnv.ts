/** Resolve backend origin for REST + WebSocket (Vite `import.meta.env`). */

/** Return API origin with no trailing slash (default local FastAPI). */
export function getApiOrigin(): string {
  const raw = import.meta.env.VITE_API_ORIGIN as string | undefined
  const base = (raw?.trim() || 'http://127.0.0.1:8000').replace(/\/$/, '')
  return base
}

/** Build `ws://` or `wss://` URL for the dashboard stream. */
export function getWsUrl(): string {
  const origin = getApiOrigin()
  const url = new URL(origin)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  url.pathname = '/api/ws/stream'
  url.search = ''
  url.hash = ''
  return url.toString()
}
