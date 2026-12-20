import { useCallback, useEffect, useState } from 'react'

// Charge une ressource de l'API : état de chargement, erreur, rechargement.
// `fetcher(signal)` doit être stable (useCallback) ; la requête est annulée si
// l'écran est quitté avant la réponse.
export function useApi(fetcher) {
  const [state, setState] = useState({ data: null, error: null, loading: true })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    fetcher(controller.signal)
      .then((data) => setState({ data, error: null, loading: false }))
      .catch((error) => {
        if (error.name !== 'AbortError') setState({ data: null, error, loading: false })
      })
    return () => controller.abort()
  }, [fetcher, attempt])

  const reload = useCallback(() => {
    setState({ data: null, error: null, loading: true })
    setAttempt((n) => n + 1)
  }, [])

  // Mise à jour locale après une écriture réussie (évite un rechargement complet).
  const setData = useCallback(
    (update) => setState((current) => ({ ...current, data: update(current.data) })),
    [],
  )

  return { ...state, reload, setData }
}
