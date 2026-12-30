// Portuguese amounts: 1 436,55 €. Non-breaking spaces keep the value on one line.
export function formatMoney(value, digits = 2) {
  const amount = new Intl.NumberFormat('pt-PT', { minimumFractionDigits: digits, maximumFractionDigits: digits, useGrouping: 'always' }).format(Number(value || 0))
  return `${amount.replace(/\s/g, '\u00a0')}\u00a0€`
}
