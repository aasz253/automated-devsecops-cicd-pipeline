from app.security import (
    generate_session_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_password_roundtrip():
    stored = hash_password("s3cret-password", iterations=1_000)
    assert stored != "s3cret-password"
    assert verify_password("s3cret-password", stored) is True


def test_password_wrong_password_rejected():
    stored = hash_password("s3cret-password", iterations=1_000)
    assert verify_password("wrong-password", stored) is False


def test_password_salts_differ():
    a = hash_password("same-password-123", iterations=1_000)
    b = hash_password("same-password-123", iterations=1_000)
    assert a != b  # random per-hash salt


def test_verify_rejects_malformed_hash():
    assert verify_password("whatever-123", "not-a-real-hash") is False


def test_token_hash_is_not_token():
    token = generate_session_token()
    assert hash_token(token) != token
    assert hash_token(token) == hash_token(token)
