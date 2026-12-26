import { useState } from 'react'
import { deleteGroup, leaveGroup } from '../lib/api.js'
import { navigate } from '../lib/router.js'
import { Alert, Spinner } from './ui.jsx'

const LEAVE = {
  title: 'Quitter le groupe',
  description:
    'Votre solde doit être nul et aucun de vos règlements ne doit être en attente. Vos dépenses passées restent dans l’historique du groupe.',
  question: 'Vous n’aurez plus accès à ce groupe. Voulez-vous vraiment le quitter ?',
  confirm: 'Oui, quitter',
  loading: 'Départ…',
  action: leaveGroup,
}

const DELETE = {
  title: 'Supprimer le groupe',
  description:
    'Tous les soldes doivent être nuls et aucun règlement ne doit être en attente.',
  question:
    'Les membres, dépenses et règlements du groupe seront effacés définitivement. Voulez-vous vraiment le supprimer ?',
  confirm: 'Oui, supprimer',
  loading: 'Suppression…',
  action: deleteGroup,
}

// UC-10 et UC-11 : l'administrateur supprime le groupe, les autres membres le quittent.
// L'API vérifie les conditions ; son refus (409) est affiché tel quel.
export default function GroupExitSection({ groupId, isAdmin }) {
  const [confirming, setConfirming] = useState(false)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const text = isAdmin ? DELETE : LEAVE

  async function handleConfirm() {
    setError(null)
    setLoading(true)
    try {
      await text.action(groupId)
      navigate('#/')
    } catch (err) {
      setError(err.message)
      setConfirming(false)
      setLoading(false)
    }
  }

  return (
    <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-red-200">
      <h2 className="text-lg font-semibold">{text.title}</h2>
      <p className="mt-1 text-sm text-slate-500">{text.description}</p>
      <div className="mt-4 flex flex-col items-start gap-3">
        {error && <Alert>{error}</Alert>}
        {confirming ? (
          <>
            <p role="alert" className="text-sm font-medium text-red-700">
              {text.question}
            </p>
            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                disabled={loading}
                onClick={handleConfirm}
                className="flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 font-semibold text-white transition hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading && <Spinner className="h-4 w-4" />}
                {loading ? text.loading : text.confirm}
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={() => setConfirming(false)}
                className="rounded-lg border border-slate-300 px-4 py-2 font-medium hover:bg-slate-100 disabled:opacity-60"
              >
                Annuler
              </button>
            </div>
          </>
        ) : (
          <button
            type="button"
            onClick={() => {
              setError(null)
              setConfirming(true)
            }}
            className="rounded-lg border border-red-300 px-4 py-2 font-semibold text-red-700 transition hover:bg-red-50"
          >
            {text.title}
          </button>
        )}
      </div>
    </section>
  )
}
