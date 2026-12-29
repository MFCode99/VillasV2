from io import BytesIO
from uuid import uuid4

from openpyxl import Workbook

from app.db import SessionLocal
from app.catalog import CatalogService
from app.models import Catalog, Category, Product, User
from app.order_service import OrderService
from app.pdf_service import _grouped_items
from app.services import UserAdminService


def _login_admin(client):
    username = f'admin_{uuid4().hex}'
    with SessionLocal() as db:
        UserAdminService().create_user(db, username=username, password='secret123', full_name='Dynamic Catalog Admin', role='admin', active=True)
    response = client.post('/api/v1/auth/login', json={'username': username, 'password': 'secret123'})
    assert response.status_code == 200
    return {'X-CSRF-Token': response.json()['csrfToken']}


def _workbook() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'PRODUTOS'
    sheet.append(['Referência', 'Marca', 'Categoria', 'Subcategoria', 'Descrição', 'Preço Unitário', 'Múltiplo', 'Atalhos de quantidade'])
    sheet.append(['DYN-001', 'Marca', 'Consumíveis', 'Recargas', 'Produto dinâmico', '1,25', 2, '6, 12'])
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def test_admin_creates_catalog_and_imports_full_excel_structure(client):
    headers = _login_admin(client)
    created = client.post('/api/v1/admin/catalogs', headers=headers, json={
        'label': 'Novo Catálogo', 'slug': 'novo-catalogo', 'description': 'Teste',
        'icon': 'mdi-bookshelf', 'minimum_total': '125.00', 'sort_order': 30, 'active': True,
    })
    assert created.status_code == 201
    assert created.json()['catalog']['minimumTotal'] == '125.00'

    preview = client.post('/api/v1/admin/import/products/preview', headers=headers, data={'catalog': 'novo-catalogo'}, files={'file': ('produtos.xlsx', _workbook(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')})
    assert preview.status_code == 200
    payload = preview.json()
    assert payload['summary']['create'] == 1
    assert len(payload['categories']) == 2

    committed = client.post('/api/v1/admin/import/products/commit', headers=headers, json={'rows': [row['payload'] for row in payload['rows']], 'categories': payload['categories'], 'update_existing': True})
    assert committed.status_code == 200
    with SessionLocal() as db:
        product = db.get(Product, 'DYN-001')
        category = db.get(Category, product.category_slug)
        assert product.catalog_slug == 'novo-catalogo'
        assert category.label == 'Recargas'
        assert db.get(Category, category.parent_slug).label == 'Consumíveis'

    template = client.get('/api/v1/admin/import/products/template.xlsx')
    assert template.status_code == 200
    assert template.content.startswith(b'PK')


def test_same_reference_in_two_catalogs_stays_separate(client):
    headers = _login_admin(client)
    assert client.post('/api/v1/admin/catalogs', headers=headers, json={
        'label': 'Novo Fornecedor', 'slug': 'novo-fornecedor', 'minimum_total': '1.00', 'sort_order': 30, 'active': True,
    }).status_code == 201
    base = {'ref': 'DYN-001', 'product_type': 'Teste', 'quantity_step': 1}
    first = client.post('/api/v1/admin/products', headers=headers, json={**base, 'catalog_slug': 'villas', 'name': 'Produto original', 'price': '300'})
    assert first.status_code == 201
    assert first.json()['product']['ref'] == 'DYN-001'

    def run_import(price_name=None):
        preview = client.post('/api/v1/admin/import/products/preview', headers=headers, data={'catalog': 'novo-fornecedor'}, files={'file': ('p.xlsx', _workbook(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}).json()
        rows = [row['payload'] for row in preview['rows']]
        if price_name:
            rows[0]['name'] = price_name
        done = client.post('/api/v1/admin/import/products/commit', headers=headers, json={'catalog': 'novo-fornecedor', 'rows': rows, 'categories': preview['categories'], 'update_existing': True})
        assert done.status_code == 200
        return preview['summary'], done.json()

    summary, done = run_import()
    assert (summary['create'], summary['update'], summary['sharedReferences']) == (1, 0, 1)
    assert (done['created'], done['updated']) == (1, 0)
    key = 'DYN-001~~novo-fornecedor'
    with SessionLocal() as db:
        assert (db.get(Product, 'DYN-001').name, db.get(Product, 'DYN-001').catalog_slug) == ('Produto original', 'villas')
        assert db.get(Product, key).catalog_slug == 'novo-fornecedor'

    # A second import updates the new supplier's product, never the original.
    summary, done = run_import('Nome atualizado')
    assert (summary['create'], summary['update'], summary['sharedReferences']) == (0, 1, 0)
    assert (done['created'], done['updated']) == (0, 1)
    with SessionLocal() as db:
        assert db.get(Product, key).name == 'Nome atualizado'
        assert db.get(Product, 'DYN-001').name == 'Produto original'
        assert db.query(Product).count() == 2
    assert client.post(f"/api/v1/admin/import/products/history/{done['batch']['id']}/rollback", headers=headers).json()['restored'] == 1
    with SessionLocal() as db:
        assert db.get(Product, key).name == 'Produto dinâmico'

    # Within one catalogue references remain unique, including when moving a product.
    duplicate = client.post('/api/v1/admin/products', headers=headers, json={**base, 'catalog_slug': 'novo-fornecedor', 'name': 'Repetido', 'price': '1'})
    assert (duplicate.status_code, duplicate.json()['detail']) == (409, 'ref_exists')
    moved = client.put(f'/api/v1/admin/products/{key}', headers=headers, json={**base, 'ref': key, 'catalog_slug': 'villas', 'name': 'Movido', 'price': '1'})
    assert (moved.status_code, moved.json()['detail']) == (409, 'ref_exists')
    assert client.post('/api/v1/admin/products', headers=headers, json={**base, 'ref': 'A~~b', 'catalog_slug': 'villas', 'name': 'X', 'price': '1'}).json()['detail'] == 'invalid_reference'

    # Search matches the visible reference, not the internal suffix.
    with SessionLocal() as db:
        def found(**filters):
            return {item.ref for item in CatalogService().list_products(db, catalog=None, **filters).items}
        assert found(q='DYN-001') == found(ref='DYN-001') == {'DYN-001', key}
        assert found(q='novo-forn') == set()

    # The visible reference opens the right product, and each cart and order keeps its own.
    assert client.get('/api/v1/catalog/novo-fornecedor/DYN-001').json()['product']['ref'] == key
    assert client.get('/api/v1/catalog/villas/DYN-001').json()['product']['name'] == 'Produto original'
    for slug, ref, quantity in (('villas', 'DYN-001', 1), ('novo-fornecedor', key, 2)):
        added = client.post('/me/cart/items', headers=headers, json={'catalog_slug': slug, 'idempotency_key': uuid4().hex, 'ref': ref, 'quantity': quantity})
        assert [item['ref'] for item in added.json()['cart']['items']] == [ref]
    with SessionLocal() as db:
        customer_id = db.query(User.id).scalar()
    with SessionLocal() as db:
        order = OrderService().submit_order(db, user_id=customer_id,idempotency_key=uuid4().hex, request_id=None, cart_revision=None, catalog_slug='novo-fornecedor')
    assert [(line['ref'], line['name']) for line in order['items']] == [(key, 'Produto dinâmico')]
    assert _grouped_items(order)[0]['products'][0]['ref'] == 'DYN-001'
    assert client.get('/api/v1/cart', params={'catalog': 'villas'}).json()['cart']['lines'] == 1
    assert client.get('/api/v1/cart', params={'catalog': 'novo-fornecedor'}).json()['cart']['lines'] == 0


def test_statistics_keep_inactive_catalogs_and_support_annual_view(client):
    headers = _login_admin(client)
    created = client.post('/api/v1/admin/catalogs', headers=headers, json={
        'label': 'Catálogo Arquivado', 'slug': 'catalogo-arquivado', 'description': 'Histórico',
        'icon': 'mdi-archive-outline', 'minimum_total': '0.00', 'sort_order': 90, 'active': False,
    })
    assert created.status_code == 201

    monthly = client.get('/api/v1/admin/statistics', params={'scope': 'month', 'year': 2026, 'month': 1})
    assert monthly.status_code == 200
    inactive = next(row for row in monthly.json()['detail']['catalog_breakdown'] if row['slug'] == 'catalogo-arquivado')
    assert inactive['active'] is False
    assert float(inactive['revenue']) == 0.0

    annual = client.get('/api/v1/admin/statistics', params={'scope': 'year', 'year': 2026})
    assert annual.status_code == 200
    assert annual.json()['scope'] == 'year'
    assert len(annual.json()['detail']['months']) == 12

    exported = client.get('/admin/estatisticas/export.xlsx', params={'scope': 'year', 'year': 2026})
    assert exported.status_code == 200
    assert exported.content.startswith(b'PK')


def test_category_icons_and_confirmed_deletion_keep_products(client):
    headers = _login_admin(client)
    parent = client.post('/api/v1/admin/categories', headers=headers, json={
        'slug': 'material-escolar', 'catalog_slug': 'villas', 'parent_slug': None,
        'label': 'Material escolar', 'icon': 'mdi-school-outline', 'sort_order': 1, 'active': True,
    })
    assert parent.status_code == 200
    assert parent.json()['category']['icon'] == 'mdi-school-outline'
    child = client.post('/api/v1/admin/categories', headers=headers, json={
        'slug': 'cadernos', 'catalog_slug': 'villas', 'parent_slug': 'material-escolar',
        'label': 'Cadernos', 'icon': 'mdi-book-open-page-variant-outline', 'sort_order': 2, 'active': True,
    })
    assert child.status_code == 200
    with SessionLocal() as db:
        db.add(Product(ref='ICON-001', catalog_slug='villas', name='Caderno', product_type='Escolar', category_slug='cadernos', price=1, colors_json=[], sizes_json=[], active=True, manual_active=True, season='ambos', quantity_step=1, metadata_json={}))
        db.commit()

    deleted = client.delete('/api/v1/admin/categories/material-escolar', headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()['deletedChildren'] == 1
    assert deleted.json()['unassignedProducts'] == 1
    with SessionLocal() as db:
        assert db.get(Category, 'material-escolar') is None
        assert db.get(Category, 'cadernos') is None
        assert db.get(Product, 'ICON-001').category_slug is None


def test_custom_empty_catalog_can_be_deleted_but_system_catalogs_are_protected(client):
    headers = _login_admin(client)
    assert client.post('/api/v1/admin/catalogs', headers=headers, json={
        'label': 'Temporário', 'slug': 'temporario', 'description': '', 'icon': 'mdi-archive-outline',
        'minimum_total': '0.00', 'sort_order': 99, 'active': False,
    }).status_code == 201
    assert client.post('/api/v1/admin/categories', headers=headers, json={
        'slug': 'temporario-categoria', 'catalog_slug': 'temporario', 'parent_slug': None,
        'label': 'Temporária', 'icon': 'mdi-tag-outline', 'sort_order': 1, 'active': True,
    }).status_code == 200

    deleted = client.delete('/api/v1/admin/catalogs/temporario', headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()['deletedCategories'] == 1
    assert client.delete('/api/v1/admin/catalogs/villas', headers=headers).status_code == 409
    with SessionLocal() as db:
        assert db.get(Catalog, 'temporario') is None
        assert db.get(Category, 'temporario-categoria') is None
