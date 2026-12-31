import pytest
from fastapi.testclient import TestClient
from backend.app import create_app

CUSTOMER = {'X-API-Key': 'customer-v1'}
OPERATOR = {'X-API-Key': 'operator-v1'}
ADMIN = {'X-API-Key': 'admin-v1'}


@pytest.fixture
def client(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path/'v1.db'}",
                     api_key='customer-v1', operator_api_key='operator-v1', admin_api_key='admin-v1')
    with TestClient(app) as c:
        yield c


def request(client, quantity=4, version=1):
    payload = {'stock_quantity': quantity, 'expected_version': version, 'reason': 'Operator counted shelf demo items'}
    return client.post('/v1/operator/stock-requests?sku=LGO-001', headers=OPERATOR, json=payload)


def test_knowledge_requires_auth(client):
    assert client.post('/v1/knowledge/search', json={'query': 'rain jacket'}).status_code == 401
    assert client.post('/v1/knowledge/search', json={'query': 'rain jacket'}, headers=CUSTOMER).status_code == 200


def test_knowledge_answer_has_source_ids(client):
    response = client.post('/v1/knowledge/answer', json={'query': 'windbreaker rain jacket'}, headers=CUSTOMER)
    assert response.status_code == 200
    data = response.json()
    assert data['grounded'] and data['citations']
    assert data['retrieval'] == 'tfidf_lexical'


def test_knowledge_unknown_query_returns_abstain(client):
    response = client.post('/v1/knowledge/answer', json={'query': 'zxqv meaningless turtle'}, headers=CUSTOMER)
    assert not response.json()['grounded']
    assert response.json()['citations'] == []


def test_customer_cannot_submit_stock_request(client):
    assert client.post('/v1/operator/stock-requests?sku=LGO-001', headers=CUSTOMER,
                       json={'stock_quantity': 4, 'expected_version': 1, 'reason': 'Reason long enough'}).status_code == 403


def test_operator_cannot_approve_or_see_metrics(client):
    created = request(client)
    assert created.status_code == 201
    key = created.json()['id']
    assert client.post(f'/v1/admin/stock-requests/{key}/approve', headers=OPERATOR,
                       json={'note': 'Approved after independent count'}).status_code == 403
    assert client.get('/v1/admin/metrics', headers=OPERATOR).status_code == 403


def test_admin_cannot_submit_operator_request(client):
    payload = {'stock_quantity': 4, 'expected_version': 1, 'reason': 'Reason long enough'}
    assert client.post('/v1/operator/stock-requests?sku=LGO-001', json=payload, headers=ADMIN).status_code == 403


def test_approval_changes_inventory_and_writes_audit(client):
    created = request(client)
    assert created.status_code == 201
    req_id = created.json()['id']
    before = client.get('/v1/products/LGO-001', headers=CUSTOMER).json()
    assert before['stock_quantity'] == 10
    changed = client.post(f'/v1/admin/stock-requests/{req_id}/approve', headers=ADMIN,
                          json={'note': 'Count confirmed by demo admin'})
    assert changed.status_code == 200
    assert changed.json()['status'] == 'approved'
    after = client.get('/v1/products/LGO-001', headers=CUSTOMER).json()
    assert after['stock_quantity'] == 4
    audit = client.get('/v1/admin/audit', headers=ADMIN).json()
    assert audit['total'] == 1
    assert audit['items'][0]['actor'] == 'demo_admin_approval'
    assert client.post(f'/v1/admin/stock-requests/{req_id}/approve', headers=ADMIN,
                       json={'note': 'Attempt duplicate approval'}).status_code == 409


def test_reject_does_not_change_inventory(client):
    req_id = request(client).json()['id']
    result = client.post(f'/v1/admin/stock-requests/{req_id}/reject', headers=ADMIN,
                         json={'note': 'The proposed count lacks evidence'})
    assert result.status_code == 200
    assert result.json()['status'] == 'rejected'
    assert client.get('/v1/products/LGO-001', headers=CUSTOMER).json()['stock_quantity'] == 10
    assert client.get('/v1/admin/audit', headers=ADMIN).json()['total'] == 0


def test_stale_proposal_is_not_applied(client):
    req_id = request(client).json()['id']
    direct = client.put('/v1/admin/products/LGO-001/stock', headers=ADMIN,
                        json={'stock_quantity': 7, 'expected_version': 1, 'reason': 'Another inventory adjustment'})
    assert direct.status_code == 200
    result = client.post(f'/v1/admin/stock-requests/{req_id}/approve', headers=ADMIN,
                         json={'note': 'Approved after shelf confirmation'})
    assert result.status_code == 409
    requests = client.get('/v1/admin/stock-requests', headers=ADMIN).json()['items']
    assert requests[0]['status'] == 'stale'
    assert client.get('/v1/products/LGO-001', headers=CUSTOMER).json()['stock_quantity'] == 7


def test_proposal_validation_and_unknown_product(client):
    assert request(client, version=0).status_code == 422
    payload = {'stock_quantity': 4, 'expected_version': 1, 'reason': 'A reason with adequate length'}
    assert client.post('/v1/operator/stock-requests?sku=BAD-001', headers=OPERATOR, json=payload).status_code == 404


def test_telemetry_does_not_expose_keys_or_paths(client):
    client.get('/v1/products/LGO-001', headers=CUSTOMER)
    response = client.get('/v1/admin/metrics', headers=ADMIN)
    assert response.status_code == 200
    assert response.json()['scope'] == 'single_process_demo'
    dumped = str(response.json())
    assert 'customer-v1' not in dumped and 'admin-v1' not in dumped
    assert any('/v1/products/{sku}' in entry['route'] for entry in response.json()['routes'])


def test_roles_must_have_different_keys(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path/'dup.db'}", api_key='dup', admin_api_key='different', operator_api_key='dup')
    with TestClient(app) as c:
        assert c.get('/v1/products', headers={'X-API-Key': 'dup'}).status_code == 503
