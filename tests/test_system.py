from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_ready_meta_and_static_app(client: TestClient):
    health = client.get('/api/health')
    assert health.status_code == 200 and health.json()['status'] == 'ok'
    assert client.get('/api/ready').json() == {'status':'ready'}
    assert 'websockets' in client.get('/api/meta').json()['features']
    page = client.get('/')
    assert page.status_code == 200 and 'LinkPulse Studio' in page.text
    assert client.get('/assets/app.js').status_code == 200
