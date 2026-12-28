// Dépenses et taux de change (contrat d'API, ARCHITECTURE.md §6).
import { apiFetch } from './api.js'

export function getExpenses(groupId, signal) {
  return apiFetch(`/groups/${groupId}/expenses`, { signal })
}

export function createExpense(groupId, expense) {
  return apiFetch(`/groups/${groupId}/expenses`, { body: expense })
}

export function updateExpense(groupId, expenseId, expense) {
  return apiFetch(`/groups/${groupId}/expenses/${expenseId}`, {
    body: expense,
    method: 'PUT',
  })
}

export function deleteExpense(groupId, expenseId) {
  return apiFetch(`/groups/${groupId}/expenses/${expenseId}`, { method: 'DELETE' })
}

export function getExchangeRate(currency, date, signal) {
  const query = new URLSearchParams({ currency, date })
  return apiFetch(`/exchange-rates?${query}`, { signal })
}
