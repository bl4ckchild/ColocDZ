import { useState } from 'react'
import { Alert, AuthCard, SubmitButton, TextField } from '../components/ui.jsx'
import { useAuth } from '../context/AuthContext.jsx'

export default function LoginPage({ onSwitchToRegister }) {
  const { login, notice } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    if (!username || !password) {
      setError('Renseignez votre nom d’utilisateur et votre mot de passe.')
      return
    }
    setError(null)
    setLoading(true)
    try {
      await login(username, password)
    } catch (err) {
      setError(err.message)
      setLoading(false)
    }
  }

  return (
    <AuthCard
      title="Connexion"
      subtitle="Retrouvez vos groupes et vos comptes."
      footer={
        <>
          Pas encore de compte ?{' '}
          <button
            type="button"
            onClick={onSwitchToRegister}
            className="font-semibold text-emerald-700 hover:underline"
          >
            Créer un compte
          </button>
        </>
      }
    >
      <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
        {notice && <Alert kind="info">{notice}</Alert>}
        {error && <Alert>{error}</Alert>}
        <TextField
          id="login-username"
          label="Nom d’utilisateur"
          autoComplete="username"
          autoCapitalize="none"
          value={username}
          onChange={(e) => setUsername(e.target.value.trim().toLowerCase())}
        />
        <TextField
          id="login-password"
          label="Mot de passe"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <SubmitButton loading={loading} loadingLabel="Connexion…">
          Se connecter
        </SubmitButton>
      </form>
    </AuthCard>
  )
}
