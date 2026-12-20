import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react'
import {
  clearToken,
  getMe,
  getToken,
  getTokenExpiry,
  loginUser,
  onUnauthorized,
  registerUser,
  setToken,
} from '../lib/api.js'

const AuthContext = createContext(null)

const SESSION_EXPIRED = 'Votre session a expiré (30 minutes). Reconnectez-vous.'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // 'checking' : un token existe, on vérifie qu'il est encore valide via /auth/me.
  const [status, setStatus] = useState(() => (getToken() ? 'checking' : 'anonymous'))
  const [notice, setNotice] = useState(null)
  const [token, setTokenState] = useState(() => getToken())

  const logout = useCallback((message = null) => {
    clearToken()
    setTokenState(null)
    setUser(null)
    setStatus('anonymous')
    setNotice(message)
  }, [])

  // Toute réponse 401 à une requête authentifiée déconnecte l'utilisateur.
  useEffect(() => {
    onUnauthorized(() => logout(SESSION_EXPIRED))
    return () => onUnauthorized(null)
  }, [logout])

  // Restaure la session au rechargement de la page.
  useEffect(() => {
    if (status !== 'checking') return
    const controller = new AbortController()
    getMe(controller.signal)
      .then((me) => {
        setUser(me)
        setStatus('authenticated')
      })
      .catch((error) => {
        if (error.name !== 'AbortError') logout()
      })
    return () => controller.abort()
  }, [status, logout])

  // Déconnexion automatique à l'expiration du token.
  useEffect(() => {
    if (!token) return
    const expiry = getTokenExpiry(token)
    if (!expiry) return
    const timer = setTimeout(
      () => logout(SESSION_EXPIRED),
      Math.max(expiry - Date.now(), 0),
    )
    return () => clearTimeout(timer)
  }, [token, logout])

  const login = useCallback(async (username, password) => {
    const { access_token: accessToken } = await loginUser(username, password)
    setToken(accessToken)
    setTokenState(accessToken)
    const me = await getMe()
    setNotice(null)
    setUser(me)
    setStatus('authenticated')
  }, [])

  const register = useCallback(
    async (username, password) => {
      await registerUser(username, password)
      await login(username, password)
    },
    [login],
  )

  const value = useMemo(
    () => ({ user, status, notice, login, register, logout }),
    [user, status, notice, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth doit être utilisé dans <AuthProvider>')
  return context
}
