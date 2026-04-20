"""Конфигурация приложения core."""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Конфигурация основного приложения."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
