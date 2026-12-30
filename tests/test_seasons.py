from uuid import uuid4

from app.catalog import find_catalog_product
from app.db import SessionLocal
from app.models import Catalog, Category
from app.services import UserAdminService


def _login(client, role):
    username = f'{role}_{uuid4().hex}'
    with SessionLocal() as db:
        UserAdminService().create_user(db, username=username, password='secret123', full_name='Seasons', role=role, active=True)
    response = client.post('/api/v1/auth/login', json={'username': username, 'password': 'secret123'})
    assert response.status_code == 200
    return {'X-CSRF-Token': response.json()['csrfToken']}


def _row(catalog, ref, **extra):
    return {'ref': ref, 'catalog_slug': catalog, 'name': 'Escadote', 'product_type': 'Casa', 'price': '10.00', 'quantity_step': 1, **extra}


def _catalog():
    slug = f'casa-{uuid4().hex[:8]}'
    with SessionLocal() as db:
        db.add(Catalog(slug=slug, label='Casa', active=True, sort_order=90, minimum_total=0))
        db.commit()
    return slug


def _season(slug, ref):
    with SessionLocal() as db:
        return find_catalog_product(db, ref, slug).season


def test_not_applicable_and_custom_seasons(client):
    headers = _login(client, 'admin')
    slug = _catalog()
    values = [item['value'] for item in client.get('/api/v1/catalog/seasons').json()['seasons']]
    assert values[:4] == ['ambos', 'inverno', 'verao', 'na']

    label = f'Época {uuid4().hex[:6]}'
    created = client.post('/api/v1/admin/seasons', headers=headers, json={'label': label})
    assert created.status_code == 201
    value = created.json()['season']['value']
    assert len(value) <= 20
    assert client.post('/api/v1/admin/seasons', headers=headers, json={'label': label.upper()}).status_code == 409
    assert client.post('/api/v1/admin/seasons', headers=headers, json={'label': 'n/a'}).status_code == 409
    assert client.post('/api/v1/admin/seasons', headers=headers, json={'label': '  '}).status_code == 400

    for ref, season in (('A1', 'na'), ('A2', value), ('A3', 'ambos')):
        assert client.post('/api/v1/admin/products', headers=headers, json=_row(slug, ref, season=season)).status_code in {200, 201}
    for season, expected in (('na', ['A1']), (value, ['A2']), ('ambos', ['A3'])):
        listed = client.get('/api/v1/catalog', params={'catalog': slug, 'season': season}).json()['items']
        assert [item['ref'] for item in listed] == expected

    assert client.delete(f'/api/v1/admin/seasons/{value}', headers=headers).status_code == 409
    assert client.delete('/api/v1/admin/seasons/na', headers=headers).status_code == 404
    assert client.put('/api/v1/admin/products/A2', headers=headers, json=_row(slug, 'A2', season='na')).status_code == 200
    removed = client.delete(f'/api/v1/admin/seasons/{value}', headers=headers)
    assert removed.status_code == 200
    assert value not in [item['value'] for item in removed.json()['seasons']]


def test_only_administrators_change_seasons(client):
    headers = _login(client, 'client')
    assert client.get('/api/v1/catalog/seasons').status_code == 200
    assert client.post('/api/v1/admin/seasons', headers=headers, json={'label': 'Natal'}).status_code == 403


def test_import_defaults_to_not_applicable_and_keeps_chosen_season(client):
    headers = _login(client, 'admin')
    slug = _catalog()

    def commit():
        response = client.post('/api/v1/admin/import/products/commit', headers=headers, json={'rows': [_row(slug, 'B1', season='ambos')], 'categories': [], 'update_existing': True})
        assert response.status_code == 200

    commit()
    assert _season(slug, 'B1') == 'na'
    assert client.put('/api/v1/admin/products/B1', headers=headers, json=_row(slug, 'B1', season='verao')).status_code == 200
    commit()
    assert _season(slug, 'B1') == 'verao'


def test_navigation_separates_subcategories_in_added_catalogues(client):
    _login(client, 'admin')
    slug = _catalog()
    with SessionLocal() as db:
        db.add(Category(slug=f'{slug}-casa', catalog_slug=slug, label='Casa', active=True, visible_on_site=True))
        db.flush()
        db.add(Category(slug=f'{slug}-escadas', catalog_slug=slug, parent_slug=f'{slug}-casa', label='Escadas', active=True, visible_on_site=True))
        db.commit()
    catalog = next(item for item in client.get('/api/v1/catalog/navigation').json()['catalogs'] if item['slug'] == slug)
    assert [(item['label'], [child['label'] for child in item['children']]) for item in catalog['categories']] == [('Casa', ['Escadas'])]
