import { useCallback, useEffect, useRef, useState } from 'react'
import { getApiOrigin } from '../../lib/atlasEnv'

const MAX_USER_CHARS = 32_000

type UiRole = 'user' | 'assistant' | 'system'

export type ChatMessage = {
  id?: number
  role: UiRole
  content: string
  model?: string | null
}

type ApiMsg = { role: 'system' | 'user' | 'assistant' | 'tool'; content: string }

/** Strip complete SSE blocks and return `data:` line bodies. */
function extractSseDataLines(buffer: string): { lines: string[]; rest: string } {
  const lines: string[] = []
  let rest = buffer
  const sep = '\n\n'
  while (true) {
    const i = rest.indexOf(sep)
    if (i < 0) break
    const block = rest.slice(0, i)
    rest = rest.slice(i + sep.length)
    for (const raw of block.split('\n')) {
      if (raw.startsWith('data:')) {
        lines.push(raw.replace(/^data:\s?/, '').trim())
      }
    }
  }
  return { lines, rest }
}

/** Run streaming chat against `/api/ai/chat` and accumulate assistant text. */
async function streamChat(
  messages: ApiMsg[],
  signal: AbortSignal,
  onDelta: (chunk: string) => void,
): Promise<void> {
  const origin = getApiOrigin()
  const res = await fetch(`${origin}/api/ai/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({ messages, stream: true }),
    signal,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || res.statusText)
  }
  const reader = res.body?.getReader()
  if (!reader) throw new Error('No response body')
  const dec = new TextDecoder()
  let carry = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    carry += dec.decode(value, { stream: true })
    const { lines, rest } = extractSseDataLines(carry)
    carry = rest
    for (const line of lines) {
      if (line === '[DONE]') return
      try {
        const obj = JSON.parse(line) as { content?: string; error?: string }
        if (typeof obj.content === 'string') onDelta(obj.content)
        else if (obj.error) throw new Error(obj.error)
      } catch (e) {
        if (e instanceof SyntaxError) continue
        throw e
      }
    }
  }
}

/** Atlas chat panel: LM Studio via SSE, history in local SQLite. */
export function ChatInterface() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [loadingHistory, setLoadingHistory] = useState(true)
  const [streamingText, setStreamingText] = useState<string | null>(null)
  const streamBuf = useRef('')
  const abortRef = useRef<AbortController | null>(null)
  const bottomRef = useRef<HTMLDivElement | null>(null)

  const loadHistory = useCallback(async () => {
    setLoadingHistory(true)
    setError(null)
    try {
      const origin = getApiOrigin()
      const res = await fetch(`${origin}/api/ai/history?limit=200`)
      if (!res.ok) throw new Error(await res.text())
      const rows = (await res.json()) as {
        id: number
        role: string
        content: string
        model: string | null
      }[]
      setMessages(
        rows.map((r) => ({
          id: r.id,
          role: r.role as UiRole,
          content: r.content,
          model: r.model,
        })),
      )
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load history')
    } finally {
      setLoadingHistory(false)
    }
  }, [])

  useEffect(() => {
    void loadHistory()
  }, [loadHistory])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamingText, busy])

  const toApiMessages = (pendingUser: string): ApiMsg[] => {
    const base: ApiMsg[] = messages
      .filter((m) => m.role === 'user' || m.role === 'assistant' || m.role === 'system')
      .map((m) => ({ role: m.role, content: m.content }))
    return [...base, { role: 'user', content: pendingUser }]
  }

  const persistTurn = async (userText: string, assistantText: string) => {
    if (!assistantText.trim()) return
    const origin = getApiOrigin()
    const res = await fetch(`${origin}/api/ai/history`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        messages: [
          { role: 'user', content: userText },
          { role: 'assistant', content: assistantText },
        ],
      }),
    })
    if (!res.ok) {
      console.warn('History save failed', await res.text())
    }
  }

  const send = async () => {
    const text = input.trim()
    if (!text || busy) return
    if (text.length > MAX_USER_CHARS) {
      setError(`Message too long (max ${MAX_USER_CHARS} characters).`)
      return
    }
    setError(null)
    setInput('')
    setMessages((m) => [...m, { role: 'user', content: text }])
    setBusy(true)
    streamBuf.current = ''
    setStreamingText('')
    abortRef.current?.abort()
    abortRef.current = new AbortController()
    try {
      await streamChat(toApiMessages(text), abortRef.current.signal, (chunk) => {
        streamBuf.current += chunk
        setStreamingText(streamBuf.current)
      })
      const assistant = streamBuf.current
      setStreamingText(null)
      if (assistant.trim()) {
        setMessages((m) => [...m, { role: 'assistant', content: assistant }])
        await persistTurn(text, assistant)
        await loadHistory()
      }
    } catch (e) {
      setStreamingText(null)
      if ((e as Error).name === 'AbortError') {
        setMessages((m) => m.slice(0, -1))
        return
      }
      const msg = e instanceof Error ? e.message : 'Chat failed'
      setError(msg)
      setMessages((m) => [...m, { role: 'assistant', content: `_(Error: ${msg})_` }])
    } finally {
      setBusy(false)
    }
  }

  const onKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      void send()
    }
  }

  return (
    <section className="flex h-[min(32rem,70vh)] flex-col rounded-lg border border-zinc-800 bg-zinc-950/80">
      <div className="border-b border-zinc-800 px-4 py-3">
        <h2 className="text-sm font-semibold text-zinc-100">AI chat</h2>
        <p className="mt-0.5 text-xs text-zinc-500">
          Local LM Studio · history in SQLite · max {MAX_USER_CHARS.toLocaleString()} chars per message
        </p>
      </div>
      <div className="flex-1 space-y-3 overflow-y-auto px-4 py-3">
        {loadingHistory && (
          <p className="text-center text-xs text-zinc-500">Loading history…</p>
        )}
        {error && !loadingHistory && (
          <p className="rounded border border-amber-900/60 bg-amber-950/40 px-3 py-2 text-xs text-amber-200">
            {error}
          </p>
        )}
        {messages.map((m, i) => (
          <div
            key={m.id ?? `local-${i}-${m.role}-${m.content.slice(0, 8)}`}
            className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[85%] rounded-lg px-3 py-2 text-sm leading-relaxed ${
                m.role === 'user'
                  ? 'bg-emerald-900/40 text-emerald-50'
                  : m.role === 'system'
                    ? 'bg-zinc-800 text-zinc-300'
                    : 'bg-zinc-800/90 text-zinc-100'
              }`}
            >
              <p className="whitespace-pre-wrap break-words">{m.content}</p>
            </div>
          </div>
        ))}
        {streamingText !== null && (
          <div className="flex justify-start">
            <div className="max-w-[85%] rounded-lg bg-zinc-800/90 px-3 py-2 text-sm leading-relaxed text-zinc-100">
              <p className="whitespace-pre-wrap break-words">
                {streamingText}
                {busy && streamingText === '' && <span className="text-zinc-500">…</span>}
              </p>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
      <div className="border-t border-zinc-800 p-3">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKeyDown}
          disabled={busy || loadingHistory}
          rows={2}
          placeholder="Message… (Enter send, Shift+Enter newline)"
          className="mb-2 w-full resize-none rounded-md border border-zinc-700 bg-zinc-900 px-3 py-2 text-sm text-zinc-100 placeholder:text-zinc-600 focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 disabled:opacity-50"
        />
        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={() => void loadHistory()}
            disabled={busy}
            className="rounded-md border border-zinc-700 px-3 py-1.5 text-xs font-medium text-zinc-300 hover:bg-zinc-800 disabled:opacity-40"
          >
            Reload history
          </button>
          <button
            type="button"
            onClick={() => void send()}
            disabled={busy || loadingHistory || !input.trim()}
            className="rounded-md bg-emerald-800 px-4 py-1.5 text-xs font-semibold text-emerald-50 hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-40"
          >
            Send
          </button>
        </div>
      </div>
    </section>
  )
}
