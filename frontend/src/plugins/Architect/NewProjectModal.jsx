import { useState } from 'react'

/** Modal to name a new Architect project before create API call. */
export function NewProjectModal({ open, onClose, onCreate }) {
  const [name, setName] = useState('')
  const [desc, setDesc] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)

  if (!open) return null

  /** Submit create; parent handles refresh. */
  async function handleSubmit(e) {
    e.preventDefault()
    const n = name.trim()
    if (!n) return
    setBusy(true)
    setErr(null)
    try {
      await onCreate(n, desc.trim() || null)
      setName('')
      setDesc('')
      onClose()
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : 'Failed to create')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div
        role="dialog"
        aria-modal="true"
        className="w-full max-w-md rounded-lg border border-zinc-700 bg-zinc-900 p-6 shadow-xl"
      >
        <h2 className="text-lg font-semibold text-zinc-100">New Architect project</h2>
        <p className="mt-1 text-sm text-zinc-500">Local orchestration workspace (SQLite).</p>
        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          <div>
            <label htmlFor="architect-new-name" className="text-xs text-zinc-500">
              Name
            </label>
            <input
              id="architect-new-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 w-full rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 text-sm text-zinc-100 outline-none focus:border-emerald-700"
              autoFocus
            />
          </div>
          <div>
            <label htmlFor="architect-new-desc" className="text-xs text-zinc-500">
              Description (optional)
            </label>
            <textarea
              id="architect-new-desc"
              value={desc}
              onChange={(e) => setDesc(e.target.value)}
              rows={2}
              className="mt-1 w-full resize-none rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 text-sm text-zinc-100 outline-none focus:border-emerald-700"
            />
          </div>
          {err ? <p className="text-sm text-red-400">{err}</p> : null}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md px-3 py-2 text-sm text-zinc-400 hover:bg-zinc-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={busy || !name.trim()}
              className="rounded-md bg-emerald-800 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              {busy ? 'Creating…' : 'Create'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
