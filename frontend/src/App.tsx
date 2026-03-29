import { ChatInterface } from './features/chat/ChatInterface'
import { DashboardEngine } from './features/dashboard/DashboardEngine'
import { ArchitectPlugin } from './plugins/Architect/index.jsx'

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
          Dashboard charts and AI chat share the same local API. Run FastAPI + LM Studio; set{' '}
          <code className="text-zinc-300">VITE_API_ORIGIN</code> if the backend is not on{' '}
          <code className="text-zinc-300">127.0.0.1:8000</code>.
        </p>
      </header>
      <main className="grid flex-1 gap-6 lg:grid-cols-3">
        <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-6">
          <DashboardEngine />
        </div>
        <ChatInterface />
        <ArchitectPlugin />
      </main>
    </div>
  )
}

export default App
