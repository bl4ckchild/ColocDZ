import { useAuth } from '../context/AuthContext.jsx'

// Écran d'accueil après connexion. La liste des groupes arrive avec S1-5.
export default function HomePage() {
  const { user, logout } = useAuth()

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-3xl items-center justify-between p-4">
          <span className="text-xl font-bold text-emerald-700">ColocDZ</span>
          <div className="flex items-center gap-3 text-sm">
            <span className="hidden text-slate-600 sm:inline">
              Connecté en tant que <strong>{user.username}</strong>
            </span>
            <button
              type="button"
              onClick={() => logout()}
              className="whitespace-nowrap rounded-lg border border-slate-300 px-3 py-1.5 font-medium hover:bg-slate-100"
            >
              Se déconnecter
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-3xl p-4">
        <h1 className="text-2xl font-semibold">Bonjour {user.username} 👋</h1>
        <p className="mt-2 text-slate-600">Vos groupes de colocation apparaîtront ici.</p>
      </main>
    </div>
  )
}
