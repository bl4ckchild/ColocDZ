// Client HTTP de l'API ColocDZ.
// Le token JWT est gardé dans sessionStorage (ADR-003) : il disparaît à la fermeture
// de l'onglet et expire de toute façon après 30 minutes.

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
).replace(/\/$/, '')

const TOKEN_KEY = 'colocdz_token'

export class ApiError extends Error {
  constructor(status, message, details = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.details = details
  }
}

// --- Token ---------------------------------------------------------------------

export function getToken() {
  return sessionStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  sessionStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  sessionStorage.removeItem(TOKEN_KEY)
}

// Date d'expiration (ms) lue dans le token, sans vérifier la signature :
// seule l'API fait foi, ceci sert uniquement à prévenir l'utilisateur à temps.
export function getTokenExpiry(token) {
  try {
    const base64 = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
    const { exp } = JSON.parse(atob(base64))
    return typeof exp === 'number' ? exp * 1000 : null
  } catch {
    return null
  }
}

// Appelé quand l'API répond 401 à une requête authentifiée (token expiré).
let unauthorizedHandler = null
export function onUnauthorized(handler) {
  unauthorizedHandler = handler
}

// --- Requêtes --------------------------------------------------------------------

function errorMessage(status, body) {
  const detail = body?.detail
  if (typeof detail === 'string') return detail
  if (status === 422) return 'Certaines informations sont invalides.'
  if (status >= 500) return 'Le serveur a rencontré une erreur. Réessayez plus tard.'
  return `Erreur inattendue (${status}).`
}

export async function apiFetch(path, { body, form, auth = true, signal, method } = {}) {
  const headers = {}
  let payload
  if (form) {
    headers['Content-Type'] = 'application/x-www-form-urlencoded'
    payload = new URLSearchParams(form)
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  const token = auth ? getToken() : null
  if (token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: method ?? (payload ? 'POST' : 'GET'),
      headers,
      body: payload,
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new ApiError(0, 'Impossible de joindre le serveur. Vérifiez votre connexion.')
  }

  if (response.status === 204) return null
  const data = await response.json().catch(() => null)

  if (!response.ok) {
    if (response.status === 401 && token && unauthorizedHandler) unauthorizedHandler()
    throw new ApiError(
      response.status,
      errorMessage(response.status, data),
      data?.detail ?? null,
    )
  }
  return data
}

// --- Routes ------------------------------------------------------------------------

export function getHealth(signal) {
  return apiFetch('/health', { auth: false, signal })
}

export function registerUser(username, password) {
  return apiFetch('/auth/register', { body: { username, password }, auth: false })
}

export function loginUser(username, password) {
  // FastAPI attend un formulaire OAuth2, pas du JSON.
  return apiFetch('/auth/login', { form: { username, password }, auth: false })
}

export function getMe(signal) {
  return apiFetch('/auth/me', { signal })
}

// --- Groupes (S1-5) ------------------------------------------------------------------

export function getGroups(signal) {
  return apiFetch('/groups', { signal })
}

export function getGroup(groupId, signal) {
  return apiFetch(`/groups/${groupId}`, { signal })
}

export function createGroup(name) {
  return apiFetch('/groups', { body: { name } })
}

export function addMember(groupId, username) {
  return apiFetch(`/groups/${groupId}/members`, { body: { username } })
}

// --- Quitter et supprimer un groupe (S2-2) ---------------------------------------------

export function leaveGroup(groupId) {
  return apiFetch(`/groups/${groupId}/members/me`, { method: 'DELETE' })
}

export function deleteGroup(groupId) {
  return apiFetch(`/groups/${groupId}`, { method: 'DELETE' })
}
