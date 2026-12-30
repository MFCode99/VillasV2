// Builds the side menu from the category tree. Every catalogue follows the same rule, including the ones added later.
const utilityKeys = { 'interpilhas-pilhas': 'pilhas', 'interpilhas-ambientadores': 'ambientadores', 'interpilhas-colas-adesivos': 'colas' }
const utilityIcons = { 'interpilhas-pilhas': 'mdi-battery-charging-medium', 'interpilhas-ambientadores': 'mdi-spray-bottle', 'interpilhas-colas-adesivos': 'mdi-bottle-tonic-outline' }

function subcategories(category, path, key) {
  return (category.children || []).map(child => ({
    key: child.slug, title: child.label, icon: child.icon || 'mdi-chevron-right',
    to: { path, query: { categoria: key, subcategoria: child.slug } },
  }))
}

export function catalogMenu(catalogs) {
  return catalogs.flatMap(catalog => {
    const categories = catalog.categories || []
    // Utilidades has no entry of its own: each main category is a group in the menu.
    if (catalog.slug === 'interpilhas') return categories.map(category => {
      const path = '/catalogo/utilidades'
      const key = utilityKeys[category.slug] || category.slug
      return {
        key: category.slug, title: category.label, icon: category.icon || utilityIcons[category.slug] || 'mdi-shape-outline',
        to: { path, query: { categoria: key } }, allTitle: 'Ver todos', children: subcategories(category, path, key),
      }
    })
    const path = `/catalogo/${catalog.slug}`
    return [{
      key: catalog.slug, title: catalog.label, icon: catalog.slug === 'villas' ? 'mdi-hanger' : catalog.icon || 'mdi-bookshelf', to: path, allTitle: 'Ver todos',
      children: categories.flatMap(category => {
        const children = subcategories(category, path, category.slug)
        return [
          { key: category.slug, title: category.label, icon: category.icon || 'mdi-tag-outline', to: { path, query: { categoria: category.slug } }, parent: children.length > 0 },
          ...children.map(child => ({ ...child, nested: true })),
        ]
      }),
    }]
  })
}
