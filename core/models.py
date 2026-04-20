"""Модели базы данных собственной системы аутентификации и авторизации."""

import uuid

from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Абстрактная модель с полями даты создания и обновления."""

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        abstract = True


class User(TimeStampedModel):
    """Пользователь системы."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    last_name = models.CharField(max_length=128, verbose_name="Фамилия")
    first_name = models.CharField(max_length=128, verbose_name="Имя")
    middle_name = models.CharField(
        max_length=128,
        blank=True,
        default="",
        verbose_name="Отчество",
    )
    email = models.EmailField(unique=True, verbose_name="Email")
    password_hash = models.CharField(max_length=255, verbose_name="Хеш пароля")
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    is_staff = models.BooleanField(default=False, verbose_name="Сотрудник")
    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Дата мягкого удаления",
    )

    class Meta:
        db_table = "users"
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        """Возвращает email пользователя."""
        return self.email


class Role(TimeStampedModel):
    """Роль пользователя в системе доступа."""

    code = models.CharField(max_length=64, unique=True, verbose_name="Код роли")
    name = models.CharField(max_length=128, verbose_name="Название роли")
    description = models.TextField(blank=True, default="", verbose_name="Описание")

    class Meta:
        db_table = "roles"
        verbose_name = "Роль"
        verbose_name_plural = "Роли"

    def __str__(self):
        """Возвращает код роли."""
        return self.code


class UserRole(TimeStampedModel):
    """Связь пользователя и роли."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="user_roles",
        verbose_name="Пользователь",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="role_users",
        verbose_name="Роль",
    )

    class Meta:
        db_table = "user_roles"
        unique_together = ("user", "role")
        verbose_name = "Роль пользователя"
        verbose_name_plural = "Роли пользователей"

    def __str__(self):
        """Возвращает строковое представление связи пользователя и роли."""
        return f"{self.user.email} -> {self.role.code}"


class Resource(TimeStampedModel):
    """Ресурс бизнес-приложения."""

    code = models.CharField(max_length=64, unique=True, verbose_name="Код ресурса")
    name = models.CharField(max_length=128, verbose_name="Название ресурса")
    description = models.TextField(blank=True, default="", verbose_name="Описание")

    class Meta:
        db_table = "resources"
        verbose_name = "Ресурс"
        verbose_name_plural = "Ресурсы"

    def __str__(self):
        """Возвращает код ресурса."""
        return self.code


class RolePermission(TimeStampedModel):
    """Набор прав роли на конкретный ресурс."""

    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="permissions",
        verbose_name="Роль",
    )
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name="role_permissions",
        verbose_name="Ресурс",
    )

    read_permission = models.BooleanField(default=False, verbose_name="Чтение своих")
    read_all_permission = models.BooleanField(default=False, verbose_name="Чтение всех")
    create_permission = models.BooleanField(default=False, verbose_name="Создание")
    update_permission = models.BooleanField(
        default=False,
        verbose_name="Изменение своих",
    )
    update_all_permission = models.BooleanField(
        default=False,
        verbose_name="Изменение всех",
    )
    delete_permission = models.BooleanField(
        default=False,
        verbose_name="Удаление своих",
    )
    delete_all_permission = models.BooleanField(
        default=False,
        verbose_name="Удаление всех",
    )

    class Meta:
        db_table = "role_permissions"
        unique_together = ("role", "resource")
        verbose_name = "Правило доступа"
        verbose_name_plural = "Правила доступа"

    def __str__(self):
        """Возвращает строковое представление правила доступа."""
        return f"{self.role.code} -> {self.resource.code}"


class UserSession(TimeStampedModel):
    """Пользовательская серверная сессия."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sessions",
        verbose_name="Пользователь",
    )
    session_token_hash = models.CharField(
        max_length=255,
        unique=True,
        verbose_name="Хеш токена сессии",
    )
    user_agent = models.CharField(
        max_length=512,
        blank=True,
        default="",
        verbose_name="User-Agent",
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="IP-адрес",
    )
    expires_at = models.DateTimeField(verbose_name="Дата окончания")
    is_active = models.BooleanField(default=True, verbose_name="Активна")
    closed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Дата закрытия",
    )

    class Meta:
        db_table = "user_sessions"
        verbose_name = "Сессия пользователя"
        verbose_name_plural = "Сессии пользователей"

    @property
    def is_expired(self):
        """Проверяет, истекла ли сессия."""
        return timezone.now() >= self.expires_at

    def __str__(self):
        """Возвращает строковое представление сессии."""
        return f"{self.user.email} / {self.id}"
