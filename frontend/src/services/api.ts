import type {
  ApiError,
  ApiHealthResponse,
  TransactionPredictionRequest,
  TransactionPredictionResponse,
  AccountSummary,
  AccountTransaction,
  ConnectedAccount,
  RelationshipTraceResponse,
  DashboardAnalytics,
} from '../types/api'

const API_BASE_URL = 'http://127.0.0.1:8000'
const ACCOUNT_API_URL = `${API_BASE_URL}/api/v1/accounts`

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = (await response.json().catch(() => ({}))) as ApiError

    throw new Error(
      error.detail
        ? String(error.detail)
        : `API request failed with status ${response.status}`,
    )
  }

  return response.json() as Promise<T>
}

export async function checkApiHealth(): Promise<ApiHealthResponse> {
  const response = await fetch(`${API_BASE_URL}/health`)
  return handleResponse<ApiHealthResponse>(response)
}

export async function predictTransaction(
  transaction: TransactionPredictionRequest,
): Promise<TransactionPredictionResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/predictions`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(transaction),
  })

  return handleResponse<TransactionPredictionResponse>(response)
}

export async function getAccountSummary(
  accountId: string,
): Promise<AccountSummary> {
  const response = await fetch(
    `${ACCOUNT_API_URL}/${encodeURIComponent(accountId)}`,
  )
  return handleResponse<AccountSummary>(response)
}

export async function getAccountTransactions(
  accountId: string,
  direction: 'incoming' | 'outgoing',
  limit = 50,
  offset = 0,
): Promise<AccountTransaction[]> {
  const params = new URLSearchParams({
    direction,
    limit: String(limit),
    offset: String(offset),
  })
  const response = await fetch(
    `${ACCOUNT_API_URL}/${encodeURIComponent(accountId)}/transactions?${params}`,
  )
  return handleResponse<AccountTransaction[]>(response)
}

export async function getConnectedAccounts(
  accountId: string,
  limit = 50,
): Promise<ConnectedAccount[]> {
  const params = new URLSearchParams({ limit: String(limit) })
  const response = await fetch(
    `${ACCOUNT_API_URL}/${encodeURIComponent(accountId)}/connections?${params}`,
  )
  return handleResponse<ConnectedAccount[]>(response)
}

export async function getRelationshipTrace(
  accountId: string,
  limit = 50,
): Promise<RelationshipTraceResponse> {
  const params = new URLSearchParams({ limit: String(limit) })
  const response = await fetch(
    `${ACCOUNT_API_URL}/${encodeURIComponent(accountId)}/trace?${params}`,
  )
  return handleResponse<RelationshipTraceResponse>(response)
}

export async function getDashboardAnalytics(): Promise<DashboardAnalytics> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/dashboard/analytics`,
  )

  return handleResponse<DashboardAnalytics>(response)
}
