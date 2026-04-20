"""Тесты management-команды и моделей."""

from django.core.management import call_command
from django.utils import timezone

from core.models import Resource, Role, RolePermission, User, UserRole, UserSession


def test_seed_test_data_creates_entities(db):
    """Проверяет создание тестовых данных."""
    call_command("seed_test_data")

    assert Role.objects.filter(code="admin").exists()
    assert Resource.objects.filter(code="products").exists()
    assert User.objects.filter(email="admin@example.com").exists()
    assert UserRole.objects.exists()
    assert RolePermission.objects.exists()


def test_models_str_and_expired_property(db):
    """Проверяет строковые представления моделей и флаг просроченной сессии."""
    user = User.objects.create(
        last_name="Иванов",
        first_name="Иван",
        middle_name="Иванович",
        email="model@example.com",
        password_hash="hash",
    )
    role = Role.objects.create(code="tester", name="Тестер")
    resource = Resource.objects.create(code="resource", name="Ресурс")
    user_role = UserRole.objects.create(user=user, role=role)
    permission = RolePermission.objects.create(role=role, resource=resource)
    session = UserSession.objects.create(
        user=user,
        session_token_hash="abc",
        expires_at=timezone.now(),
        is_active=True,
    )

    assert str(user) == "model@example.com"
    assert str(role) == "tester"
    assert str(resource) == "resource"
    assert str(user_role) == "model@example.com -> tester"
    assert str(permission) == "tester -> resource"
    assert "model@example.com" in str(session)
    assert session.is_expired is True
