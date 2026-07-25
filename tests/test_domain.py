from __future__ import annotations

import pytest

from app.domain import apply_utm, normalize_slug, parse_user_agent, validate_destination_url


def test_slug_normalization_and_reserved_names():
    assert normalize_slug('my-link_123') == 'my-link_123'
    with pytest.raises(ValueError):
        normalize_slug('api')
    with pytest.raises(ValueError):
        normalize_slug('x')


def test_destination_validation_blocks_unsafe_schemes_and_private_hosts():
    assert validate_destination_url('https://example.com/path') == 'https://example.com/path'
    with pytest.raises(ValueError):
        validate_destination_url('javascript:alert(1)')
    with pytest.raises(ValueError):
        validate_destination_url('http://127.0.0.1/private')


def test_utm_and_user_agent_parsing():
    result = apply_utm('https://example.com/page?a=1', {'utm_source': 'github', 'ignored': 'x'})
    assert 'a=1' in result and 'utm_source=github' in result and 'ignored' not in result
    assert parse_user_agent('Mozilla/5.0 (iPhone) AppleWebKit Safari/605.1') == ('Mobile', 'Safari', 'iOS')
