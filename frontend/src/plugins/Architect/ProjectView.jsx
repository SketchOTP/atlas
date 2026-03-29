import { useEffect, useRef, useState } from 'react'

/** Thread + composer for one Architect project (messages + LM reply). */
export function ProjectView({ projectId, projectName, messages, onRefresh, onSend, busy }) {
  const [input, setInput] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  /** Post user content via parent `onSend` then refresh messages. */
  async function handleSend(e) {
    e.preventDefault()
    const text = input.trim()
    if (!text || busy) return
    setInput('')
    await onSend(text)
    await onRefresh()
  }

  if (projectId == null) {
    return (
      <div className="flex flex-1 items-center justify-center p-6 text-sm text-zinc-500">
        Select a project or create one.
      </div>
    )
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="border-b border-zinc-800 px-4 py-3">
        <h2 className="truncate text-sm font-semibold text-zinc-100">{projectName}</h2>
        <p className="text-xs text-zinc-500">Architect · local LM Studio (temperature 0.3)</p>
      </div>
      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto p-4">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`max-w-[95%] rounded-lg px-3 py-2 text-sm leading-relaxed ${
              m.role === 'user'
                ? 'ml-auto bg-zinc-800 text-zinc-100'
                : 'mr-auto border border-zinc-800 bg-zinc-900/80 text-zinc-200'
            }`}
          >
            <span className="mb-1 block text-[10px] uppercase tracking-wider text-zinc-500">
              {m.role}
              {m.model ? ` · ${m.model}` : ''}
            </span>
            <div className="whitespace-pre-wrap">{m.content}</div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      <form onSubmit={handleSend} className="border-t border-zinc-800 p-3">
        <div className="flex gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Message the Architect…"
            rows={2}
            disabled={busy}
            className="min-h-[44px] flex-1 resize-none rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 text-sm text-zinc-100 outline-none focus:border-emerald-700 disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={busy || !input.trim()}
            className="self-end rounded-md bg-emerald-800 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            {busy ? '…' : 'Send'}
          </button>
        </div>
      </form>
    </div>
  )
}
