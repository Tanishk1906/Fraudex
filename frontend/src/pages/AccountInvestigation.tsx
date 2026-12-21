
import { useState, type FormEvent } from 'react'
import {
  Search,
  UserRound,
  ArrowDownLeft,
  ArrowUpRight,
  Network,
  Loader2,
  AlertCircle,
} from 'lucide-react'

import {
  getAccountSummary,
  getAccountTransactions,
  getConnectedAccounts,
  getRelationshipTrace,
} from '../services/api'

import type {
  AccountSummary,
  AccountTransaction,
  ConnectedAccount,
  RelationshipTraceResponse,
} from '../types/api'

type Direction = 'incoming' | 'outgoing'

const inputClass =
  'w-full rounded-xl border border-white/10 bg-[#080d18] px-4 py-3 text-sm text-slate-100 outline-none focus:border-cyan-400'

function formatAmount(value: number): string {
  return new Intl.NumberFormat('en-IN', {
    maximumFractionDigits: 2,
  }).format(value)
}

function AccountInvestigation() {
  const [accountId, setAccountId] = useState('')
  const [summary, setSummary] = useState<AccountSummary | null>(null)
  const [transactions, setTransactions] = useState<AccountTransaction[]>([])
  const [connections, setConnections] = useState<ConnectedAccount[]>([])
  const [trace, setTrace] = useState<RelationshipTraceResponse | null>(null)
  const [direction, setDirection] = useState<Direction>('outgoing')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const id = accountId.trim()
    if (!id) return

    setLoading(true)
    setError('')
    setSummary(null)
    setTransactions([])
    setConnections([])
    setTrace(null)

    try {
      const [account, history, connected, relationshipTrace] =
        await Promise.all([
          getAccountSummary(id),
          getAccountTransactions(id, direction),
          getConnectedAccounts(id),
          getRelationshipTrace(id),
        ])

      setSummary(account)
      setTransactions(history)
      setConnections(connected)
      setTrace(relationshipTrace)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to retrieve account information.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-7">
      <section>
        <div className="flex items-center gap-2 text-cyan-300">
          <UserRound size={19} />
          <span className="text-xs font-semibold uppercase tracking-widest">
            Investigation
          </span>
        </div>

        <h2 className="mt-3 text-2xl font-bold md:text-3xl">
          Account Investigation
        </h2>

        <p className="mt-2 text-sm text-slate-400">
          Investigate account activity, transaction history and connected
          account relationships.
        </p>
      </section>

      <section className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5 md:p-6">
        <form
          onSubmit={handleSearch}
          className="flex flex-col gap-3 sm:flex-row"
        >
          <div className="relative flex-1">
            <Search
              size={17}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500"
            />
            <input
              value={accountId}
              onChange={(event) => setAccountId(event.target.value)}
              placeholder="Enter account ID (e.g. C1000000639)"
              className={`${inputClass} pl-11`}
              required
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="flex items-center justify-center gap-2 rounded-xl bg-cyan-400 px-6 py-3 text-sm font-bold text-slate-950 hover:bg-cyan-300 disabled:opacity-60"
          >
            {loading ? (
              <Loader2 size={17} className="animate-spin" />
            ) : (
              <Search size={17} />
            )}
            {loading ? 'Investigating...' : 'Investigate account'}
          </button>
        </form>

        {error && (
          <div className="mt-4 flex items-start gap-2 rounded-xl border border-rose-400/20 bg-rose-400/10 p-4 text-sm text-rose-300">
            <AlertCircle size={18} className="shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </section>

      {summary && (
        <>
          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              label="Total transactions"
              value={summary.total_transactions}
            />
            <MetricCard
              label="Outgoing transactions"
              value={summary.outgoing_count}
            />
            <MetricCard
              label="Incoming transactions"
              value={summary.incoming_count}
            />
            <MetricCard
              label="Active step range"
              value={`${summary.first_active_step} – ${summary.last_active_step}`}
            />
          </section>

          <section className="grid gap-4 md:grid-cols-2">
            <MetricCard
              label="Total outgoing amount"
              value={formatAmount(summary.outgoing_amount)}
            />
            <MetricCard
              label="Total incoming amount"
              value={formatAmount(summary.incoming_amount)}
            />
          </section>

          <section className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h3 className="font-semibold">Transaction history</h3>

              <div className="flex gap-2">
                <button
                  onClick={() => setDirection('outgoing')}
                  className={`rounded-lg px-3 py-2 text-xs ${
                    direction === 'outgoing'
                      ? 'bg-cyan-400 text-slate-950'
                      : 'bg-white/5 text-slate-400'
                  }`}
                >
                  Outgoing
                </button>

                <button
                  onClick={() => setDirection('incoming')}
                  className={`rounded-lg px-3 py-2 text-xs ${
                    direction === 'incoming'
                      ? 'bg-cyan-400 text-slate-950'
                      : 'bg-white/5 text-slate-400'
                  }`}
                >
                  Incoming
                </button>
              </div>
            </div>

            <div className="mt-5 overflow-x-auto">
              <table className="w-full min-w-[650px] text-left text-xs">
                <thead className="text-slate-500">
                  <tr>
                    <th className="pb-3">Transaction ID</th>
                    <th className="pb-3">Step</th>
                    <th className="pb-3">Type</th>
                    <th className="pb-3">Counterparty</th>
                    <th className="pb-3 text-right">Amount</th>
                  </tr>
                </thead>

                <tbody>
                  {transactions.map((transaction) => (
                    <tr
                      key={transaction.transaction_id}
                      className="border-t border-white/[0.06] text-slate-300"
                    >
                      <td className="py-3">
                        {transaction.transaction_id}
                      </td>
                      <td className="py-3">{transaction.step}</td>
                      <td className="py-3">
                        {transaction.transaction_type}
                      </td>
                      <td className="py-3">
                        {transaction.counterparty_id}
                      </td>
                      <td className="py-3 text-right">
                        {formatAmount(transaction.amount)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {transactions.length === 0 && (
                <p className="py-6 text-center text-xs text-slate-500">
                  No transactions found for this direction.
                </p>
              )}
            </div>
          </section>

          <section className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5">
            <div className="flex items-center gap-2">
              <Network size={18} className="text-cyan-300" />
              <h3 className="font-semibold">Connected accounts</h3>
            </div>

            <div className="mt-5 space-y-3">
              {connections.map((connection) => (
                <div
                  key={connection.counterparty_id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-white/[0.03] p-4"
                >
                  <div>
                    <p className="text-sm font-medium">
                      {connection.counterparty_id}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      {connection.transaction_count} transactions
                    </p>
                  </div>

                  <p className="text-sm font-semibold text-slate-200">
                    {formatAmount(connection.total_amount)}
                  </p>
                </div>
              ))}

              {connections.length === 0 && (
                <p className="text-xs text-slate-500">
                  No connected accounts found.
                </p>
              )}
            </div>
          </section>

          <section className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5">
            <h3 className="font-semibold">Chronological relationship tracing</h3>
            <p className="mt-1 text-xs text-slate-500">
              Two-hop relationships from this account.
            </p>

            <div className="mt-5 space-y-4">
              {trace?.paths.map((path) => (
                <div
                  key={`${path.first_transaction_id}-${path.second_transaction_id}`}
                  className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-4"
                >
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="rounded-lg bg-cyan-400/10 px-3 py-2 text-cyan-300">
                      {path.source_account}
                    </span>
                    <ArrowUpRight size={15} className="text-slate-500" />
                    <span className="rounded-lg bg-violet-400/10 px-3 py-2 text-violet-300">
                      {path.bridge_account}
                    </span>
                    <ArrowDownLeft size={15} className="text-slate-500" />
                    <span className="rounded-lg bg-emerald-400/10 px-3 py-2 text-emerald-300">
                      {path.destination_account}
                    </span>
                  </div>

                  <div className="mt-4 grid gap-3 text-xs sm:grid-cols-2">
                    <p className="text-slate-400">
                      First: Step {path.first_step} · {path.first_transaction_type}
                      {' · '}
                      {formatAmount(path.first_amount)}
                    </p>
                    <p className="text-slate-400">
                      Second: Step {path.second_step} · {path.second_transaction_type}
                      {' · '}
                      {formatAmount(path.second_amount)}
                    </p>
                  </div>
                </div>
              ))}

              {trace && trace.paths_found === 0 && (
                <p className="text-xs text-slate-500">
                  No chronological two-hop relationships found.
                </p>
              )}
            </div>
          </section>

          <p className="text-[11px] leading-5 text-slate-500">
            Relationship paths show chronological transaction connections.
            They do not establish actual fund flow or prove fraudulent activity.
            Account investigation data does not expose fraud labels.
          </p>
        </>
      )}
    </div>
  )
}

function MetricCard({
  label,
  value,
}: {
  label: string
  value: string | number
}) {
  return (
    <div className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-3 text-2xl font-bold text-slate-100">
        {typeof value === 'number' ? value.toLocaleString('en-IN') : value}
      </p>
    </div>
  )
}

export default AccountInvestigation
