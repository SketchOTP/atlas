import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

export type SeriesPoint = { idx: number; at: number; v: number }

const tooltipStyle = {
  backgroundColor: '#18181b',
  border: '1px solid #3f3f46',
  borderRadius: '6px',
  color: '#e4e4e7',
}

/** Dark-themed line chart for streaming numeric samples (Recharts). */
export function LiveSeriesChart({ data }: { data: SeriesPoint[] }) {
  return (
    <div className="h-64 w-full min-w-0">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="#27272a" strokeDasharray="4 4" />
          <XAxis
            dataKey="idx"
            stroke="#71717a"
            tick={{ fill: '#a1a1aa', fontSize: 11 }}
            tickLine={false}
          />
          <YAxis stroke="#71717a" tick={{ fill: '#a1a1aa', fontSize: 11 }} width={36} />
          <Tooltip
            contentStyle={tooltipStyle}
            labelFormatter={(label) => `Sample #${label}`}
          />
          <Line
            type="monotone"
            dataKey="v"
            stroke="#a78bfa"
            strokeWidth={2}
            dot={false}
            isAnimationActive={data.length < 3}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
