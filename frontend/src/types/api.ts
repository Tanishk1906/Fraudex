
export type TransactionType =
  | 'CASH_IN'
  | 'CASH_OUT'
  | 'DEBIT'
  | 'PAYMENT'
  | 'TRANSFER'

export interface TransactionPredictionRequest {
  step: number
  type: TransactionType
  amount: number
  oldbalanceOrg: number
  newbalanceOrig: number
  oldbalanceDest: number
  newbalanceDest: number
}

export interface TransactionPredictionResponse {
  fraud_probability: number
  threshold: number
  prediction: 'FRAUD' | 'LEGITIMATE'
  is_flagged: boolean
}

export interface ApiHealthResponse {
  status: string
}

export interface ApiError {
  detail?: string
}


export interface AccountSummary {
  total_transactions: number
  outgoing_count: number
  incoming_count: number
  outgoing_amount: number
  incoming_amount: number
  first_active_step: number
  last_active_step: number
}

export interface AccountTransaction {
  transaction_id: number
  step: number
  transaction_type: TransactionType
  amount: number
  counterparty_id: string
  old_balance_org: number
  new_balance_orig: number
  old_balance_dest: number
  new_balance_dest: number
}

export interface ConnectedAccount {
  counterparty_id: string
  transaction_count: number
  total_amount: number
  first_active_step: number
  last_active_step: number
}

export interface RelationshipPath {
  first_transaction_id: number
  source_account: string
  bridge_account: string
  first_step: number
  first_transaction_type: TransactionType
  first_amount: number
  second_transaction_id: number
  destination_account: string
  second_step: number
  second_transaction_type: TransactionType
  second_amount: number
}

export interface RelationshipTraceResponse {
  source_account: string
  paths_found: number
  paths: RelationshipPath[]
}

export interface DashboardAnalytics {
  total_transactions: number
  total_amount: number
  average_transaction_amount: number
  total_steps: number
  transaction_types: {
    transaction_type: TransactionType
    transaction_count: number
    total_amount: number
  }[]
  transaction_trend: {
    step: number
    transactions: number
    total_amount: number
  }[]
}