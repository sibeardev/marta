"""Unit tests for password hashing."""

from marta_api.auth.passwords import hash_password, verify_password


def test_hash_and_verify_password() -> None:
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert verify_password("secret123", hashed)
    assert not verify_password("wrong", hashed)
