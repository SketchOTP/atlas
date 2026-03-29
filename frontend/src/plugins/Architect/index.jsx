import { useCallback, useEffect, useState } from 'react'
import { NewProjectModal } from './NewProjectModal.jsx'
import { ProjectList } from './ProjectList.jsx'
import { ProjectView } from './ProjectView.jsx'
import {
  createProject,
  deleteProject,
  fetchMessages,
  fetchProjects,
  sendArchitectChat,
} from './useArchitect.js'

/** Architect plugin shell: project list, modal, and chat against `/api/architect`. */
export function ArchitectPlugin() {
  const [projects, setProjects] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [messages, setMessages] = useState([])
  const [modalOpen, setModalOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [loadErr, setLoadErr] = useState(null)

  const selected = projects.find((p) => p.id === selectedId) ?? null

  /** Reload project list from API. */
  const refreshProjects = useCallback(async () => {
    const rows = await fetchProjects()
    setProjects(rows)
    return rows
  }, [])

  /** Load thread for current selection. */
  const refreshMessages = useCallback(async () => {
    if (selectedId == null) {
      setMessages([])
      return
    }
    const rows = await fetchMessages(selectedId)
    setMessages(rows)
  }, [selectedId])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        setLoadErr(null)
        await refreshProjects()
      } catch (e) {
        if (!cancelled) setLoadErr(e instanceof Error ? e.message : 'Load failed')
      }
    })()
    return () => {
      cancelled = true
    }
  }, [refreshProjects])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      if (selectedId == null) {
        setMessages([])
        return
      }
      try {
        const rows = await fetchMessages(selectedId)
        if (!cancelled) setMessages(rows)
      } catch {
        if (!cancelled) setMessages([])
      }
    })()
    return () => {
      cancelled = true
    }
  }, [selectedId])

  /** Create project then select it. */
  async function handleCreate(name, description) {
    const row = await createProject(name, description)
    await refreshProjects()
    setSelectedId(row.id)
  }

  /** Remove project and clear selection if needed. */
  async function handleDelete(id) {
    await deleteProject(id)
    const next = await fetchProjects()
    setProjects(next)
    if (selectedId === id) {
      setSelectedId(next[0]?.id ?? null)
    }
  }

  /** Run Architect chat round-trip. */
  async function handleSend(content) {
    if (selectedId == null) return
    setBusy(true)
    try {
      await sendArchitectChat(selectedId, content)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex h-full min-h-[420px] flex-col overflow-hidden rounded-lg border border-zinc-800 bg-zinc-900/50">
      <div className="border-b border-zinc-800 px-4 py-2">
        <p className="text-xs font-medium uppercase tracking-widest text-emerald-600/90">Plugin</p>
        <p className="text-sm font-semibold text-zinc-100">Architect</p>
      </div>
      {loadErr ? (
        <p className="p-4 text-sm text-red-400">{loadErr}</p>
      ) : (
        <div className="grid min-h-0 flex-1 grid-cols-[10rem_1fr] sm:grid-cols-[12rem_1fr]">
          <ProjectList
            projects={projects}
            selectedId={selectedId}
            onSelect={setSelectedId}
            onDelete={handleDelete}
            onNew={() => setModalOpen(true)}
          />
          <ProjectView
            projectId={selectedId}
            projectName={selected?.name ?? ''}
            messages={messages}
            onRefresh={refreshMessages}
            onSend={handleSend}
            busy={busy}
          />
        </div>
      )}
      <NewProjectModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreate={handleCreate}
      />
    </div>
  )
}
