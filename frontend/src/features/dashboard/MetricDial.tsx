import { PolarAngleAxis, RadialBar, RadialBarChart, ResponsiveContainer } from 'recharts'

type Row = { name: string; value: number; fill: string }

/** Radial “dial” (0–100) with optional slider for local control; can mirror plugin metrics. */
export function MetricDial({
  value,
  onChange,
  label,
}: {
  value: number
  onChange: (n: number) => void
  label: string
}) {
  const clamped = Math.min(100, Math.max(0, value))
  const data: Row[] = [{ name: 'v', value: clamped, fill: '#8b5cf6' }]

  return (
    <div className="flex flex-col items-center gap-4">
      <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">{label}</p>
      <div className="relative h-48 w-full max-w-[220px]">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            innerRadius="68%"
            outerRadius="100%"
            data={data}
            startAngle={90}
            endAngle={-270}
          >
            <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
            <RadialBar background={{ fill: '#27272a' }} dataKey="value" cornerRadius={6} />
          </RadialBarChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center pb-2">
          <span className="text-3xl font-semibold tabular-nums text-zinc-100">
            {Math.round(clamped)}
          </span>
        </div>
      </div>
      <label className="flex w-full max-w-xs flex-col gap-1 text-xs text-zinc-500">
        <span>Adjust</span>
        <input
          type="range"
          min={0}
          max={100}
          value={clamped}
          onChange={(e) => onChange(Number(e.target.value))}
          className="h-2 w-full cursor-pointer accent-violet-500"
        />
      </label>
    </div>
  )
}
