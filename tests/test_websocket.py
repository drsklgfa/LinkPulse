from __future__ import annotations

from fastapi.testclient import TestClient


def test_authenticated_websocket_receives_click(client: TestClient):
    registered = client.post('/api/auth/register', json={'name':'Socket User','email':'socket@example.com','password':'Password123!','workspace_name':'Socket'})
    tokens = registered.json()
    headers = {'Authorization':f"Bearer {tokens['access_token']}"}
    link = client.post('/api/links', headers=headers, json={'title':'Socket Link','destination_url':'https://example.com','slug':'socket-link'}).json()
    with client.websocket_connect(f"/ws/analytics?token={tokens['access_token']}") as websocket:
        connected = websocket.receive_json()
        assert connected['type'] == 'connected'
        response = client.post(f"/api/links/{link['id']}/simulate", headers=headers)
        assert response.status_code == 200
        event = websocket.receive_json()
        assert event['type'] == 'click.recorded'
        assert event['data']['slug'] == 'socket-link'
