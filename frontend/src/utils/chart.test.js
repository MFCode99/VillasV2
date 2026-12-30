import { describe, expect, it } from 'vitest'
import { niceScale } from './chart'

describe('niceScale', () => {
  it('uses round steps that cover the largest value', () => {
    expect(niceScale(16894.8)).toEqual({ max: 20000, ticks: [0, 5000, 10000, 15000, 20000] })
    for (const value of [0.4, 7, 99, 100, 1234, 80137]) {
      const scale = niceScale(value)
      expect(scale.max).toBeGreaterThanOrEqual(value)
      expect(scale.ticks.length).toBeLessThanOrEqual(5)
    }
  })
  it('handles an empty period', () => expect(niceScale(0)).toEqual({ max: 1, ticks: [0] }))
})
