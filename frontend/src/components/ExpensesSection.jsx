import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext.jsx'
import {
  createExpense,
  deleteExpense,
  getExchangeRate,
  getExpenses,
  updateExpense,
} from '../lib/expensesApi.js'
import { convertCents, formatCents, toCents } from '../lib/money.js'
import { useApi } from '../lib/useApi.js'
import { Alert, Spinner, SubmitButton, TextField } from './ui.jsx'

const CARD = 'rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200'
const INPUT = 'rounded-lg border border-slate-300 bg-white px-3 py-2'

function today() {
  const options = { timeZone: 'Africa/Algiers' }
  return new Intl.DateTimeFormat('en-CA', options).format(new Date())
}

// Taux de la date choisie, pour afficher le montant converti avant les parts (P-04).
function useRate(currency, date) {
  const key = currency === 'DZD' || !date ? null : `${currency}|${date}`
  const [result, setResult] = useState({})

  useEffect(() => {
    if (!key) return
    const controller = new AbortController()
    const [code, day] = key.split('|')
    getExchangeRate(code, day, controller.signal)
      .then((data) => setResult({ key, rate: data.rate }))
      .catch((error) => {
        if (error.name !== 'AbortError') setResult({ key, error: error.message })
      })
    return () => controller.abort()
  }, [key])

  if (!key) return {}
  return result.key === key ? result : { loading: true }
}

// Reconstitue la saisie d'une dépense existante : une répartition égale laisse des
// parts qui diffèrent d'un centime au plus, sinon elle est personnalisée.
function initialFromExpense(expense) {
  const cents = expense.shares.map((s) => toCents(String(s.amount_dzd)))
  const equal = Math.max(...cents.map(Number)) - Math.min(...cents.map(Number)) <= 1
  return {
    splitType: equal ? 'equal' : 'custom',
    shares: Object.fromEntries(
      expense.shares.map((s) => [s.user_id, formatCents(toCents(String(s.amount_dzd)))]),
    ),
    participantIds: expense.shares.map((s) => s.user_id),
  }
}

function ExpenseForm({ groupId, members, onDone, expense = null, onCancel }) {
  const { user } = useAuth()
  const editing = expense !== null
  const initial = editing ? initialFromExpense(expense) : null
  const [description, setDescription] = useState(expense?.description ?? '')
  const [amount, setAmount] = useState(expense ? String(expense.amount_original) : '')
  const [currency, setCurrency] = useState(expense?.currency ?? 'DZD')
  const [date, setDate] = useState(expense?.expense_date ?? today())
  const [payerId, setPayerId] = useState(expense?.payer_id ?? user.id)
  const [splitType, setSplitType] = useState(initial?.splitType ?? 'equal')
  const [excluded, setExcluded] = useState(() =>
    initial
      ? members.map((m) => m.user_id).filter((id) => !initial.participantIds.includes(id))
      : [],
  )
  const [shares, setShares] = useState(initial?.shares ?? {})
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const rate = useRate(currency, date)

  const cents = toCents(amount)
  let totalDzd = currency === 'DZD' ? cents : null
  if (cents !== null && rate.rate) totalDzd = convertCents(cents, rate.rate)
  const selected = members.filter((m) => !excluded.includes(m.user_id))
  const sharesSum = selected.reduce(
    (sum, m) => sum + (toCents(shares[m.user_id] ?? '') ?? 0n),
    0n,
  )

  function validate() {
    if (!description.trim()) return 'La description est obligatoire.'
    if (!cents) return 'Saisissez un montant positif (2 décimales au plus).'
    if (!date || date > today()) return 'La date ne peut pas être future.'
    if (selected.length === 0) return 'Choisissez au moins un participant.'
    if (splitType === 'equal') return null
    if (totalDzd === null) return 'Le taux de change n’est pas encore disponible.'
    if (selected.some((m) => !toCents(shares[m.user_id] ?? ''))) {
      return 'Chaque participant doit avoir une part positive.'
    }
    if (sharesSum !== totalDzd) {
      return `La somme des parts doit être égale à ${formatCents(totalDzd)} DZD.`
    }
    return null
  }

  function toggle(userId) {
    setExcluded((list) =>
      list.includes(userId) ? list.filter((id) => id !== userId) : [...list, userId],
    )
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const problem = validate()
    setError(problem)
    if (problem) return
    const payload = {
      description: description.trim(),
      amount: formatCents(cents),
      currency,
      expense_date: date,
      payer_id: payerId,
      split_type: splitType,
    }
    if (splitType === 'equal') {
      payload.participants = selected.map((m) => m.user_id)
    } else {
      payload.shares = selected.map((m) => ({
        user_id: m.user_id,
        amount_dzd: formatCents(toCents(shares[m.user_id])),
      }))
    }
    setLoading(true)
    try {
      if (editing) {
        await updateExpense(groupId, expense.id, payload)
      } else {
        await createExpense(groupId, payload)
        setDescription('')
        setAmount('')
        setShares({})
      }
      onDone()
    } catch (err) {
      // La saisie est conservée en cas d'erreur (403, 409, 422, 503).
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className={`${CARD} flex flex-col gap-3`}>
      <h2 className="text-lg font-semibold">
        {editing ? 'Modifier la dépense' : 'Ajouter une dépense'}
      </h2>
      {error && <Alert>{error}</Alert>}
      <TextField
        id="expense-description"
        label="Description"
        maxLength={200}
        value={description}
        onChange={(e) => setDescription(e.target.value)}
      />
      <TextField
        id="expense-amount"
        label="Montant"
        inputMode="decimal"
        value={amount}
        onChange={(e) => setAmount(e.target.value)}
      />
      <label className="flex flex-col gap-1 text-sm font-medium">
        Devise
        <select
          className={INPUT}
          value={currency}
          onChange={(e) => setCurrency(e.target.value)}
        >
          <option>DZD</option>
          <option>EUR</option>
          <option>USD</option>
        </select>
      </label>
      <TextField
        id="expense-date"
        label="Date"
        type="date"
        max={today()}
        value={date}
        onChange={(e) => setDate(e.target.value)}
      />
      {rate.loading && <p className="text-sm text-slate-500">Recherche du taux…</p>}
      {rate.error && <Alert>{rate.error}</Alert>}
      {rate.rate && totalDzd !== null && (
        <Alert kind="info">
          Montant converti : {formatCents(totalDzd)} DZD (taux {rate.rate})
        </Alert>
      )}
      <label className="flex flex-col gap-1 text-sm font-medium">
        Payé par
        <select
          className={INPUT}
          value={payerId}
          onChange={(e) => setPayerId(Number(e.target.value))}
        >
          {members.map((m) => (
            <option key={m.user_id} value={m.user_id}>
              {m.username}
            </option>
          ))}
        </select>
      </label>
      <label className="flex flex-col gap-1 text-sm font-medium">
        Répartition
        <select
          className={INPUT}
          value={splitType}
          onChange={(e) => setSplitType(e.target.value)}
        >
          <option value="equal">Parts égales</option>
          <option value="custom">Parts personnalisées (DZD)</option>
        </select>
      </label>
      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium">Participants</legend>
        {members.map((m) => {
          const checked = !excluded.includes(m.user_id)
          return (
            <div key={m.user_id} className="flex items-center justify-between gap-3">
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggle(m.user_id)}
                />
                {m.username}
              </label>
              {splitType === 'custom' && checked && (
                <input
                  aria-label={`Part de ${m.username} en DZD`}
                  inputMode="decimal"
                  className={`${INPUT} w-32`}
                  value={shares[m.user_id] ?? ''}
                  onChange={(e) => setShares({ ...shares, [m.user_id]: e.target.value })}
                />
              )}
            </div>
          )
        })}
      </fieldset>
      {splitType === 'custom' && totalDzd !== null && (
        <p className="text-sm text-slate-600">
          Reste à répartir : {formatCents(totalDzd - sharesSum)} DZD
        </p>
      )}
      <SubmitButton loading={loading} loadingLabel="Enregistrement…">
        Enregistrer
      </SubmitButton>
      {editing && (
        <button type="button" onClick={onCancel} className={INPUT}>
          Annuler
        </button>
      )}
    </form>
  )
}

// Boutons de modification et de suppression d'une ligne (auteur ou administrateur).
// Le serveur reste juge : gel après un règlement, règlement en attente (403, 409).
function ExpenseActions({ onEdit, onDelete, busy }) {
  const [confirming, setConfirming] = useState(false)
  const BUTTON = 'rounded-lg border px-2 py-1 text-xs font-medium disabled:opacity-60'
  if (confirming) {
    return (
      <span className="flex gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={onDelete}
          className={`${BUTTON} border-red-300 text-red-700 hover:bg-red-50`}
        >
          Confirmer la suppression
        </button>
        <button
          type="button"
          onClick={() => setConfirming(false)}
          className={`${BUTTON} border-slate-300`}
        >
          Annuler
        </button>
      </span>
    )
  }
  return (
    <span className="flex gap-2">
      <button
        type="button"
        onClick={onEdit}
        className={`${BUTTON} border-slate-300 hover:bg-slate-100`}
      >
        Modifier
      </button>
      <button
        type="button"
        onClick={() => setConfirming(true)}
        className={`${BUTTON} border-slate-300 hover:bg-slate-100`}
      >
        Supprimer
      </button>
    </span>
  )
}

// `onChanged` prévient la page qu'une dépense a changé (les soldes en dépendent).
export default function ExpensesSection({ groupId, members, isAdmin, onChanged }) {
  const { user } = useAuth()
  const fetchExpenses = useCallback((signal) => getExpenses(groupId, signal), [groupId])
  const { data: expenses, error, loading, reload } = useApi(fetchExpenses)
  const [editingId, setEditingId] = useState(null)
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState(null)

  function handleChanged() {
    setEditingId(null)
    setActionError(null)
    reload()
    onChanged?.()
  }

  async function handleDelete(expenseId) {
    setBusy(true)
    setActionError(null)
    try {
      await deleteExpense(groupId, expenseId)
      handleChanged()
    } catch (err) {
      setActionError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const editing = expenses?.find((e) => e.id === editingId) ?? null

  return (
    <>
      <section className={CARD}>
        <h2 className="text-lg font-semibold">Dépenses</h2>
        {loading && (
          <p role="status" className="mt-3 flex items-center gap-2 text-slate-500">
            <Spinner className="text-emerald-600" /> Chargement des dépenses…
          </p>
        )}
        {error && (
          <div className="mt-3 flex flex-col items-start gap-2">
            <Alert>{error.message}</Alert>
            <button type="button" onClick={reload} className={INPUT}>
              Réessayer
            </button>
          </div>
        )}
        {actionError && (
          <div className="mt-3">
            <Alert>{actionError}</Alert>
          </div>
        )}
        {expenses?.length === 0 && (
          <p className="mt-3 text-sm text-slate-500">Aucune dépense pour le moment.</p>
        )}
        <ul className="mt-3 divide-y divide-slate-100">
          {expenses?.map((expense) => (
            <li key={expense.id} className="flex flex-col gap-2 py-2">
              <div className="flex justify-between gap-3">
                <div className="min-w-0">
                  <p className="break-words font-medium">{expense.description}</p>
                  <p className="text-xs text-slate-500">
                    {expense.expense_date} · payé par {expense.payer_username}
                  </p>
                </div>
                <div className="text-right">
                  <p className="font-semibold">{expense.amount_dzd} DZD</p>
                  {expense.currency !== 'DZD' && (
                    <p className="text-xs text-slate-500">
                      {expense.amount_original} {expense.currency}
                    </p>
                  )}
                </div>
              </div>
              {(isAdmin || expense.created_by_id === user.id) && (
                <ExpenseActions
                  busy={busy}
                  onEdit={() => {
                    setActionError(null)
                    setEditingId(expense.id)
                  }}
                  onDelete={() => handleDelete(expense.id)}
                />
              )}
            </li>
          ))}
        </ul>
      </section>
      {editing ? (
        <ExpenseForm
          key={editing.id}
          groupId={groupId}
          members={members}
          expense={editing}
          onDone={handleChanged}
          onCancel={() => setEditingId(null)}
        />
      ) : (
        <ExpenseForm groupId={groupId} members={members} onDone={handleChanged} />
      )}
    </>
  )
}
