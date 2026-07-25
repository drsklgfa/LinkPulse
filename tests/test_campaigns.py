from __future__ import annotations

from fastapi.testclient import TestClient


def test_campaign_crud_and_link_assignment(client: TestClient, auth_headers: dict[str,str]):
    created = client.post('/api/campaigns', headers=auth_headers, json={'name':'Launch','description':'Portfolio launch','color':'#8b5cf6'})
    assert created.status_code == 201
    campaign = created.json()
    link = client.post('/api/links', headers=auth_headers, json={'title':'Launch Link','destination_url':'https://example.com','campaign_id':campaign['id']})
    assert link.status_code == 201
    listing = client.get('/api/campaigns', headers=auth_headers).json()
    assert listing[0]['link_count'] == 1
    updated = client.patch(f"/api/campaigns/{campaign['id']}", headers=auth_headers, json={'name':'Launch 2'})
    assert updated.status_code == 200 and updated.json()['name'] == 'Launch 2'
    removed = client.delete(f"/api/campaigns/{campaign['id']}", headers=auth_headers)
    assert removed.status_code == 204
