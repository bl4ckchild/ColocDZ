import { useEffect, useState } from 'react'
import { Spinner } from './components/ui.jsx'
import { AuthProvider, useAuth } from './context/AuthContext.jsx'
import { getHealth } from './lib/api.js'
import HomePage from './pages/HomePage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'

// Le plan gratuit de Render met le serveur en veille : le réveil peut prendre ~30 s.
const WAKING_DELAY_MS = 3000
const GIVE_UP_DELAY_MS = 60000

const SERVER_MESSAGES = {
  loading: 'Connexion au serveur…',
  waking: 'Le serveur se réveille, cela peut prendre jusqu’à 30 secondes…',
  error: 'Le serveur est injoignable. Réessayez dans un instant.',
}

function FullScreenMessage({ children }) {
  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-3xl font-bold text-emerald-700">ColocDZ</h1>
      {children}
    </main>
  )
}

function AuthScreens() {
  const { status } = useAuth()
  const [screen, setScreen] = useState('login')

  if (status === 'checking') {
    return (
      <FullScreenMessage>
        <Spinner className="text-emerald-600" />
        <p role="status" className="text-slate-600">
          Restauration de votre session…
        </p>
      </FullScreenMessage>
    )
  }
  if (status === 'authenticated') return <HomePage />
  return screen === 'login' ? (
    <LoginPage onSwitchToRegister={() => setScreen('register')} />
  ) : (
    <RegisterPage onSwitchToLogin={() => setScreen('login')} />
  )
}

export default function App() {
  const [status, setStatus] = useState('loading')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const wakingTimer = setTimeout(() => setStatus('waking'), WAKING_DELAY_MS)
    const giveUpTimer = setTimeout(() => controller.abort(), GIVE_UP_DELAY_MS)

    getHealth(controller.signal)
      .then(() => setStatus('ok'))
      .catch(() => setStatus('error'))
      .finally(() => {
        clearTimeout(wakingTimer)
        clearTimeout(giveUpTimer)
      })

    return () => {
      controller.abort()
      clearTimeout(wakingTimer)
      clearTimeout(giveUpTimer)
    }
  }, [attempt])

  if (status !== 'ok') {
    return (
      <FullScreenMessage>
        {status !== 'error' && <Spinner className="text-emerald-600" />}
        <p role="status" className="text-slate-600">
          {SERVER_MESSAGES[status]}
        </p>
        {status === 'error' && (
          <button
            type="button"
            onClick={() => {
              setStatus('loading')
              setAttempt((n) => n + 1)
            }}
            className="rounded-lg bg-emerald-600 px-4 py-2 font-semibold text-white hover:bg-emerald-700"
          >
            Réessayer
          </button>
        )}
      </FullScreenMessage>
    )
  }

  return (
    <AuthProvider>
      <AuthScreens />
    </AuthProvider>
  )
}
