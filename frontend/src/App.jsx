import { useEffect, useState } from 'react'
import { getHealth } from './lib/api.js'

// Le plan gratuit de Render met le serveur en veille : le réveil peut prendre ~30 s.
const WAKING_DELAY_MS = 3000
const GIVE_UP_DELAY_MS = 60000

export default function App() {
  const [status, setStatus] = useState('loading')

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
  }, [])

  const messages = {
    loading: 'Connexion au serveur…',
    waking: 'Le serveur se réveille, cela peut prendre jusqu’à 30 secondes…',
    ok: 'Serveur connecté.',
    error: 'Le serveur est injoignable. Réessayez dans un instant.',
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col items-center justify-center gap-4 p-6">
      <h1 className="text-3xl font-bold">ColocDZ</h1>
      <p role="status" className="text-center text-slate-600">
        {messages[status]}
      </p>
    </main>
  )
}
