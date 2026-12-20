import { useState } from 'react'
import { Alert, AuthCard, SubmitButton, TextField } from '../components/ui.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import {
  PASSWORD_MAX_LENGTH,
  validatePassword,
  validateUsername,
} from '../lib/validation.js'

function validate({ username, password, confirmation }) {
  const errors = {}
  const usernameError = validateUsername(username)
  if (usernameError) errors.username = usernameError
  const passwordError = validatePassword(password)
  if (passwordError) errors.password = passwordError
  if (confirmation !== password)
    errors.confirmation = 'Les mots de passe ne correspondent pas.'
  return errors
}

export default function RegisterPage({ onSwitchToLogin }) {
  const { register } = useAuth()
  const [values, setValues] = useState({ username: '', password: '', confirmation: '' })
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState(null)
  const [loading, setLoading] = useState(false)

  function update(field, value) {
    setValues((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const found = validate(values)
    setErrors(found)
    if (Object.keys(found).length > 0) return

    setServerError(null)
    setLoading(true)
    try {
      await register(values.username, values.password)
    } catch (err) {
      if (err.status === 409) {
        setErrors({ username: 'Ce nom d’utilisateur est déjà pris.' })
      } else {
        setServerError(err.message)
      }
      setLoading(false)
    }
  }

  return (
    <AuthCard
      title="Créer un compte"
      subtitle="Un nom d’utilisateur et un mot de passe suffisent."
      footer={
        <>
          Déjà inscrit ?{' '}
          <button
            type="button"
            onClick={onSwitchToLogin}
            className="font-semibold text-emerald-700 hover:underline"
          >
            Se connecter
          </button>
        </>
      }
    >
      <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
        {serverError && <Alert>{serverError}</Alert>}
        <TextField
          id="register-username"
          label="Nom d’utilisateur"
          autoComplete="username"
          autoCapitalize="none"
          maxLength={30}
          hint="3 à 30 caractères : lettres minuscules, chiffres ou _."
          error={errors.username}
          value={values.username}
          onChange={(e) => update('username', e.target.value.trim().toLowerCase())}
        />
        <TextField
          id="register-password"
          label="Mot de passe"
          type="password"
          autoComplete="new-password"
          maxLength={PASSWORD_MAX_LENGTH}
          hint="Au moins 8 caractères."
          error={errors.password}
          value={values.password}
          onChange={(e) => update('password', e.target.value)}
        />
        <TextField
          id="register-confirmation"
          label="Confirmer le mot de passe"
          type="password"
          autoComplete="new-password"
          error={errors.confirmation}
          value={values.confirmation}
          onChange={(e) => update('confirmation', e.target.value)}
        />
        <SubmitButton loading={loading} loadingLabel="Création du compte…">
          Créer mon compte
        </SubmitButton>
      </form>
    </AuthCard>
  )
}
