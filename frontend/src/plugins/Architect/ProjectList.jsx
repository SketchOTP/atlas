/** Sidebar list of Architect projects with select + delete actions. */
export function ProjectList({ projects, selectedId, onSelect, onDelete, onNew }) {
  return (
    <div className="flex h-full min-h-0 flex-col border-r border-zinc-800">
      <div className="flex items-center justify-between border-b border-zinc-800 px-3 py-2">
        <span className="text-xs font-medium uppercase tracking-wider text-zinc-500">Projects</span>
        <button
          type="button"
          onClick={onNew}
          className="rounded-md bg-zinc-800 px-2 py-1 text-xs font-medium text-zinc-200 hover:bg-zinc-700"
        >
          New
        </button>
      </div>
      <ul className="min-h-0 flex-1 overflow-y-auto p-2">
        {projects.length === 0 ? (
          <li className="px-2 py-4 text-center text-sm text-zinc-500">No projects yet.</li>
        ) : (
          projects.map((p) => (
            <li key={p.id} className="mb-1">
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() => onSelect(p.id)}
                  className={`min-w-0 flex-1 truncate rounded-md px-2 py-2 text-left text-sm transition-colors ${
                    selectedId === p.id
                      ? 'bg-emerald-900/40 text-emerald-100'
                      : 'text-zinc-300 hover:bg-zinc-800'
                  }`}
                >
                  {p.name}
                </button>
                <button
                  type="button"
                  title="Delete project"
                  onClick={() => onDelete(p.id)}
                  className="shrink-0 rounded px-2 py-1 text-xs text-zinc-500 hover:bg-red-950/50 hover:text-red-300"
                >
                  ×
                </button>
              </div>
            </li>
          ))
        )}
      </ul>
    </div>
  )
}
