import { useCallback, useState } from 'react'
import BalancesSection from '../components/BalancesSection.jsx'
import ExpensesSection from '../components/ExpensesSection.jsx'
import GroupExitSection from '../components/GroupExitSection.jsx'
import { Alert, Spinner, SubmitButton, TextField } from '../components/ui.jsx'
import { addMember, getGroup } from '../lib/api.js'
import { useApi } from '../lib/useApi.js'
import { validateUsername } from '../lib/validation.js'

function BackLink() {
  return (
    <a href="#/" className="text-sm font-medium text-emerald-700 hover:underline">
      ← Mes groupes
    </a>
  )
}

// UC-03 : l'administrateur ajoute un colocataire par son nom d'utilisateur exact.
function AddMemberForm({ groupId, onAdded }) {
  const [username, setUsername] = useState('')
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    const validationError = validateUsername(username)
    if (validationError) {
      setError(validationError)
      return
    }
    setError(null)
    setSuccess(null)
    setLoading(true)
    try {
      const member = await addMember(groupId, username)
      onAdded(member)
      setSuccess(`${member.username} fait maintenant partie du groupe.`)
      setUsername('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
      <h2 className="text-lg font-semibold">Ajouter un membre</h2>
      <p className="mt-1 text-sm text-slate-500">
        Votre colocataire doit déjà avoir un compte ColocDZ.
      </p>
      <form
        onSubmit={handleSubmit}
        noValidate
        className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-start"
      >
        <div className="flex-1">
          <TextField
            id="member-username"
            label="Nom d’utilisateur exact"
            placeholder="Ex. ali_23"
            autoComplete="off"
            autoCapitalize="none"
            value={username}
            error={error}
            onChange={(e) => {
              setUsername(e.target.value.trim().toLowerCase())
              setError(null)
              setSuccess(null)
            }}
          />
        </div>
        <div className="sm:mt-6">
          <SubmitButton loading={loading} loadingLabel="Ajout…">
            Ajouter
          </SubmitButton>
        </div>
      </form>
      {success && (
        <p role="status" className="mt-3 text-sm text-emerald-700">
          {success}
        </p>
      )}
    </section>
  )
}

function MemberList({ members }) {
  return (
    <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
      <h2 className="text-lg font-semibold">
        Membres <span className="text-slate-400">({members.length})</span>
      </h2>
      <ul className="mt-3 divide-y divide-slate-100">
        {members.map((member) => (
          <li key={member.user_id} className="flex items-center justify-between py-2">
            <span className="font-medium">{member.username}</span>
            <span className="text-xs text-slate-500">
              {member.is_admin ? 'Administrateur' : 'Membre'}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

export default function GroupDetailPage({ groupId }) {
  const fetchGroup = useCallback((signal) => getGroup(groupId, signal), [groupId])
  const { data: group, error, loading, reload, setData } = useApi(fetchGroup)
  // Changer cette clé recharge les soldes (nouvelle dépense, nouveau membre).
  const [balancesKey, setBalancesKey] = useState(0)
  const refreshBalances = useCallback(() => setBalancesKey((n) => n + 1), [])

  const handleAdded = useCallback(
    (member) => {
      setData((current) => ({
        ...current,
        members: [...current.members, member],
        member_count: current.member_count + 1,
      }))
      refreshBalances()
    },
    [setData, refreshBalances],
  )

  if (loading) {
    return (
      <div role="status" className="flex items-center gap-2 text-slate-500">
        <Spinner className="text-emerald-600" /> Chargement du groupe…
      </div>
    )
  }

  if (error) {
    // 403 : pas membre du groupe ; 404 : groupe inexistant. Inutile de réessayer.
    const final = error.status === 403 || error.status === 404
    return (
      <div className="flex flex-col items-start gap-3">
        <BackLink />
        <Alert>{error.message}</Alert>
        {!final && (
          <button
            type="button"
            onClick={reload}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium hover:bg-slate-100"
          >
            Réessayer
          </button>
        )}
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <BackLink />
        <h1 className="mt-2 break-words text-2xl font-semibold">{group.name}</h1>
        <p className="mt-1 text-sm text-slate-500">
          {group.is_admin
            ? 'Vous êtes l’administrateur de ce groupe.'
            : 'Vous êtes membre de ce groupe.'}
        </p>
      </div>
      <MemberList members={group.members} />
      <BalancesSection key={balancesKey} groupId={group.id} />
      <ExpensesSection
        groupId={group.id}
        members={group.members}
        isAdmin={group.is_admin}
        onChanged={refreshBalances}
      />
      {group.is_admin && <AddMemberForm groupId={group.id} onAdded={handleAdded} />}
      <GroupExitSection groupId={group.id} isAdmin={group.is_admin} />
    </div>
  )
}
