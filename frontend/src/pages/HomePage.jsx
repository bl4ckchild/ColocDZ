import AppLayout from '../components/AppLayout.jsx'
import { useRoute } from '../lib/router.js'
import GroupDetailPage from './GroupDetailPage.jsx'
import GroupsPage from './GroupsPage.jsx'

// Écrans connectés : liste des groupes ou détail d'un groupe selon l'URL.
export default function HomePage() {
  const route = useRoute()

  return (
    <AppLayout>
      {route.name === 'notfound' ? (
        <div className="flex flex-col items-start gap-3">
          <h1 className="text-2xl font-semibold">Page introuvable</h1>
          <p className="text-slate-600">Cette adresse ne correspond à aucun écran.</p>
          <a href="#/" className="font-medium text-emerald-700 hover:underline">
            ← Mes groupes
          </a>
        </div>
      ) : route.name === 'group' ? (
        // key : repart d'un état vierge quand on passe d'un groupe à un autre.
        <GroupDetailPage key={route.groupId} groupId={route.groupId} />
      ) : (
        <GroupsPage />
      )}
    </AppLayout>
  )
}
