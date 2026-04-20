"""Утилиты для работы с паролями и токенами сессий."""

import hashlib
import secrets
from datetime import timedelta

import bcrypt
from django.utils import timezone

SESSION_TTL_DAYS = 7


def hash_password(raw_password: str) -> str:
    """Хеширует пароль пользователя с помощью bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(raw_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(raw_password: str, password_hash: str) -> bool:
    """Проверяет соответствие введенного пароля хешу."""
    return bcrypt.checkpw(raw_password.encode("utf-8"), password_hash.encode("utf-8"))


def generate_session_token() -> str:
    """Генерирует случайный токен пользовательской сессии."""
    return secrets.token_urlsafe(48)


def hash_session_token(token: str) -> str:
    """Хеширует токен сессии для хранения в базе."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_session_expiry():
    """Возвращает дату окончания пользовательской сессии."""
    return timezone.now() + timedelta(days=SESSION_TTL_DAYS)
