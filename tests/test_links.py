from __future__ import annotations

from fastapi.testclient import TestClient


def create_link(client: TestClient, headers: dict[str,str], **overrides):
    payload = {'title':'My Portfolio','destination_url':'https://example.com/portfolio','slug':'portfolio'}
    payload.update(overrides)
    return client.post('/api/links', headers=headers, json=payload)


def test_link_crud_qr_redirect_and_analytics(client: TestClient, auth_headers: dict[str,str]):
    created = create_link(client, auth_headers, tags=['portfolio','github'], utm={'utm_source':'github'})
    assert created.status_code == 201, created.text
    link = created.json()
    assert link['state'] == 'active'
    assert link['short_url'].endswith('/r/portfolio')

    duplicate = create_link(client, auth_headers)
    assert duplicate.status_code == 409

    listing = client.get('/api/links?q=portfolio', headers=auth_headers)
    assert listing.status_code == 200 and listing.json()['total'] == 1

    updated = client.patch(f"/api/links/{link['id']}", headers=auth_headers, json={'title':'Updated Portfolio'})
    assert updated.status_code == 200 and updated.json()['title'] == 'Updated Portfolio'

    qr = client.get(f"/api/links/{link['id']}/qr.svg", headers=auth_headers)
    assert qr.status_code == 200 and '<svg' in qr.text

    redirect = client.get('/r/portfolio', follow_redirects=False, headers={'user-agent':'Mozilla/5.0 Chrome/130.0 Windows'})
    assert redirect.status_code == 307
    assert redirect.headers['location'].startswith('https://example.com/portfolio')
    assert 'utm_source=github' in redirect.headers['location']

    analytics = client.get('/api/analytics/dashboard?days=30', headers=auth_headers)
    assert analytics.status_code == 200
    assert analytics.json()['totals']['clicks'] == 1
    assert analytics.json()['totals']['unique'] == 1

    deleted = client.delete(f"/api/links/{link['id']}", headers=auth_headers)
    assert deleted.status_code == 204
    assert client.get('/r/portfolio', follow_redirects=False).status_code == 404


def test_password_protected_and_expiring_link(client: TestClient, auth_headers: dict[str,str]):
    created = create_link(client, auth_headers, slug='protected', password='secret123')
    assert created.status_code == 201
    locked = client.get('/r/protected', follow_redirects=False)
    assert locked.status_code == 200 and 'Protected destination' in locked.text
    wrong = client.post('/r/protected/unlock', content='password=wrong', headers={'content-type':'application/x-www-form-urlencoded'}, follow_redirects=False)
    assert wrong.status_code == 200
    unlocked = client.post('/r/protected/unlock', content='password=secret123', headers={'content-type':'application/x-www-form-urlencoded'}, follow_redirects=False)
    assert unlocked.status_code == 303
    cookie = unlocked.cookies.get('lp_unlock')
    final = client.get('/r/protected', cookies={'lp_unlock':cookie}, follow_redirects=False)
    assert final.status_code == 307


def test_simulated_click_and_csv_export(client: TestClient, auth_headers: dict[str,str]):
    link = create_link(client, auth_headers, slug='simulate').json()
    simulated = client.post(f"/api/links/{link['id']}/simulate", headers=auth_headers)
    assert simulated.status_code == 200
    csv = client.get('/api/analytics/export.csv', headers=auth_headers)
    assert csv.status_code == 200
    assert 'portfolio-demo' in csv.text
