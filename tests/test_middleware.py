"""Тесты middleware аутентификации."""

from django.test import RequestFactory
from django.utils import timezone

from core.auth_utils import hash_session_token
from core.middleware import CustomAuthMiddleware
from core.models import User, UserSession


def test_middleware_without_token(db):
    """Проверяет запрос без токена."""
    request = RequestFactory().get("/")
    CustomAuthMiddleware(lambda req: None).process_request(request)

    assert request.user is None
    assert request.session_obj is None


def test_middleware_with_invalid_token(db):
    """Проверяет запрос с токеном, для которого нет сессии."""
    request = RequestFactory().get("/", HTTP_AUTHORIZATION="Bearer invalid-token")
    CustomAuthMiddleware(lambda req: None).process_request(request)

    assert request.user is None
    assert request.session_obj is None


def test_middleware_with_bearer_token(db):
    """Проверяет определение пользователя по Bearer-токену."""
    user = User.objects.create(
        last_name="Иванов",
        first_name="Иван",
        middle_name="",
        email="middleware@example.com",
        password_hash="hash",
    )
    raw_token = "my-token"
    session = UserSession.objects.create(
        user=user,
        session_token_hash=hash_session_token(raw_token),
        expires_at=timezone.now() + timezone.timedelta(days=1),
        is_active=True,
    )

    request = RequestFactory().get("/", HTTP_AUTHORIZATION=f"Bearer {raw_token}")
    CustomAuthMiddleware(lambda req: None).process_request(request)

    assert request.user == user
    assert request.session_obj == session


def test_middleware_with_cookie_token(db):
    """Проверяет определение пользователя по cookie."""
    user = User.objects.create(
        last_name="Иванов",
        first_name="Иван",
        middle_name="",
        email="cookie@example.com",
        password_hash="hash",
    )
    raw_token = "cookie-token"
    UserSession.objects.create(
        user=user,
        session_token_hash=hash_session_token(raw_token),
        expires_at=timezone.now() + timezone.timedelta(days=1),
        is_active=True,
    )

    request = RequestFactory().get("/")
    request.COOKIES["session_id"] = raw_token
    CustomAuthMiddleware(lambda req: None).process_request(request)

    assert request.user == user


def test_middleware_expired_session(db):
    """Проверяет деактивацию истекшей сессии."""
    user = User.objects.create(
        last_name="Иванов",
        first_name="Иван",
        middle_name="",
        email="expired@example.com",
        password_hash="hash",
    )
    raw_token = "expired-token"
    session = UserSession.objects.create(
        user=user,
        session_token_hash=hash_session_token(raw_token),
        expires_at=timezone.now() - timezone.timedelta(minutes=1),
        is_active=True,
    )

    request = RequestFactory().get("/", HTTP_AUTHORIZATION=f"Bearer {raw_token}")
    CustomAuthMiddleware(lambda req: None).process_request(request)

    session.refresh_from_db()
    assert request.user is None
    assert session.is_active is False


def test_middleware_inactive_user(db):
    """Проверяет деактивацию сессии неактивного пользователя."""
    user = User.objects.create(
        last_name="Иванов",
        first_name="Иван",
        middle_name="",
        email="inactive@example.com",
        password_hash="hash",
        is_active=False,
    )
    raw_token = "inactive-token"
    session = UserSession.objects.create(
        user=user,
        session_token_hash=hash_session_token(raw_token),
        expires_at=timezone.now() + timezone.timedelta(days=1),
        is_active=True,
    )

    request = RequestFactory().get("/", HTTP_AUTHORIZATION=f"Bearer {raw_token}")
    CustomAuthMiddleware(lambda req: None).process_request(request)

    session.refresh_from_db()
    assert request.user is None
    assert session.is_active is False
