import { useCallback, useState } from 'react'
import { useAuth } from '../context/AuthContext.jsx'
import { getBalances, getSettlementPlan } from '../lib/balancesApi.js'
import { declareSettlement, getSettlements } from '../lib/settlementsApi.js'
import { useApi } from '../lib/useApi.js'
import SettlementsSection from './SettlementsSection.jsx'
import { Alert, Spinner } from './ui.jsx'

const CARD = 'rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200'

// RM-04 : positif = doit recevoir, négatif = doit payer. Le montant reste une
// chaîne : aucun passage par un nombre flottant.
function describe(balance) {
  if (balance.startsWith('-')) {
    return { label: 'doit payer', amount: balance.slice(1), color: 'text-red-700' }
  }
  if (balance === '0.00') {
    return { label: 'à jour', amount: balance, color: 'text-slate-500' }
  }
  return { label: 'doit recevoir', amount: balance, color: 'text-emerald-700' }
}

function BalanceList({ balances, currentUserId }) {
  return (
    <ul className="mt-3 divide-y divide-slate-100">
      {balances.map((row) => {
        const { label, amount, color } = describe(row.balance_dzd)
        return (
          <li key={row.user_id} className="flex items-center justify-between gap-3 py-2">
            <span className="min-w-0 break-words font-medium">
              {row.username}
              {row.user_id === currentUserId && (
                <span className="font-normal text-slate-500"> (vous)</span>
              )}
            </span>
            <span className={`text-right ${color}`}>
              <span className="block font-semibold">{amount} DZD</span>
              <span className="block text-xs">{label}</span>
            </span>
          </li>
        )
      })}
    </ul>
  )
}

// UC-08 : le débiteur déclare un virement du plan, à son montant exact. Un seul
// règlement peut être en attente par groupe : le bouton disparaît pendant ce temps.
function SettlementPlan({ plan, currentUserId, hasPending, busy, onDeclare }) {
  if (plan.length === 0) {
    return (
      <p className="mt-3 text-sm text-slate-500">
        Tout est réglé : aucun remboursement à faire.
      </p>
    )
  }
  return (
    <ul className="mt-3 divide-y divide-slate-100">
      {plan.map((transfer) => (
        <li
          key={`${transfer.debtor_id}-${transfer.creditor_id}`}
          className="flex items-center justify-between gap-3 py-2"
        >
          <span className="min-w-0 break-words">
            <strong className="font-medium">{transfer.debtor_username}</strong> paie{' '}
            <strong className="font-medium">{transfer.creditor_username}</strong>
          </span>
          <div className="flex shrink-0 flex-col items-end gap-1">
            <span className="font-semibold">{transfer.amount_dzd} DZD</span>
            {transfer.debtor_id === currentUserId && !hasPending && (
              <button
                type="button"
                disabled={busy}
                onClick={() => onDeclare(transfer)}
                className="rounded-lg bg-emerald-600 px-3 py-1.5 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                J’ai payé
              </button>
            )}
          </div>
        </li>
      ))}
    </ul>
  )
}

// UC-07 à UC-09 : soldes, plan de remboursement simplifié et règlements. Les trois
// sont chargés ensemble : confirmer un règlement change les soldes et le plan.
export default function BalancesSection({ groupId }) {
  const { user } = useAuth()
  const fetchAll = useCallback(
    (signal) =>
      Promise.all([
        getBalances(groupId, signal),
        getSettlementPlan(groupId, signal),
        getSettlements(groupId, signal),
      ]),
    [groupId],
  )
  const { data, error, loading, reload } = useApi(fetchAll)
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState(null)

  // Après un refus aussi, on recharge : un autre membre a pu agir entre-temps (409, 422).
  async function runAction(action, success) {
    setBusy(true)
    setFeedback(null)
    try {
      await action()
      setFeedback({ success })
    } catch (err) {
      setFeedback({ error: err.message })
    } finally {
      setBusy(false)
      reload()
    }
  }

  function handleDeclare(transfer) {
    runAction(
      () => declareSettlement(groupId, transfer.creditor_id, transfer.amount_dzd),
      `Règlement déclaré : ${transfer.creditor_username} doit maintenant le confirmer.`,
    )
  }

  if (loading || error) {
    return (
      <section className={CARD}>
        <h2 className="text-lg font-semibold">Soldes</h2>
        {loading ? (
          <p role="status" className="mt-3 flex items-center gap-2 text-slate-500">
            <Spinner className="text-emerald-600" /> Calcul des soldes…
          </p>
        ) : (
          <div className="mt-3 flex flex-col items-start gap-2">
            <Alert>{error.message}</Alert>
            <button
              type="button"
              onClick={reload}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium hover:bg-slate-100"
            >
              Réessayer
            </button>
          </div>
        )}
      </section>
    )
  }

  const [balances, plan, settlements] = data
  return (
    <>
      <section className={CARD}>
        <h2 className="text-lg font-semibold">Soldes</h2>
        <BalanceList balances={balances} currentUserId={user.id} />
      </section>
      <section className={CARD}>
        <h2 className="text-lg font-semibold">Plan de remboursement</h2>
        <SettlementPlan
          plan={plan}
          currentUserId={user.id}
          hasPending={settlements.some((s) => s.status === 'PENDING')}
          busy={busy}
          onDeclare={handleDeclare}
        />
      </section>
      <SettlementsSection
        settlements={settlements}
        currentUserId={user.id}
        busy={busy}
        feedback={feedback}
        onAction={runAction}
      />
    </>
  )
}
