import { useCallback, useEffect, useRef, useState } from 'react'

import { getWsUrl } from '../../lib/atlasEnv'
import type { WsInbound } from './wsTypes'

export type UseAtlasWebSocketOptions = {
  /** Fires for every parsed inbound message (including heartbeats). */
  onMessage?: (msg: WsInbound) => void
}

/** Maintain a browser WebSocket to Atlas `/api/ws/stream` with optional per-message handler. */
export function useAtlasWebSocket(options?: UseAtlasWebSocketOptions) {
  const { onMessage } = options ?? {}
  const onMessageRef = useRef(onMessage)
  onMessageRef.current = onMessage

  const [connected, setConnected] = useState(false)
  const [lastMessage, setLastMessage] = useState<WsInbound | null>(null)
  const wsRef = useRef<WebSocket | null>(null)

  const sendPong = useCallback(() => {
    const ws = wsRef.current
    if (ws?.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ kind: 'client.pong', ts: Date.now() / 1000 }))
    }
  }, [])

  useEffect(() => {
    const url = getWsUrl()
    const ws = new WebSocket(url)
    wsRef.current = ws
    ws.onopen = () => setConnected(true)
    ws.onclose = () => {
      setConnected(false)
      wsRef.current = null
    }
    ws.onerror = () => setConnected(false)
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data as string) as WsInbound
        setLastMessage(msg)
        onMessageRef.current?.(msg)
      } catch {
        /* ignore non-JSON frames */
      }
    }
    return () => {
      ws.close()
      if (wsRef.current === ws) wsRef.current = null
    }
  }, [])

  return { connected, lastMessage, sendPong }
}
