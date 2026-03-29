import { useCallback, useMemo, useRef, useState } from 'react'

import { LiveSeriesChart, type SeriesPoint } from './LiveSeriesChart'
import { MetricDial } from './MetricDial'
import { useAtlasWebSocket } from './useAtlasWebSocket'
import type { WsInbound } from './wsTypes'

const MAX_POINTS = 90

/** Compose live chart, metric dial, and WebSocket-driven updates (dark UI). */
export function DashboardEngine() {
  const [series, setSeries] = useState<SeriesPoint[]>([])
  const seqRef = useRef(0)
  const [dialValue, setDialValue] = useState(42)

  const onWs = useCallback((msg: WsInbound) => {
    if (msg.kind === 'system.ping') {
      seqRef.current += 1
      const next = seqRef.current
      const v = 10 + (next % 28) + (msg.ts % 1)
      setSeries((prev) => {
        const row: SeriesPoint = { idx: next, at: msg.ts, v }
        return [...prev, row].slice(-MAX_POINTS)
      })
    }
    if (msg.kind === 'plugin.event' && typeof msg.data.value === 'number') {
      const n = Number(msg.data.value)
      if (!Number.isFinite(n)) return
      setDialValue(Math.min(100, Math.max(0, n)))
    }
  }, [])

  const { connected, lastMessage, sendPong } = useAtlasWebSocket({ onMessage: onWs })

  const statusLine = useMemo(() => {
    if (!lastMessage) return 'Waiting for events…'
    if (lastMessage.kind === 'system.status') {
      const lm = lastMessage.lm_studio_reachable ? 'up' : 'down'
      return `LM Studio ${lm}${lastMessage.chat_model ? ` · ${lastMessage.chat_model}` : ''}`
    }
    return `Last: ${lastMessage.kind}`
  }, [lastMessage])

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span
            className={`h-2 w-2 rounded-full ${connected ? 'bg-emerald-500' : 'bg-red-500'}`}
            title={connected ? 'WebSocket connected' : 'Disconnected'}
          />
          <span className="text-sm text-zinc-400">{statusLine}</span>
        </div>
        <button
          type="button"
          onClick={() => sendPong()}
          className="rounded-md border border-zinc-700 bg-zinc-800 px-3 py-1.5 text-xs font-medium text-zinc-200 hover:bg-zinc-700"
        >
          Send pong
        </button>
      </div>

      <div className="grid gap-8 lg:grid-cols-[1fr_minmax(200px,280px)]">
        <section className="min-w-0 rounded-lg border border-zinc-800 bg-zinc-950/80 p-4">
          <h2 className="mb-3 text-sm font-medium text-zinc-300">Live series</h2>
          <p className="mb-3 text-xs text-zinc-500">
            Points append on each <code className="text-zinc-400">system.ping</code> (server
            heartbeat). Plugin events with{' '}
            <code className="text-zinc-400">data.value</code> drive the dial.
          </p>
          <LiveSeriesChart data={series} />
        </section>

        <section className="rounded-lg border border-zinc-800 bg-zinc-950/80 p-4">
          <MetricDial value={dialValue} onChange={setDialValue} label="Metric dial" />
        </section>
      </div>
    </div>
  )
}
