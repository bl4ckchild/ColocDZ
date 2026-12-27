import { useState } from 'react'
import {
  cancelSettlement,
  confirmSettlement,
  rejectSettlement,
} from '../lib/settlementsApi.js'
import { Alert } from './ui.jsx'

const CARD = 'rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200'
const PRIMARY =
  'rounded-lg bg-emerald-600 px-4 py-2 font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60'
const SECONDARY =
  'rounded-lg border border-slate-300 bg-white px-4 py-2 font-medium hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60'

const STATUS = {
  PENDING: { label: 'En attente', color: 'bg-amber-100 text-amber-800' },
  CONFIRMED: { label: 'Confirmé', color: 'bg-emerald-100 text-emerald-800' },
  REJECTED: { label: 'Refusé', color: 'bg-red-100 text-red-700' },
  CANCELLED: { label: 'Annulé', color: 'bg-slate-100 text-slate-600' },
}

const DATE_FORMAT = new Intl.DateTimeFormat('fr-FR', {
  dateStyle: 'medium',
  timeZone: 'Africa/Algiers',
})

function formatDate(isoDate) {
  return DATE_FORMAT.format(new Date(isoDate))
}

// UC-09 : la confirmation est définitive et gèle les dépenses, elle est donc demandée
// en deux temps. Le refus laisse les soldes inchangés.
function CreditorActions({ settlement, busy, onAction }) {
  const [confirming, setConfirming] = useState(false)

  if (confirming) {
    return (
      <>
        <p role="alert" className="text-sm font-medium">
          Avez-vous bien reçu {settlement.amount_dzd} DZD de {settlement.debtor_username}{' '}
          ? C’est définitif : les dépenses déjà enregistrées dans le groupe ne pourront
          plus être modifiées ni supprimées.
        </p>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            disabled={busy}
            className={PRIMARY}
            onClick={() =>
              onAction(
                () => confirmSettlement(settlement.id),
                'Règlement confirmé : les soldes sont à jour.',
              )
            }
          >
            Oui, j’ai reçu l’argent
          </button>
          <button
            type="button"
            disabled={busy}
            className={SECONDARY}
            onClick={() => setConfirming(false)}
          >
            Retour
          </button>
        </div>
      </>
    )
  }
  return (
    <div className="flex flex-wrap gap-3">
      <button
        type="button"
        disabled={busy}
        className={PRIMARY}
        onClick={() => setConfirming(true)}
      >
        Confirmer la réception
      </button>
      <button
        type="button"
        disabled={busy}
        className={SECONDARY}
        onClick={() =>
          onAction(
            () => rejectSettlement(settlement.id),
            'Règlement refusé : les soldes sont inchangés.',
          )
        }
      >
        Refuser
      </button>
    </div>
  )
}

function PendingSettlement({ settlement, currentUserId, busy, onAction }) {
  const isDebtor = settlement.debtor_id === currentUserId
  const isCreditor = settlement.creditor_id === currentUserId
  return (
    <div className="mt-3 flex flex-col gap-3 rounded-lg border border-amber-200 bg-amber-50 p-4">
      <p className="break-words">
        <strong>{isDebtor ? 'Vous' : settlement.debtor_username}</strong>{' '}
        {isDebtor ? 'avez' : 'a'} déclaré avoir payé{' '}
        <strong>{settlement.amount_dzd} DZD</strong> à{' '}
        <strong>{isCreditor ? 'vous' : settlement.creditor_username}</strong>.
      </p>
      <p className="text-sm text-amber-800">
        {isCreditor
          ? 'En attente de votre réponse'
          : `En attente de la réponse de ${settlement.creditor_username}`}{' '}
        : d’ici là, les dépenses du groupe sont verrouillées.
      </p>
      {isCreditor && (
        <CreditorActions settlement={settlement} busy={busy} onAction={onAction} />
      )}
      {isDebtor && (
        <button
          type="button"
          disabled={busy}
          className={`${SECONDARY} self-start`}
          onClick={() =>
            onAction(
              () => cancelSettlement(settlement.id),
              'Règlement annulé : les soldes sont inchangés.',
            )
          }
        >
          Annuler ma déclaration
        </button>
      )}
    </div>
  )
}

function SettlementHistory({ settlements }) {
  return (
    <ul className="mt-3 divide-y divide-slate-100">
      {settlements.map((settlement) => {
        const { label, color } = STATUS[settlement.status]
        return (
          <li
            key={settlement.id}
            className="flex items-center justify-between gap-3 py-2"
          >
            <div className="min-w-0">
              <p className="break-words">
                <strong className="font-medium">{settlement.debtor_username}</strong> →{' '}
                <strong className="font-medium">{settlement.creditor_username}</strong>
              </p>
              <p className="text-xs text-slate-500">
                {formatDate(settlement.resolved_at ?? settlement.created_at)}
              </p>
            </div>
            <div className="shrink-0 text-right">
              <p className="font-semibold">{settlement.amount_dzd} DZD</p>
              <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${color}`}>
                {label}
              </span>
            </div>
          </li>
        )
      })}
    </ul>
  )
}

// UC-08 et UC-09 : règlement en attente (un seul par groupe) et historique.
// `onAction(requête, message)` exécute l'écriture puis recharge soldes, plan et règlements.
export default function SettlementsSection({
  settlements,
  currentUserId,
  busy,
  feedback,
  onAction,
}) {
  const pending = settlements.find((s) => s.status === 'PENDING')
  const resolved = settlements.filter((s) => s.status !== 'PENDING')
  return (
    <section className={CARD}>
      <h2 className="text-lg font-semibold">Règlements</h2>
      {feedback?.error && (
        <div className="mt-3">
          <Alert>{feedback.error}</Alert>
        </div>
      )}
      {feedback?.success && (
        <p role="status" className="mt-3 text-sm text-emerald-700">
          {feedback.success}
        </p>
      )}
      {pending && (
        <PendingSettlement
          key={pending.id}
          settlement={pending}
          currentUserId={currentUserId}
          busy={busy}
          onAction={onAction}
        />
      )}
      {resolved.length > 0 && <SettlementHistory settlements={resolved} />}
      {settlements.length === 0 && (
        <p className="mt-3 text-sm text-slate-500">Aucun règlement pour le moment.</p>
      )}
    </section>
  )
}
