// Navigation minimale par fragment d'URL (#/ et #/groups/<id>) : l'écran affiché
// survit au rechargement de la page sans dépendance supplémentaire, et Vercel n'a
// besoin d'aucune règle de réécriture.
import { useEffect, useState } from 'react'

export function parseRoute(hash) {
  const match = /^#\/groups\/(\d+)\/?$/.exec(hash)
  if (match) return { name: 'group', groupId: Number(match[1]) }
  if (hash === '' || hash === '#' || hash === '#/') return { name: 'groups' }
  return { name: 'notfound' }
}

export function navigate(path) {
  window.location.hash = path
}

export function groupPath(groupId) {
  return `#/groups/${groupId}`
}

export function useRoute() {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash))

  useEffect(() => {
    const onChange = () => setRoute(parseRoute(window.location.hash))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  return route
}
