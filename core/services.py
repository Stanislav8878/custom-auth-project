"""Сервисные функции для сессий и проверки прав доступа."""

from django.utils import timezone

from core.auth_utils import (
    generate_session_token,
    get_session_expiry,
    hash_session_token,
)
from core.models import RolePermission, UserSession

ACTION_TO_FIELDS = {
    "read": ("read_permission", "read_all_permission"),
    "create": ("create_permission", None),
    "update": ("update_permission", "update_all_permission"),
    "delete": ("delete_permission", "delete_all_permission"),
}


def create_user_session(user, request):
    """Создает новую сессию пользователя и возвращает объект сессии и сырой токен."""
    raw_token = generate_session_token()
    token_hash = hash_session_token(raw_token)

    session = UserSession.objects.create(
        user=user,
        session_token_hash=token_hash,
        user_agent=request.META.get("HTTP_USER_AGENT", ""),
        ip_address=request.META.get("REMOTE_ADDR"),
        expires_at=get_session_expiry(),
        is_active=True,
    )
    return session, raw_token


def close_session(session):
    """Закрывает одну пользовательскую сессию."""
    if not session:
        return

    session.is_active = False
    session.closed_at = timezone.now()
    session.save(update_fields=["is_active", "closed_at", "updated_at"])


def close_all_user_sessions(user):
    """Закрывает все активные сессии пользователя."""
    UserSession.objects.filter(user=user, is_active=True).update(
        is_active=False,
        closed_at=timezone.now(),
    )


def has_access(user, resource_code: str, action: str, owner_id=None) -> bool:
    """Проверяет, есть ли у пользователя право выполнить действие над ресурсом."""
    if not user or not user.is_active:
        return False

    own_field, all_field = ACTION_TO_FIELDS[action]

    permissions = RolePermission.objects.filter(
        role__role_users__user=user,
        resource__code=resource_code,
    ).distinct()

    if action == "create":
        return permissions.filter(**{own_field: True}).exists()

    if all_field and permissions.filter(**{all_field: True}).exists():
        return True

    if owner_id is not None and str(owner_id) == str(user.id):
        return permissions.filter(**{own_field: True}).exists()

    return False
