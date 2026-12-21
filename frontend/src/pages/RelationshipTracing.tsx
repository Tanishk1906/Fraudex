import { useState } from 'react'
import { GitBranch, Search, ArrowRight, LoaderCircle, AlertCircle } from 'lucide-react'
import { getRelationshipTrace } from '../services/api'
import type { RelationshipTraceResponse } from '../types/api'

function formatAmount(amount: number) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(amount)
}

export default function RelationshipTracing() {
  const [accountId, setAccountId] = useState('')
  const [result, setResult] = useState<RelationshipTraceResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const trimmedId = accountId.trim()
    if (!trimmedId) return

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const data = await getRelationshipTrace(trimmedId, 50)
      setResult(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to trace relationships.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2 text-cyan-400">
          <GitBranch size={19} />
          <span className="text-xs font-semibold uppercase tracking-widest">
            Graph Investigation
          </span>
        </div>
        <h1 className="mt-2 text-2xl font-bold text-white">Relationship Tracing</h1>
        <p className="mt-1 text-sm text-slate-400">
          Trace chronological two-hop transaction relationships between customer accounts.
        </p>
      </div>

      <form
        onSubmit={handleSearch}
        className="flex flex-col gap-3 rounded-xl border border-slate-800 bg-slate-900/70 p-5 sm:flex-row"
      >
        <input
          value={accountId}
          onChange={(event) => setAccountId(event.target.value)}
          placeholder="Enter source account ID"
          className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-white outline-none placeholder:text-slate-500 focus:border-cyan-500"
        />

        <button
          type="submit"
          disabled={loading || !accountId.trim()}
          className="flex items-center justify-center gap-2 rounded-lg bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? <LoaderCircle size={17} className="animate-spin" /> : <Search size={17} />}
          Trace Relationships
        </button>
      </form>

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-300">
          <AlertCircle size={18} className="mt-0.5 shrink-0" />
          {error}
        </div>
      )}

      {result && (
        <div className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
              <p className="text-xs text-slate-400">Source account</p>
              <p className="mt-2 break-all font-mono text-sm text-white">
                {result.source_account}
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
              <p className="text-xs text-slate-400">Chronological paths found</p>
              <p className="mt-2 text-2xl font-bold text-cyan-400">
                {result.paths_found}
              </p>
            </div>
          </div>

          {result.paths.length === 0 ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-10 text-center">
              <GitBranch size={30} className="mx-auto text-slate-500" />
              <h3 className="mt-3 font-semibold text-white">No paths found</h3>
              <p className="mt-2 text-sm text-slate-400">
                No qualifying chronological two-hop relationships were found for this account.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {result.paths.map((path) => (
                <div
                  key={`${path.first_transaction_id}-${path.second_transaction_id}`}
                  className="rounded-xl border border-slate-800 bg-slate-900/70 p-5"
                >
                  <div className="mb-5 flex items-center justify-between">
                    <h3 className="font-semibold text-white">Relationship path</h3>
                    <span className="rounded-full bg-cyan-500/10 px-3 py-1 text-xs text-cyan-300">
                      {path.second_step - path.first_step} step gap
                    </span>
                  </div>

                  <div className="flex flex-col items-stretch gap-3 md:flex-row md:items-center">
                    <AccountNode label="Source" account={path.source_account} />
                    <ArrowRight className="mx-auto shrink-0 text-cyan-500 md:rotate-0" size={20} />
                    <AccountNode label="Bridge" account={path.bridge_account} />
                    <ArrowRight className="mx-auto shrink-0 text-cyan-500" size={20} />
                    <AccountNode label="Destination" account={path.destination_account} />
                  </div>

                  <div className="mt-5 grid gap-3 border-t border-slate-800 pt-4 md:grid-cols-2">
                    <TransactionDetail
                      title="First transaction"
                      id={path.first_transaction_id}
                      step={path.first_step}
                      type={path.first_transaction_type}
                      amount={path.first_amount}
                    />
                    <TransactionDetail
                      title="Second transaction"
                      id={path.second_transaction_id}
                      step={path.second_step}
                      type={path.second_transaction_type}
                      amount={path.second_amount}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {!result && !loading && !error && (
        <div className="rounded-xl border border-dashed border-slate-800 p-10 text-center">
          <GitBranch size={30} className="mx-auto text-slate-600" />
          <p className="mt-3 text-sm text-slate-400">
            Enter an account ID to discover chronological relationship paths.
          </p>
        </div>
      )}

      <p className="text-xs leading-relaxed text-slate-500">
        Investigation evidence only. A chronological relationship does not establish fund
        movement, fraud, or suspicious intent.
      </p>
    </div>
  )
}

function AccountNode({ label, account }: { label: string; account: string }) {
  return (
    <div className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 p-3">
      <p className="text-[11px] uppercase tracking-wider text-slate-500">{label}</p>
      <p className="mt-1 break-all font-mono text-xs text-white">{account}</p>
    </div>
  )
}

function TransactionDetail({
  title,
  id,
  step,
  type,
  amount,
}: {
  title: string
  id: number
  step: number
  type: string
  amount: number
}) {
  return (
    <div className="rounded-lg bg-slate-950/70 p-4">
      <p className="text-xs font-semibold text-slate-300">{title}</p>
      <div className="mt-3 space-y-2 text-xs">
        <p className="text-slate-400">Transaction ID: <span className="text-slate-200">{id}</span></p>
        <p className="text-slate-400">Step: <span className="text-slate-200">{step}</span></p>
        <p className="text-slate-400">Type: <span className="text-slate-200">{type}</span></p>
        <p className="text-slate-400">Amount: <span className="font-semibold text-white">{formatAmount(amount)}</span></p>
      </div>
    </div>
  )
}