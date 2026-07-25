from __future__ import annotations

from fastapi.testclient import TestClient


def test_register_login_refresh_and_me(client: TestClient):
    payload = {'name':'Gabriel Test','email':'gabriel@example.com','password':'Password123!','workspace_name':'Portfolio'}
    created = client.post('/api/auth/register', json=payload)
    assert created.status_code == 201
    tokens = created.json()
    assert tokens['access_token'] and tokens['refresh_token']

    duplicate = client.post('/api/auth/register', json=payload)
    assert duplicate.status_code == 409

    login = client.post('/api/auth/login', json={'email':payload['email'],'password':payload['password']})
    assert login.status_code == 200
    headers = {'Authorization': f"Bearer {login.json()['access_token']}"}
    me = client.get('/api/auth/me', headers=headers)
    assert me.status_code == 200
    assert me.json()['user']['email'] == payload['email']
    assert me.json()['workspaces'][0]['name'] == 'Portfolio'

    refreshed = client.post('/api/auth/refresh', json={'refresh_token':login.json()['refresh_token']})
    assert refreshed.status_code == 200
    replay = client.post('/api/auth/refresh', json={'refresh_token':login.json()['refresh_token']})
    assert replay.status_code == 401
