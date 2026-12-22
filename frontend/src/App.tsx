
import { lazy, Suspense, useEffect, useState } from 'react'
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
  ShieldCheck,
  Users,
} from 'lucide-react'
import {
  checkApiHealth,
  getDashboardAnalytics,
} from './services/api'
import type { DashboardAnalytics } from './types/api'

const DashboardChart = lazy(() => import('./components/DashboardChart'))
const FraudPrediction = lazy(() => import('./pages/FraudPrediction'))
const AccountInvestigation = lazy(
  () => import('./pages/AccountInvestigation'),
)
const RelationshipTracing = lazy(
  () => import('./pages/RelationshipTracing'),
)

type Page =
  | 'Dashboard'
  | 'Fraud Prediction'
  | 'Account Investigation'
  | 'Relationship Tracing'

const navigation = [
  { label: 'Dashboard', icon: LayoutDashboard },
  { label: 'Fraud Prediction', icon: BrainCircuit },
  { label: 'Account Investigation', icon: Users },
  { label: 'Relationship Tracing', icon: Network },
]

const transactions = [
  {
    id: 'TXN-80421',
    account: 'C1000000639',
    type: 'CASH_OUT',
    amount: '₹2,44,486.46',
    status: 'Illustrative',
    color: 'green',
  },
  {
    id: 'TXN-80420',
    account: 'C1834927102',
    type: 'TRANSFER',
    amount: '₹85,200.00',
    status: 'Illustrative',
    color: 'yellow',
  },
  {
    id: 'TXN-80419',
    account: 'C7821045193',
    type: 'CASH_OUT',
    amount: '₹1,20,000.00',
    status: 'Illustrative',
    color: 'red',
  },
  {
    id: 'TXN-80418',
    account: 'C2948156201',
    type: 'PAYMENT',
    amount: '₹4,500.00',
    status: 'Illustrative',
    color: 'green',
  },
]

function PageLoading() {
  return (
    <div className="flex min-h-[300px] items-center justify-center">
      <div className="flex items-center gap-3 text-sm text-slate-400">
        <span className="h-5 w-5 animate-spin rounded-full border-2 border-cyan-400 border-t-transparent" />
        Loading page...
      </div>
    </div>
  )
}

function formatNumber(value: number) {
  return new Intl.NumberFormat('en-IN').format(value)
}

function formatCurrency(value: number, compact = false) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    notation: compact ? 'compact' : 'standard',
    maximumFractionDigits: compact ? 2 : 2,
  }).format(value)
}

function App() {
  const [activePage, setActivePage] = useState<Page>('Dashboard')

  const [apiStatus, setApiStatus] = useState<
    'checking' | 'online' | 'offline'
  >('checking')

  const [analytics, setAnalytics] =
    useState<DashboardAnalytics | null>(null)

  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState('')

  useEffect(() => {
    checkApiHealth()
      .then(() => setApiStatus('online'))
      .catch(() => setApiStatus('offline'))

    getDashboardAnalytics()
      .then((data) => {
        setAnalytics(data)
        setAnalyticsError('')
      })
      .catch((error: unknown) => {
        setAnalyticsError(
          error instanceof Error
            ? error.message
            : 'Unable to load dashboard analytics.',
        )
      })
      .finally(() => setAnalyticsLoading(false))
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
              const isActive = activePage === label

              return (
                <button
                  key={label}
                  type="button"
                  onClick={() => setActivePage(label as Page)}
                  className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm transition ${
                    isActive
                      ? 'bg-cyan-400/10 font-medium text-cyan-300'
                      : 'text-slate-400 hover:bg-white/[0.04] hover:text-slate-200'
                  }`}
                >
                  <Icon size={18} />
                  {label}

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
                Ctrl K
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
                  Historical transaction analytics and account investigation.
                </p>
              </div>

              <div className="flex items-center gap-2 self-start rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-xs text-slate-400 sm:self-auto">
                <Activity size={14} className="text-cyan-400" />
                PaySim historical dataset
              </div>
            </section>

            {analyticsError && (
              <div className="rounded-xl border border-rose-500/20 bg-rose-500/10 p-4 text-sm text-rose-300">
                Dashboard analytics unavailable: {analyticsError}
              </div>
            )}

            <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard
                title="Total transactions"
                value={
                  analyticsLoading
                    ? '...'
                    : analytics
                      ? formatNumber(analytics.total_transactions)
                      : '—'
                }
                detail="Historical dataset records"
                icon={Activity}
              />

              <StatCard
                title="Transaction volume"
                value={
                  analyticsLoading
                    ? '...'
                    : analytics
                      ? formatCurrency(analytics.total_amount, true)
                      : '—'
                }
                detail="Sum of recorded transaction amounts"
                icon={BrainCircuit}
              />

              <StatCard
                title="Average transaction"
                value={
                  analyticsLoading
                    ? '...'
                    : analytics
                      ? formatCurrency(analytics.average_transaction_amount)
                      : '—'
                }
                detail="Average amount per transaction"
                icon={Users}
              />

              <StatCard
                title="Dataset steps"
                value={
                  analyticsLoading
                    ? '...'
                    : analytics
                      ? formatNumber(analytics.total_steps)
                      : '—'
                }
                detail="Distinct dataset time steps"
                icon={Clock3}
              />
            </section>

            <section className="grid gap-5 xl:grid-cols-3">
              <div className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5 xl:col-span-2 md:p-6">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="font-semibold">Transaction activity</h3>
                    <p className="mt-1 text-xs text-slate-500">
                      Actual transaction counts grouped by dataset step
                    </p>
                  </div>

                  <span className="rounded-lg border border-white/10 px-3 py-1.5 text-xs text-cyan-300">
                    Historical data
                  </span>
                </div>

                <div className="mt-6">
                  {analyticsLoading ? (
                    <PageLoading />
                  ) : analytics ? (
                    <Suspense fallback={<PageLoading />}>
                      <DashboardChart data={analytics.transaction_trend} />
                    </Suspense>
                  ) : (
                    <div className="flex h-64 items-center justify-center text-sm text-slate-500">
                      Analytics data unavailable.
                    </div>
                  )}
                </div>

                <div className="mt-3 flex items-center gap-5 text-xs text-slate-500">
                  <span className="flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full bg-cyan-400" />
                    Transactions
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
                  <InfoRow
                    label="Prediction endpoint"
                    value="/api/v1/predictions"
                  />
                  <InfoRow label="Model type" value="Binary classifier" />
                </div>
              </div>
            </section>

            <section className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#0d1524]">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] p-5 md:px-6">
                <div>
                  <h3 className="font-semibold">Illustrative transactions</h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Example UI records — not retrieved from the database
                  </p>
                </div>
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
                        <td className="px-6 py-4 font-mono">
                          {transaction.account}
                        </td>
                        <td className="px-6 py-4">{transaction.type}</td>
                        <td className="px-6 py-4 font-medium">
                          {transaction.amount}
                        </td>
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
        ) : (
          <div className="mx-auto max-w-[1500px] p-5 md:p-8">
            <Suspense fallback={<PageLoading />}>
              {activePage === 'Fraud Prediction' && <FraudPrediction />}
              {activePage === 'Account Investigation' && (
                <AccountInvestigation />
              )}
              {activePage === 'Relationship Tracing' && (
                <RelationshipTracing />
              )}
            </Suspense>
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
