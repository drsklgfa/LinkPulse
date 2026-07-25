from __future__ import annotations

import jwt
import pytest

from app.security import create_access_token, decode_token, hash_password, make_unlock_token, verify_password, verify_unlock_token


def test_scrypt_password_hash_is_salted_and_verifiable():
    first = hash_password('Password123!')
    second = hash_password('Password123!')
    assert first != second
    assert verify_password('Password123!', first)
    assert not verify_password('wrong', first)


def test_jwt_type_and_unlock_tokens():
    token, _expires = create_access_token('user-1', 'workspace-1')
    payload = decode_token(token, 'access')
    assert payload['sub'] == 'user-1'
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(token, 'refresh')
    unlock = make_unlock_token('portfolio')
    assert verify_unlock_token(unlock, 'portfolio')
    assert not verify_unlock_token(unlock, 'other')
