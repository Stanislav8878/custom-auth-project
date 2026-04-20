"""Тесты сервисного слоя."""

from django.test import RequestFactory

from core.auth_utils import hash_password
from core.models import Resource, Role, RolePermission, User, UserSession, UserRole
from core.services import (
    close_all_user_sessions,
    close_session,
    create_user_session,
    has_access,
)


def test_create_and_close_session(db):
    """Проверяет создание и закрытие сессии."""
    user = User.objects.create(
        last_name="Иванов",
        first_name="Иван",
        middle_name="",
        email="service@example.com",
        password_hash="hash",
    )
    request = RequestFactory().get("/", HTTP_USER_AGENT="pytest")
    request.META["REMOTE_ADDR"] = "127.0.0.1"

    session, raw_token = create_user_session(user, request)

    assert session.user == user
    assert session.is_active is True
    assert raw_token

    close_session(session)
    session.refresh_from_db()
    assert session.is_active is False
    assert session.closed_at is not None


def test_close_session_with_none():
    """Проверяет, что закрытие пустой сессии не падает."""
    close_session(None)


def test_close_all_user_sessions(db):
    """Проверяет закрытие всех сессий пользователя."""
    user = User.objects.create(
        last_name="Иванов",
        first_name="Иван",
        middle_name="",
        email="allsessions@example.com",
        password_hash="hash",
    )
    UserSession.objects.create(
        user=user,
        session_token_hash="one",
        expires_at="2099-01-01T00:00:00Z",
    )
    UserSession.objects.create(
        user=user,
        session_token_hash="two",
        expires_at="2099-01-01T00:00:00Z",
    )

    close_all_user_sessions(user)
    assert UserSession.objects.filter(user=user, is_active=True).count() == 0


def test_close_all_sessions_when_none_exist(db):
    """Проверяет закрытие сессий, когда их нет."""
    user = User.objects.create(
        last_name="Тест",
        first_name="НетСессий",
        middle_name="",
        email="nosession@example.com",
        password_hash=hash_password("Test123!"),
        is_active=True,
    )

    close_all_user_sessions(user)

    assert True


def test_has_access_branches(db):
    """Проверяет основные ветви проверки прав доступа."""
    user = User.objects.create(
        last_name="Иванов",
        first_name="Иван",
        middle_name="",
        email="access@example.com",
        password_hash="hash",
    )
    role = Role.objects.create(code="role1", name="Role 1")
    UserRole.objects.create(user=user, role=role)

    resource = Resource.objects.create(code="orders", name="Orders")
    RolePermission.objects.create(
        role=role,
        resource=resource,
        read_permission=True,
        create_permission=True,
        update_permission=True,
        delete_permission=True,
    )

    assert has_access(None, "orders", "read") is False
    assert has_access(user, "orders", "create") is True
    assert has_access(user, "orders", "read", owner_id=user.id) is True
    assert has_access(user, "orders", "update", owner_id="other") is False
    assert has_access(user, "orders", "delete", owner_id="other") is False

    RolePermission.objects.filter(role=role, resource=resource).update(
        read_all_permission=True,
        update_all_permission=True,
        delete_all_permission=True,
    )

    assert has_access(user, "orders", "read", owner_id="other") is True
    assert has_access(user, "orders", "update", owner_id="other") is True
    assert has_access(user, "orders", "delete", owner_id="other") is True
