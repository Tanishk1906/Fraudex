
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

const chartData = [
  { time: '00:00', transactions: 120, flagged: 8 },
  { time: '04:00', transactions: 180, flagged: 12 },
  { time: '08:00', transactions: 320, flagged: 18 },
  { time: '12:00', transactions: 260, flagged: 14 },
  { time: '16:00', transactions: 420, flagged: 25 },
  { time: '20:00', transactions: 360, flagged: 19 },
  { time: '23:59', transactions: 480, flagged: 31 },
]

function DashboardChart() {
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData}>
          <defs>
            <linearGradient
              id="transactionFill"
              x1="0"
              y1="0"
              x2="0"
              y2="1"
            >
              <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.25} />
              <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
            </linearGradient>
          </defs>

          <CartesianGrid stroke="#ffffff0c" vertical={false} />

          <XAxis
            dataKey="time"
            tick={{ fill: '#64748b', fontSize: 11 }}
            axisLine={false}
            tickLine={false}
          />

          <YAxis
            tick={{ fill: '#64748b', fontSize: 11 }}
            axisLine={false}
            tickLine={false}
          />

          <Tooltip
            contentStyle={{
              background: '#111c2e',
              border: '1px solid #263449',
              borderRadius: 10,
              color: '#e2e8f0',
            }}
          />

          <Area
            type="monotone"
            dataKey="transactions"
            stroke="#22d3ee"
            strokeWidth={2}
            fill="url(#transactionFill)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

export default DashboardChart
