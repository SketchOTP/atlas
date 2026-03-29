/** Shapes aligned with `backend/app/realtime/schemas.py` outbound JSON. */

export type WsSystemPing = {
  kind: 'system.ping'
  ts: number
}

export type WsSystemStatus = {
  kind: 'system.status'
  lm_studio_reachable: boolean
  chat_model?: string | null
}

export type WsPluginEvent = {
  kind: 'plugin.event'
  plugin_id: string
  event: string
  data: Record<string, unknown>
}

export type WsAiDelta = {
  kind: 'ai.delta'
  text: string
  done?: boolean
}

export type WsInbound = WsSystemPing | WsSystemStatus | WsPluginEvent | WsAiDelta
