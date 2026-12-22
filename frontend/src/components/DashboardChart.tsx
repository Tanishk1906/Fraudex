import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

interface DashboardChartProps {
  data: {
    step: number
    transactions: number
    total_amount: number
  }[]
}

export default function DashboardChart({ data }: DashboardChartProps) {
  const chartData = data.map((item) => ({
    step: item.step,
    transactions: item.transactions,
  }))

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData}>
          <defs>
            <linearGradient id="transactionFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.25} />
              <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
            </linearGradient>
          </defs>

          <CartesianGrid stroke="#ffffff0c" vertical={false} />

          <XAxis
            dataKey="step"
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
            formatter={(value) => [
              Number(value).toLocaleString('en-IN'),
              'Transactions',
            ]}
            labelFormatter={(label) => `Step ${label}`}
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