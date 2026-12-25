// Soldes et plan de remboursement (contrat d'API, ARCHITECTURE.md §6).
import { apiFetch } from './api.js'

export function getBalances(groupId, signal) {
  return apiFetch(`/groups/${groupId}/balances`, { signal })
}

export function getSettlementPlan(groupId, signal) {
  return apiFetch(`/groups/${groupId}/settlement-plan`, { signal })
}
