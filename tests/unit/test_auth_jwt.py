"""Unit tests for JWT helpers."""

import uuid

import pytest

from marta_api.auth.jwt import create_access_token, decode_access_token


def test_create_and_decode_access_token_roundtrip() -> None:
    user_id = uuid.uuid4()

    token = create_access_token(
        user_id=user_id,
        role="member",
        email="member@example.com",
    )

    payload = decode_access_token(token)
    assert payload["sub"] == str(user_id)
    assert "tenant_id" not in payload
    assert payload["role"] == "member"
    assert payload["email"] == "member@example.com"
    assert "exp" in payload


def test_decode_access_token_rejects_invalid_token() -> None:
    with pytest.raises(ValueError, match="Invalid token"):
        decode_access_token("not-a-valid-token")
