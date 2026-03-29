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
          Dark-mode UI scaffold. Real-time charts, plugins, and LM Studio chat
          wire up in later milestones.
        </p>
      </header>
      <main className="flex flex-1 flex-col gap-4 rounded-lg border border-zinc-800 bg-zinc-900/50 p-6">
        <p className="text-sm text-zinc-400">
          Run the FastAPI backend and Vite dev server (see repo README).
        </p>
      </main>
    </div>
  )
}

export default App
