import { describe, expect, it } from 'vitest'
import { catalogMenu } from './catalogMenu'

const tree = slug => ({ slug, label: 'Fornecedor', categories: [
  { slug: `${slug}-casa`, label: 'Casa', children: [{ slug: `${slug}-tabuas`, label: 'Tábuas' }, { slug: `${slug}-escadas`, label: 'Escadas' }] },
  { slug: `${slug}-soltos`, label: 'Soltos', children: [] },
] })

describe('catalogMenu', () => {
  it('shows subcategories for any catalogue, not only the built-in ones', () => {
    for (const slug of ['villas', 'sonecol', 'criado-amanha']) {
      const [group] = catalogMenu([tree(slug)])
      expect(group.to).toBe(`/catalogo/${slug}`)
      expect(group.children.map(item => [item.title, Boolean(item.parent), Boolean(item.nested)])).toEqual([
        ['Casa', true, false], ['Tábuas', false, true], ['Escadas', false, true], ['Soltos', false, false],
      ])
      expect(group.children[1].to).toEqual({ path: `/catalogo/${slug}`, query: { categoria: `${slug}-casa`, subcategoria: `${slug}-tabuas` } })
    }
  })

  it('keeps each Utilidades category as its own group with the short address', () => {
    const groups = catalogMenu([{ slug: 'interpilhas', categories: [{ slug: 'interpilhas-pilhas', label: 'Pilhas', children: [{ slug: 'interpilhas-pilhas-litio', label: 'Lítio' }] }, { slug: 'interpilhas-escolar', label: 'Escolar' }] }])
    expect(groups.map(group => [group.title, group.children.length])).toEqual([['Pilhas', 1], ['Escolar', 0]])
    expect(groups[0].children[0].to).toEqual({ path: '/catalogo/utilidades', query: { categoria: 'pilhas', subcategoria: 'interpilhas-pilhas-litio' } })
  })
})
