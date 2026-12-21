
import { useState, type FormEvent } from 'react'
import { AlertTriangle, BrainCircuit, CheckCircle2, Loader2, ShieldAlert } from 'lucide-react'
import { predictTransaction } from '../services/api'
import type {
  TransactionPredictionRequest,
  TransactionPredictionResponse,
  TransactionType,
} from '../types/api'

const initialForm: TransactionPredictionRequest = {
  step: 249,
  type: 'CASH_OUT',
  amount: 1000,
  oldbalanceOrg: 5000,
  newbalanceOrig: 4000,
  oldbalanceDest: 10000,
  newbalanceDest: 11000,
}

const inputClass =
  'mt-2 w-full rounded-xl border border-white/10 bg-[#080d18] px-4 py-3 text-sm text-slate-100 outline-none transition focus:border-cyan-400'

function FraudPrediction() {
  const [form, setForm] = useState<TransactionPredictionRequest>(initialForm)
  const [result, setResult] = useState<TransactionPredictionResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  function updateNumber(
    field: Exclude<keyof TransactionPredictionRequest, 'type'>,
    value: string,
  ) {
    setForm((current) => ({
      ...current,
      [field]: value === '' ? 0 : Number(value),
    }))
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    try {
      const prediction = await predictTransaction(form)
      setResult(prediction)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to process this prediction.',
      )
    } finally {
      setLoading(false)
    }
  }

  const probability = result
    ? (result.fraud_probability * 100).toFixed(2)
    : '0.00'

  return (
    <div className="space-y-7">
      <section>
        <div className="flex items-center gap-2 text-cyan-300">
          <BrainCircuit size={19} />
          <span className="text-xs font-semibold uppercase tracking-widest">
            Machine learning
          </span>
        </div>
        <h2 className="mt-3 text-2xl font-bold md:text-3xl">
          Fraud Prediction
        </h2>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
          Submit transaction details to evaluate its fraud probability using
          the trained XGBoost classification model.
        </p>
      </section>

      <div className="grid gap-5 xl:grid-cols-3">
        <section className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5 md:p-7 xl:col-span-2">
          <div className="mb-6">
            <h3 className="font-semibold">Transaction details</h3>
            <p className="mt-1 text-xs text-slate-500">
              Enter the transaction features required by the prediction API.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <label htmlFor="step" className="text-xs text-slate-400">
                  Transaction step
                </label>
                <input
                  id="step"
                  type="number"
                  min="1"
                  required
                  value={form.step}
                  onChange={(e) => updateNumber('step', e.target.value)}
                  className={inputClass}
                />
              </div>

              <div>
                <label htmlFor="type" className="text-xs text-slate-400">
                  Transaction type
                </label>
                <select
                  id="type"
                  value={form.type}
                  onChange={(e) =>
                    setForm((current) => ({
                      ...current,
                      type: e.target.value as TransactionType,
                    }))
                  }
                  className={inputClass}
                >
                  <option value="CASH_OUT">CASH_OUT</option>
                  <option value="TRANSFER">TRANSFER</option>
                  <option value="CASH_IN">CASH_IN</option>
                  <option value="PAYMENT">PAYMENT</option>
                  <option value="DEBIT">DEBIT</option>
                </select>
              </div>

              <div>
                <label htmlFor="amount" className="text-xs text-slate-400">
                  Transaction amount
                </label>
                <input
                  id="amount"
                  type="number"
                  min="0"
                  step="any"
                  required
                  value={form.amount}
                  onChange={(e) => updateNumber('amount', e.target.value)}
                  className={inputClass}
                />
              </div>

              <div>
                <label htmlFor="oldbalanceOrg" className="text-xs text-slate-400">
                  Sender balance before
                </label>
                <input
                  id="oldbalanceOrg"
                  type="number"
                  min="0"
                  step="any"
                  required
                  value={form.oldbalanceOrg}
                  onChange={(e) => updateNumber('oldbalanceOrg', e.target.value)}
                  className={inputClass}
                />
              </div>

              <div>
                <label htmlFor="newbalanceOrig" className="text-xs text-slate-400">
                  Sender balance after
                </label>
                <input
                  id="newbalanceOrig"
                  type="number"
                  min="0"
                  step="any"
                  required
                  value={form.newbalanceOrig}
                  onChange={(e) => updateNumber('newbalanceOrig', e.target.value)}
                  className={inputClass}
                />
              </div>

              <div>
                <label htmlFor="oldbalanceDest" className="text-xs text-slate-400">
                  Receiver balance before
                </label>
                <input
                  id="oldbalanceDest"
                  type="number"
                  min="0"
                  step="any"
                  required
                  value={form.oldbalanceDest}
                  onChange={(e) => updateNumber('oldbalanceDest', e.target.value)}
                  className={inputClass}
                />
              </div>

              <div>
                <label htmlFor="newbalanceDest" className="text-xs text-slate-400">
                  Receiver balance after
                </label>
                <input
                  id="newbalanceDest"
                  type="number"
                  min="0"
                  step="any"
                  required
                  value={form.newbalanceDest}
                  onChange={(e) => updateNumber('newbalanceDest', e.target.value)}
                  className={inputClass}
                />
              </div>
            </div>

            {error && (
              <div className="flex items-start gap-3 rounded-xl border border-rose-400/20 bg-rose-400/10 p-4 text-sm text-rose-300">
                <AlertTriangle size={18} className="mt-0.5 shrink-0" />
                <p>{error}</p>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-400 px-5 py-3.5 text-sm font-bold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto"
            >
              {loading ? (
                <>
                  <Loader2 size={17} className="animate-spin" />
                  Analyzing transaction...
                </>
              ) : (
                <>
                  <BrainCircuit size={17} />
                  Analyze transaction
                </>
              )}
            </button>
          </form>
        </section>

        <section className="rounded-2xl border border-white/[0.07] bg-[#0d1524] p-5 md:p-6">
          <h3 className="font-semibold">Prediction result</h3>
          <p className="mt-1 text-xs text-slate-500">
            Output from the XGBoost model
          </p>

          {!result && !loading && (
            <div className="flex min-h-72 flex-col items-center justify-center text-center">
              <div className="rounded-2xl bg-cyan-400/10 p-4 text-cyan-300">
                <ShieldAlert size={32} />
              </div>
              <p className="mt-4 text-sm font-medium text-slate-300">
                Awaiting transaction
              </p>
              <p className="mt-2 max-w-52 text-xs leading-5 text-slate-500">
                Submit transaction details to see its predicted fraud probability.
              </p>
            </div>
          )}

          {loading && (
            <div className="flex min-h-72 flex-col items-center justify-center text-cyan-300">
              <Loader2 size={35} className="animate-spin" />
              <p className="mt-4 text-sm">Running prediction...</p>
            </div>
          )}

          {result && (
            <div className="mt-7 space-y-6">
              <div
                className={`rounded-2xl border p-5 ${
                  result.is_flagged
                    ? 'border-rose-400/20 bg-rose-400/10'
                    : 'border-emerald-400/20 bg-emerald-400/10'
                }`}
              >
                <div className="flex items-center gap-2">
                  {result.is_flagged ? (
                    <ShieldAlert size={20} className="text-rose-400" />
                  ) : (
                    <CheckCircle2 size={20} className="text-emerald-400" />
                  )}
                  <span
                    className={`text-xs font-semibold ${
                      result.is_flagged
                        ? 'text-rose-400'
                        : 'text-emerald-400'
                    }`}
                  >
                    {result.prediction}
                  </span>
                </div>

                <p className="mt-5 text-4xl font-bold tracking-tight">
                  {probability}%
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  Predicted fraud probability
                </p>
              </div>

              <div>
                <div className="mb-2 flex justify-between text-xs">
                  <span className="text-slate-400">Fraud probability</span>
                  <span className="font-semibold">{probability}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-white/10">
                  <div
                    className={`h-full rounded-full ${
                      result.is_flagged ? 'bg-rose-400' : 'bg-emerald-400'
                    }`}
                    style={{
                      width: `${Math.min(result.fraud_probability * 100, 100)}%`,
                    }}
                  />
                </div>
              </div>

              <div className="space-y-4 border-t border-white/[0.07] pt-5">
                <ResultRow
                  label="Model threshold"
                  value={`${(result.threshold * 100).toFixed(4)}%`}
                />
                <ResultRow
                  label="Classification"
                  value={result.prediction}
                />
                <ResultRow
                  label="Flagged"
                  value={result.is_flagged ? 'Yes' : 'No'}
                />
              </div>

              <p className="text-[10px] leading-5 text-slate-500">
                This is a model prediction, not proof of fraudulent activity.
                Review transaction context before taking action.
              </p>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}

function ResultRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span className="text-xs text-slate-500">{label}</span>
      <span className="text-right text-xs font-medium text-slate-200">
        {value}
      </span>
    </div>
  )
}

export default FraudPrediction
