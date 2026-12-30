import { describe, expect, it } from 'vitest'
import { formatMoney } from './money'

describe('formatMoney', () => {
  it('uses Portuguese separators without line breaks', () => {
    expect(formatMoney('1436.55')).toBe('1\u00a0436,55\u00a0€')
    expect(formatMoney(0.125, 3)).toBe('0,125\u00a0€')
    expect(formatMoney(null)).toBe('0,00\u00a0€')
  })
})
