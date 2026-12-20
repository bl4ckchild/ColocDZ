import { useState } from 'react'
import { Alert, Spinner, SubmitButton, TextField } from '../components/ui.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { createGroup, getGroups } from '../lib/api.js'
import { groupPath, navigate } from '../lib/router.js'
import { useApi } from '../lib/useApi.js'
import { GROUP_NAME_MAX_LENGTH, validateGroupName } from '../lib/validation.js'

// UC-02 : création d'un groupe. Le créateur en devient l'administrateur.
function CreateGroupForm() {
  const [name, setName] = useState('')
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    const validationError = validateGroupName(name)
    if (validationError) {
      setError(validationError)
      return
    }
    setError(null)
    setLoading(true)
    try {
      const group = await createGroup(name.trim())
      navigate(groupPath(group.id))
    } catch (err) {
      setError(err.message)
      setLoading(false)
    }
  }

  return (
    <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
      <h2 className="text-lg font-semibold">Créer un groupe</h2>
      <p className="mt-1 text-sm text-slate-500">
        Vous en serez l’administrateur et pourrez y ajouter vos colocataires.
      </p>
      <form
        onSubmit={handleSubmit}
        noValidate
        className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-start"
      >
        <div className="flex-1">
          <TextField
            id="group-name"
            label="Nom du groupe"
            placeholder="Ex. Coloc Bab Ezzouar"
            maxLength={GROUP_NAME_MAX_LENGTH}
            value={name}
            error={error}
            onChange={(e) => {
              setName(e.target.value)
              setError(null)
            }}
          />
        </div>
        <div className="sm:mt-6">
          <SubmitButton loading={loading} loadingLabel="Création…">
            Créer
          </SubmitButton>
        </div>
      </form>
    </section>
  )
}

function GroupCard({ group }) {
  return (
    <li>
      <a
        href={groupPath(group.id)}
        className="flex items-center justify-between gap-3 rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200 transition hover:ring-emerald-400"
      >
        <div className="min-w-0">
          <p className="truncate font-semibold">{group.name}</p>
          <p className="text-sm text-slate-500">
            {group.member_count} membre{group.member_count > 1 ? 's' : ''}
          </p>
        </div>
        {group.is_admin && (
          <span className="shrink-0 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 ring-1 ring-emerald-200">
            Administrateur
          </span>
        )}
      </a>
    </li>
  )
}

function GroupList() {
  const { data: groups, error, loading, reload } = useApi(getGroups)

  if (loading) {
    return (
      <div role="status" className="flex items-center gap-2 text-slate-500">
        <Spinner className="text-emerald-600" /> Chargement de vos groupes…
      </div>
    )
  }
  if (error) {
    return (
      <div className="flex flex-col items-start gap-3">
        <Alert>{error.message}</Alert>
        <button
          type="button"
          onClick={reload}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium hover:bg-slate-100"
        >
          Réessayer
        </button>
      </div>
    )
  }
  if (groups.length === 0) {
    return (
      <p className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-slate-500">
        Vous n’appartenez encore à aucun groupe. Créez-en un, ou demandez à un
        administrateur de vous ajouter avec votre nom d’utilisateur.
      </p>
    )
  }
  return (
    <ul className="flex flex-col gap-3">
      {groups.map((group) => (
        <GroupCard key={group.id} group={group} />
      ))}
    </ul>
  )
}

export default function GroupsPage() {
  const { user } = useAuth()

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold">Mes groupes</h1>
        <p className="mt-1 text-sm text-slate-500">
          Votre nom d’utilisateur : <strong>{user.username}</strong>
        </p>
      </div>
      <GroupList />
      <CreateGroupForm />
    </div>
  )
}
