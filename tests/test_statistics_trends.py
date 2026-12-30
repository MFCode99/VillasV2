from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from app.admin_business import AdminStatisticsService
from app.db import SessionLocal
from app.models import Catalog, Category, Order, OrderLine, Product, User
from app.services import UserAdminService


def _seed():
    with SessionLocal() as db:
        ids = []
        for name in ('antigo', 'novo'):
            username = f'{name}_{uuid4().hex}'
            UserAdminService().create_user(db, username=username, password='secret123', full_name=name, role='client', active=True)
            ids.append(db.query(User.id).filter(User.username == username).scalar())
    with SessionLocal() as db:
        if db.get(Catalog, 'villas') is None:
            db.add(Catalog(slug='villas', label='Villas', minimum_total=0, active=True, sort_order=0))
            db.flush()
        db.add(Category(slug='casa', catalog_slug='villas', label='Casa', active=True, sort_order=1))
        db.flush()
        db.add(Category(slug='mantas', catalog_slug='villas', parent_slug='casa', label='Mantas', active=True, sort_order=1))
        db.flush()
        db.add(Product(ref='T-1', catalog_slug='villas', category_slug='mantas', name='Manta', product_type='Teste', price=10, active=True, manual_active=True, quantity_step=1, metadata_json={}))
        db.flush()

        def order(user_id, when, total, status='confirmed'):
            units = total // 10
            row = Order(public_number=uuid4().hex[:20], request_id=uuid4().hex, user_id=user_id, customer_name='Cliente', subtotal=total, total=total, units=units, lines=1,
                        order_status=status, created_at=when, confirmed_at=None if status == 'pending' else when + timedelta(hours=4), snapshot_json={'catalog_slug': 'villas'})
            row.items = [OrderLine(product_ref='T-1', product_name='Manta', product_type='Teste', quantity=units, unit_price=10, line_total=total, snapshot_json={})]
            db.add(row)

        old, new = ids
        order(old, datetime(2025, 3, 5, 12), 50)
        order(old, datetime(2026, 2, 3, 12), 100)
        order(old, datetime(2026, 2, 25, 12), 900)
        order(old, datetime(2026, 3, 2, 12), 200)
        order(new, datetime(2026, 3, 9, 12), 100)
        order(new, datetime(2026, 3, 9, 13), 70, status='pending')
        db.commit()


def test_running_month_is_compared_with_the_same_days(client):
    _seed()
    with SessionLocal() as db:
        trends = AdminStatisticsService(reuse_orders=True).period_trends(db, scope='month', year=2026, month=3, now=datetime(2026, 3, 10, 18))
    assert trends['in_progress'] and trends['current_key'] == 10
    assert trends['current']['revenue'] == Decimal('300.00')
    # 25 February is after day 10, so it stays out of the comparison but remains in the chart.
    assert trends['previous']['revenue'] == Decimal('100.00')
    assert sum(row['revenue'] for row in trends['previous']['buckets']) == Decimal('1000.00')
    assert len(trends['previous']['buckets']) == 28
    assert trends['year_ago']['revenue'] == Decimal('50.00')
    assert trends['projection'] == Decimal('930.00')
    assert trends['customers']['new'] == {'customers': 1, 'orders': 1, 'revenue': Decimal('100.00')}
    assert trends['customers']['returning']['revenue'] == Decimal('200.00')
    assert [row['weekday'] for row in trends['weekdays'] if row['orders']] == [0]
    assert [(row['label'], row['units']) for row in trends['categories']] == [('Casa', 30)]
    assert trends['median_hours_to_confirm'] == 4.0
    assert trends['largest_order']['total'] == Decimal('200.00')
    assert trends['previous_products'] == {'T-1': 10}


def test_closed_periods_compare_in_full(client):
    _seed()
    service = AdminStatisticsService(reuse_orders=True)
    with SessionLocal() as db:
        month = service.period_trends(db, scope='month', year=2026, month=3, now=datetime(2026, 5, 1))
        year = service.period_trends(db, scope='year', year=2026, month=3, now=datetime(2027, 1, 1))
        january = service.period_trends(db, scope='month', year=2026, month=1, now=datetime(2026, 1, 31, 12))
        leap = service.period_trends(db, scope='year', year=2028, month=2, now=datetime(2028, 2, 29, 12))
    assert month['previous']['revenue'] == Decimal('1000.00') and month['projection'] is None
    assert year['current']['revenue'] == Decimal('1300.00') and year['previous']['revenue'] == Decimal('50.00')
    assert year['year_ago'] is None and len(year['previous']['buckets']) == 12
    assert (january['previous']['year'], january['previous']['month']) == (2025, 12)
    assert january['largest_order'] is None and january['median_hours_to_confirm'] is None
    assert leap['previous']['revenue'] == Decimal('0.00')


def test_statistics_endpoint_returns_trends(client):
    username = f'admin_{uuid4().hex}'
    with SessionLocal() as db:
        UserAdminService().create_user(db, username=username, password='secret123', full_name='Admin', role='admin', active=True)
    assert client.post('/api/v1/auth/login', json={'username': username, 'password': 'secret123'}).status_code == 200
    _seed()
    for scope in ('month', 'year'):
        payload = client.get('/api/v1/admin/statistics', params={'scope': scope, 'year': 2026, 'month': 3, 'catalog': 'villas'}).json()
        assert float(payload['trends']['current']['revenue']) == float(payload['detail']['confirmed_revenue'])
        assert payload['trends']['current']['orders'] == payload['detail']['confirmed_orders']
