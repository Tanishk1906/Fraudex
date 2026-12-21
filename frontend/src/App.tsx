import { useEffect, useState } from 'react'
import {
  Activity,
  Bell,
  BrainCircuit,
  ChevronDown,
  CircleHelp,
  Clock3,
  LayoutDashboard,
  Network,
  Search,
  ShieldAlert,
  ShieldCheck,
  Users,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { checkApiHealth } from './services/api'
import FraudPrediction from './pages/FraudPrediction'
import AccountInvestigation from './pages/AccountInvestigation'

type Page = 'Dashboard' | 'Fraud Prediction' | 'Account Investigation'

const chartData = [
  { time: '00:00', transactions: 120, flagged: 8 },
  { time: '04:00', transactions: 180, flagged: 12 },
  { time: '08:00', transactions: 320, flagged: 18 },
  { time: '12:00', transactions: 260, flagged: 14 },
  { time: '16:00', transactions: 420, flagged: 25 },
  { time: '20:00', transactions: 360, flagged: 19 },
  { time: '23:59', transactions: 480, flagged: 31 },
]

const navigation = [
  { label: 'Dashboard', icon: LayoutDashboard },
  { label: 'Fraud Prediction', icon: BrainCircuit },
  { label: 'Account Investigation', icon: Users },
  { label: 'Relationship Tracing', icon: Network },
]

const transactions = [
  { id: 'TXN-80421', account: 'C1000000639', type: 'CASH_OUT', amount: '₹2,44,486.46', status: 'Legitimate', color: 'green' },
  { id: 'TXN-80420', account: 'C1834927102', type: 'TRANSFER', amount: '₹85,200.00', status: 'Review', color: 'yellow' },
  { id: 'TXN-80419', account: 'C7821045193', type: 'CASH_OUT', amount: '₹1,20,000.00', status: 'Flagged', color: 'red' },
  { id: 'TXN-80418', account: 'C2948156201', type: 'PAYMENT', amount: '₹4,500.00', status: 'Legitimate', color: 'green' },
]

function App() {
  const [activePage, setActivePage] = useState<Page>('Dashboard')
  const [apiStatus, setApiStatus] = useState<
    'checking' | 'online' | 'offline'
  >('checking')

  useEffect(() => {
    checkApiHealth()
      .then(() => setApiStatus('online'))
      .catch(() => setApiStatus('offline'))
  }, [])

  return (
    <div className="min-h-screen bg-[#080d18] text-slate-100">
      <aside className="fixed inset-y-0 left-0 z-20 hidden w-64 border-r border-white/[0.07] bg-[#0b1220] lg:flex lg:flex-col">
        <div className="flex h-20 items-center gap-3 border-b border-white/[0.07] px-6">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-400/10 text-cyan-400">
            <ShieldCheck size={23} />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">FraudEx</h1>
            <p className="text-[10px] uppercase tracking-[0.2em] text-slate-500">
              Intelligence platform
            </p>
          </div>
        </div>

        <div className="px-4 pt-8">
          <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">
            Workspace
          </p>
          <nav className="space-y-1">
            {navigation.map(({ label, icon: Icon }) => {
              const implemented =
                label === 'Dashboard' ||
                label === 'Fraud Prediction' ||
                label === 'Account Investigation'
              const isActive = activePage === label

              return (
                <button
                  key={label}
                  type="button"
                  disabled={!implemented}
                  onClick={() => {
                    if (
                      label === 'Dashboard' ||
                      label === 'Fraud Prediction' ||
                      label === 'Account Investigation'
                    ) {
                      setActivePage(label)
                    }
                  }}
                  className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm transition ${
                    isActive
                      ? 'bg-cyan-400/10 font-medium text-cyan-300'
                      : implemented
                        ? 'text-slate-400 hover:bg-white/[0.04] hover:text-slate-200'
                        : 'cursor-not-allowed text-slate-600'
                  }`}
                >
                  <Icon size={18} />
                  {label}
                  {!implemented && (
                    <span className="ml-auto text-[9px] uppercase tracking-wider text-slate-600">
                      Soon
                    </span>
                  )}
                  {isActive && (
                    <span className="ml-auto h-1.5 w-1.5 rounded-full bg-cyan-400" />
                  )}
                </button>
              )
            })}
          </nav>
        </div>

        <div className="mt-auto p-4">
          <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] p-4">
            <div className="mb-2 flex items-center gap-2 text-cyan-300">
              <CircleHelp size={16} />
              <span className="text-xs font-semibold">FraudEx workspace</span>
            </div>
            <p className="text-xs leading-5 text-slate-500">
              Transaction intelligence and account investigation.
            </p>
            <div className="mt-4 flex items-center gap-2 text-[10px] text-slate-500">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              Local environment
            </div>
          </div>
        </div>
      </aside>

      <main className="lg:pl-64">
        <header className="sticky top-0 z-10 flex h-20 items-center justify-between border-b border-white/[0.07] bg-[#080d18]/90 px-5 backdrop-blur-xl md:px-8">
          <div>
            <p className="text-xs text-slate-500">Workspace / Overview</p>

            <p className="mt-1 flex items-center gap-2 text-[10px]">
              <span
                className={`h-2 w-2 rounded-full ${
                  apiStatus === 'online'
                    ? 'bg-emerald-400'
                    : apiStatus === 'offline'
                      ? 'bg-rose-400'
                      : 'bg-amber-400'
                }`}
              />
              API {apiStatus}
            </p>

            <h2 className="mt-1 text-lg font-semibold">{activePage}</h2>
          </div>

          <div className="flex items-center gap-3">
            <button className="hidden items-center gap-2 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-xs text-slate-400 sm:flex">
              <Search size={15} />
              Search
              <span className="rounded border border-white/10 px-1.5 py-0.5 text-[10px]">
                ⌘ K
              </span>
            </button>

            <button
              aria-label="Notifications"
              className="relative rounded-lg border border-white/10 p-2.5 text-slate-400"
            >
              <Bell size={17} />
              <span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-cyan-400" />
            </button>

            <div className="flex items-center gap-2 border-l border-white/10 pl-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-cyan-400 to-blue-600 text-xs font-bold text-slate-950">
                FX
              </div>
              <div className="hidden sm:block">
                <p className="text-xs font-medium">Analyst</p>
                <p className="text-[10px] text-slate-500">Administrator</p>
              </div>
              <ChevronDown size={14} className="hidden text-slate-500 sm:block" />
            </div>
          </div>
        </header>

        {activePage === 'Dashboard' ? (
          <div className="mx-auto max-w-[1500px] space-y-7 p-5 md:p-8">
            <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
              <div>
                <p className="text-sm text-slate-400">Welcome to FraudEx</p>
                <h2 className="mt-1 text-2xl font-bold tracking-tight md:text-3xl">
                  Fraud intelligence overview
                </h2>
                <p className="mt-2 text-sm text-slate-500">
                  Monitor transactions, detect anomalies, and investigate account relationships.
                </p>
              </div>

              <div className="flex items-center gap-2 self-start rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-xs text-slate-400 sm:self-auto">
                <Activity size={14} className="text-cyan-400" />
                Preview dashboard
              </div>
            </section>

            <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard title="Transactions analyzed" value="—" detail="Awaiting live overview data" icon={Activity} />
              <StatCard title="Fraud alerts" value="—" detail="Awaiting live overview data" icon={ShieldAlert} />
              <StatCard title="Accounts investigated" value="—" detail="Available through account lookup" icon={Users} />
              <StatCard title="Model status" value="Ready" detail="XGBoost prediction service" icon={BrainCircuit} />
            </section>

            <section className="grid gap-5 xl:grid-cols-3">
              <div className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5 xl:col-span-2 md:p-6">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="font-semibold">Transaction activity</h3>
                    <p className="mt-1 text-xs text-slate-500">
                      Illustrative chart — live analytics not connected yet
                    </p>
                  </div>
                  <span className="rounded-lg border border-white/10 px-3 py-1.5 text-xs text-slate-400">
                    Sample data
                  </span>
                </div>

                <div className="mt-6 h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData}>
                      <defs>
                        <linearGradient id="transactionFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.25} />
                          <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid stroke="#ffffff0c" vertical={false} />
                      <XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                      <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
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

                <div className="mt-3 flex items-center gap-5 text-xs text-slate-500">
                  <span className="flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full bg-cyan-400" />
                    Transactions
                  </span>
                  <span className="flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full bg-rose-400" />
                    Flagged (sample only)
                  </span>
                </div>
              </div>

              <div className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5 md:p-6">
                <h3 className="font-semibold">Detection engine</h3>
                <p className="mt-1 text-xs text-slate-500">
                  Current prediction configuration
                </p>

                <div className="mt-7 flex items-center justify-center">
                  <div className="flex h-36 w-36 flex-col items-center justify-center rounded-full border-[7px] border-cyan-400/20">
                    <BrainCircuit size={27} className="text-cyan-400" />
                    <span className="mt-2 text-lg font-bold">XGBoost</span>
                    <span className="text-[10px] text-emerald-400">Loaded</span>
                  </div>
                </div>

                <div className="mt-7 space-y-4">
                  <InfoRow label="Decision threshold" value="0.933448" />
                  <InfoRow label="Prediction endpoint" value="/api/v1/predictions" />
                  <InfoRow label="Model type" value="Binary classifier" />
                </div>
              </div>
            </section>

            <section className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#0d1524]">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] p-5 md:px-6">
                <div>
                  <h3 className="font-semibold">Recent transactions</h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Illustrative UI rows — not live database records
                  </p>
                </div>
                <button className="text-xs font-medium text-cyan-300">View all</button>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full min-w-[700px] text-left text-xs">
                  <thead className="bg-white/[0.02] text-[10px] uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="px-6 py-4 font-medium">Transaction ID</th>
                      <th className="px-6 py-4 font-medium">Account</th>
                      <th className="px-6 py-4 font-medium">Type</th>
                      <th className="px-6 py-4 font-medium">Amount</th>
                      <th className="px-6 py-4 font-medium">Status</th>
                    </tr>
                  </thead>

                  <tbody className="divide-y divide-white/[0.05]">
                    {transactions.map((transaction) => (
                      <tr key={transaction.id} className="text-slate-300">
                        <td className="px-6 py-4 font-mono text-slate-400">
                          {transaction.id}
                        </td>
                        <td className="px-6 py-4 font-mono">{transaction.account}</td>
                        <td className="px-6 py-4">{transaction.type}</td>
                        <td className="px-6 py-4 font-medium">{transaction.amount}</td>
                        <td className="px-6 py-4">
                          <span
                            className={`rounded-full px-2.5 py-1 text-[10px] font-medium ${
                              transaction.color === 'green'
                                ? 'bg-emerald-400/10 text-emerald-400'
                                : transaction.color === 'yellow'
                                  ? 'bg-amber-400/10 text-amber-300'
                                  : 'bg-rose-400/10 text-rose-400'
                            }`}
                          >
                            {transaction.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <footer className="flex flex-wrap items-center justify-between gap-2 pb-3 text-[10px] text-slate-600">
              <span>FraudEx · Transaction intelligence platform</span>
              <span className="flex items-center gap-2">
                <Clock3 size={12} />
                Local development environment
              </span>
            </footer>
          </div>
        ) : activePage === 'Fraud Prediction' ? (
          <div className="mx-auto max-w-[1500px] p-5 md:p-8">
            <FraudPrediction />
          </div>
        ) : (
          <div className="mx-auto max-w-[1500px] p-5 md:p-8">
            <AccountInvestigation />
          </div>
        )}
      </main>
    </div>
  )
}

function StatCard({
  title,
  value,
  detail,
  icon: Icon,
}: {
  title: string
  value: string
  detail: string
  icon: typeof Activity
}) {
  return (
    <div className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5">
      <div className="flex items-center justify-between">
        <p className="text-xs text-slate-400">{title}</p>
        <div className="rounded-lg bg-cyan-400/10 p-2 text-cyan-300">
          <Icon size={17} />
        </div>
      </div>
      <p className="mt-5 text-2xl font-bold tracking-tight">{value}</p>
      <p className="mt-1 text-[11px] text-slate-500">{detail}</p>
    </div>
  )
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-white/[0.06] pb-3 last:border-0">
      <span className="text-xs text-slate-500">{label}</span>
      <span className="text-right font-mono text-[10px] text-slate-300">
        {value}
      </span>
    </div>
  )
}

export default App