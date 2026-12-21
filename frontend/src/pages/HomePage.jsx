import AppLayout from '../components/AppLayout.jsx'
import { useRoute } from '../lib/router.js'
import GroupDetailPage from './GroupDetailPage.jsx'
import GroupsPage from './GroupsPage.jsx'

// Écrans connectés : liste des groupes ou détail d'un groupe selon l'URL.
export default function HomePage() {
  const route = useRoute()

  return (
    <AppLayout>
      {route.name === 'group' ? (
        // key : repart d'un état vierge quand on passe d'un groupe à un autre.
        <GroupDetailPage key={route.groupId} groupId={route.groupId} />
      ) : (
        <GroupsPage />
      )}
    </AppLayout>
  )
}
