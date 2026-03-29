import { DashboardEngine } from './features/dashboard/DashboardEngine'

function App() {
  return (
    <div className="flex min-h-screen flex-col bg-zinc-950 px-6 py-10 text-zinc-100 antialiased">
      <header className="mb-8">
        <p className="text-xs font-medium uppercase tracking-widest text-zinc-500">
          Atlas
        </p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-zinc-50">
          Local dashboard shell
        </h1>
        <p className="mt-2 max-w-xl text-sm leading-relaxed text-zinc-400">
          Dashboard engine: live chart (Recharts) and dial react to WebSocket events. Run the
          FastAPI backend and set <code className="text-zinc-300">VITE_API_ORIGIN</code> if needed.
        </p>
      </header>
      <main className="flex flex-1 flex-col gap-4 rounded-lg border border-zinc-800 bg-zinc-900/50 p-6">
        <DashboardEngine />
      </main>
    </div>
  )
}

export default App
