"""Кастомный middleware для определения пользователя по session token."""

from django.utils import timezone
from django.utils.deprecation import MiddlewareMixin

from core.auth_utils import hash_session_token
from core.models import UserSession


class CustomAuthMiddleware(MiddlewareMixin):
    """Определяет пользователя по Bearer-токену или cookie session_id."""

    def process_request(self, request):
        """Извлекает токен, находит сессию и устанавливает request.user."""
        request.user = None
        request.session_obj = None

        token = None
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.replace("Bearer ", "", 1).strip()

        if not token:
            token = request.COOKIES.get("session_id")

        if not token:
            return

        token_hash = hash_session_token(token)
        session = (
            UserSession.objects.select_related("user")
            .filter(session_token_hash=token_hash, is_active=True)
            .first()
        )

        if not session:
            return

        if session.is_expired or not session.user.is_active:
            session.is_active = False
            session.closed_at = timezone.now()
            session.save(update_fields=["is_active", "closed_at", "updated_at"])
            return

        request.user = session.user
        request.session_obj = session
