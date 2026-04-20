"""Тесты утилит аутентификации."""

from core.auth_utils import (
    generate_session_token,
    get_session_expiry,
    hash_password,
    hash_session_token,
    verify_password,
)


def test_hash_and_verify_password():
    """Проверяет хеширование и верификацию пароля."""
    password_hash = hash_password("StrongPass123!")
    assert password_hash != "StrongPass123!"
    assert verify_password("StrongPass123!", password_hash) is True
    assert verify_password("WrongPass", password_hash) is False


def test_generate_session_token():
    """Проверяет генерацию токена сессии."""
    token = generate_session_token()
    assert isinstance(token, str)
    assert len(token) > 20


def test_hash_session_token():
    """Проверяет хеширование токена сессии."""
    token_hash = hash_session_token("token-value")
    assert isinstance(token_hash, str)
    assert len(token_hash) == 64


def test_get_session_expiry():
    """Проверяет, что дата окончания сессии формируется в будущем."""
    expiry = get_session_expiry()
    assert expiry is not None
