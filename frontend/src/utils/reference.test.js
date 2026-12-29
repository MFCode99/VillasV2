import { describe, expect, it } from 'vitest'
import { displayRef } from './reference'

describe('displayRef', () => {
  it('hides the catalogue scope and keeps ordinary references', () => {
    expect(displayRef('4424~~novo-fornecedor')).toBe('4424')
    expect(displayRef('AB-12/3')).toBe('AB-12/3')
    expect(displayRef(null)).toBe('')
  })
})
