from io import BytesIO

import pytest
from pypdf import PdfReader

from app.pdf_service import build_order_pdf


ORDER = {
    'id': 1, 'publicNumber': 'VG-2026-00001', 'orderStatus': 'confirmed', 'customerName': 'Cliente', 'catalogLabel': 'Villas',
    'subtotal': '25.00', 'total': '25.00', 'units': 2,
    'items': [{'ref': 'DYN-001~~novo-fornecedor', 'name': 'Produto', 'quantity': 2, 'unitPrice': '12.50', 'lineTotal': '25.00'}],
}


@pytest.mark.parametrize('hide_prices', [False, True])
@pytest.mark.parametrize('header', ['full', 'compact', 'hidden'])
def test_pdf_uses_vector_logo_and_visible_reference(hide_prices, header):
    reader = PdfReader(BytesIO(build_order_pdf(ORDER, hide_prices=hide_prices, layout={'headerStyle': header})))
    text = reader.pages[0].extract_text()
    assert 'DYN-001' in text and '~~' not in text
    assert ('SEM PRE' in text) == (hide_prices and header != 'hidden')
    curves = reader.pages[0].get_contents().get_data().count(b' c')
    assert (curves > 200) == (header != 'hidden')
    assert 'Vitor Gouveia' in reader.metadata.title
