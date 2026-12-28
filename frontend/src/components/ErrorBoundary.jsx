import { Component } from 'react'

// Dernier filet de sécurité (cahier 2.2.3) : une erreur de rendu ne doit jamais
// laisser un écran blanc. React n'offre cette capture que via un composant classe.
export default class ErrorBoundary extends Component {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  componentDidCatch(error, info) {
    console.error('Erreur de rendu', error, info.componentStack)
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <main className="mx-auto flex min-h-screen max-w-md flex-col items-center justify-center gap-4 p-6 text-center">
        <h1 className="text-3xl font-bold text-emerald-700">ColocDZ</h1>
        <p role="alert" className="text-slate-600">
          Une erreur inattendue est survenue. Rechargez la page pour continuer.
        </p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="rounded-lg bg-emerald-600 px-4 py-2 font-semibold text-white hover:bg-emerald-700"
        >
          Recharger la page
        </button>
      </main>
    )
  }
}
