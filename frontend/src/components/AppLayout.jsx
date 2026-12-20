import { useAuth } from '../context/AuthContext.jsx'

// Cadre commun des écrans connectés : en-tête avec l'utilisateur et la déconnexion.
export default function AppLayout({ children }) {
  const { user, logout } = useAuth()

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-3xl items-center justify-between p-4">
          <a href="#/" className="text-xl font-bold text-emerald-700">
            ColocDZ
          </a>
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
      <main className="mx-auto max-w-3xl p-4">{children}</main>
    </div>
  )
}
