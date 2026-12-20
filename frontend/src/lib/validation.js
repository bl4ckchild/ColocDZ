// Règle P-01, identique au backend : 3 à 30 caractères a-z, 0-9, _ ; mot de passe ≥ 8.
export const USERNAME_PATTERN = /^[a-z0-9_]{3,30}$/
export const PASSWORD_MIN_LENGTH = 8
export const PASSWORD_MAX_LENGTH = 128

export function validateUsername(username) {
  if (!username) return 'Le nom d’utilisateur est obligatoire.'
  if (!USERNAME_PATTERN.test(username)) {
    return '3 à 30 caractères : lettres minuscules, chiffres ou _.'
  }
  return null
}

export function validatePassword(password) {
  if (password.length < PASSWORD_MIN_LENGTH) {
    return `Au moins ${PASSWORD_MIN_LENGTH} caractères.`
  }
  if (password.length > PASSWORD_MAX_LENGTH) {
    return `Au plus ${PASSWORD_MAX_LENGTH} caractères.`
  }
  return null
}
