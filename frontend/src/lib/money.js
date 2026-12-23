// Montants manipulés en centimes entiers (BigInt) : jamais de flottants (RM-02).
export function toCents(text) {
  const match = /^(\d{1,10})(?:[.,](\d{1,2}))?$/.exec(text.trim())
  if (!match) return null
  return BigInt(match[1]) * 100n + BigInt((match[2] ?? '').padEnd(2, '0'))
}

export function formatCents(cents) {
  const sign = cents < 0n ? '-' : ''
  const value = cents < 0n ? -cents : cents
  return `${sign}${value / 100n}.${String(value % 100n).padStart(2, '0')}`
}

// Même arrondi que le serveur : ROUND_HALF_UP au centime (P-03).
export function convertCents(cents, rate) {
  const [units, decimals = ''] = rate.split('.')
  const scaled = BigInt(units + decimals.padEnd(8, '0').slice(0, 8))
  return (cents * scaled + 50000000n) / 100000000n
}
