"""Проверки аутентификации и авторизации."""

from rest_framework.exceptions import APIException, PermissionDenied

from core.services import has_access


class UnauthorizedException(APIException):
    """Исключение для ответа 401 Unauthorized."""

    status_code = 401
    default_detail = "Пользователь не аутентифицирован."
    default_code = "unauthorized"


def require_auth(request):
    """Проверяет, что пользователь определен."""
    if not request.user:
        raise UnauthorizedException()


def require_access(request, resource_code: str, action: str, owner_id=None):
    """Проверяет право пользователя на доступ к ресурсу."""
    require_auth(request)
    if not has_access(request.user, resource_code, action, owner_id=owner_id):
        raise PermissionDenied("Недостаточно прав для выполнения действия.")
