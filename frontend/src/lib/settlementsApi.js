// Règlements (contrat d'API, ARCHITECTURE.md §6.3).
import { apiFetch } from './api.js'

export function getSettlements(groupId, signal) {
  return apiFetch(`/groups/${groupId}/settlements`, { signal })
}

// `amount` est la chaîne reçue du plan, renvoyée telle quelle (aucun flottant).
export function declareSettlement(groupId, creditorId, amount) {
  return apiFetch(`/groups/${groupId}/settlements`, {
    body: { creditor_id: creditorId, amount },
  })
}

export function confirmSettlement(settlementId) {
  return apiFetch(`/settlements/${settlementId}/confirm`, { method: 'POST' })
}

export function rejectSettlement(settlementId) {
  return apiFetch(`/settlements/${settlementId}/reject`, { method: 'POST' })
}

export function cancelSettlement(settlementId) {
  return apiFetch(`/settlements/${settlementId}/cancel`, { method: 'POST' })
}
