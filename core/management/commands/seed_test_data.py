"""Команда заполнения базы тестовыми ролями, ресурсами, правами и пользователями."""

from django.core.management.base import BaseCommand

from core.auth_utils import hash_password
from core.models import Resource, Role, RolePermission, User, UserRole


class Command(BaseCommand):
    """Команда заполнения тестовыми данными."""

    help = "Создает тестовые роли, ресурсы, правила доступа и пользователей"

    def handle(self, *args, **kwargs):
        """Создает базовые сущности для демонстрации работы приложения."""
        roles = {
            "admin": "Администратор",
            "manager": "Менеджер",
            "user": "Пользователь",
            "guest": "Гость",
        }

        for code, name in roles.items():
            Role.objects.get_or_create(code=code, defaults={"name": name})

        resources = {
            "users": "Пользователи",
            "products": "Товары",
            "orders": "Заказы",
            "stores": "Магазины",
            "access_rules": "Правила доступа",
        }

        for code, name in resources.items():
            Resource.objects.get_or_create(code=code, defaults={"name": name})

        admin_role = Role.objects.get(code="admin")
        manager_role = Role.objects.get(code="manager")
        user_role = Role.objects.get(code="user")
        guest_role = Role.objects.get(code="guest")

        for resource in Resource.objects.all():
            RolePermission.objects.get_or_create(
                role=admin_role,
                resource=resource,
                defaults={
                    "read_permission": True,
                    "read_all_permission": True,
                    "create_permission": True,
                    "update_permission": True,
                    "update_all_permission": True,
                    "delete_permission": True,
                    "delete_all_permission": True,
                },
            )

        RolePermission.objects.get_or_create(
            role=manager_role,
            resource=Resource.objects.get(code="products"),
            defaults={
                "read_permission": True,
                "read_all_permission": True,
                "create_permission": True,
                "update_permission": True,
                "update_all_permission": True,
            },
        )
        RolePermission.objects.get_or_create(
            role=manager_role,
            resource=Resource.objects.get(code="orders"),
            defaults={
                "read_permission": True,
                "read_all_permission": True,
                "update_permission": True,
                "update_all_permission": True,
            },
        )

        RolePermission.objects.get_or_create(
            role=user_role,
            resource=Resource.objects.get(code="users"),
            defaults={
                "read_permission": True,
                "update_permission": True,
                "delete_permission": True,
            },
        )
        RolePermission.objects.get_or_create(
            role=user_role,
            resource=Resource.objects.get(code="orders"),
            defaults={
                "read_permission": True,
                "create_permission": True,
                "update_permission": True,
                "delete_permission": True,
            },
        )
        RolePermission.objects.get_or_create(
            role=user_role,
            resource=Resource.objects.get(code="products"),
            defaults={
                "read_permission": True,
                "read_all_permission": True,
            },
        )
        RolePermission.objects.get_or_create(
            role=user_role,
            resource=Resource.objects.get(code="stores"),
            defaults={
                "read_permission": True,
                "read_all_permission": True,
            },
        )

        RolePermission.objects.get_or_create(
            role=guest_role,
            resource=Resource.objects.get(code="products"),
            defaults={
                "read_permission": True,
                "read_all_permission": True,
            },
        )
        RolePermission.objects.get_or_create(
            role=guest_role,
            resource=Resource.objects.get(code="stores"),
            defaults={
                "read_permission": True,
                "read_all_permission": True,
            },
        )

        admin_user, _ = User.objects.get_or_create(
            email="admin@example.com",
            defaults={
                "last_name": "Админов",
                "first_name": "Главный",
                "middle_name": "",
                "password_hash": hash_password("Admin123!"),
                "is_active": True,
                "is_staff": True,
            },
        )
        UserRole.objects.get_or_create(user=admin_user, role=admin_role)

        regular_user, _ = User.objects.get_or_create(
            email="user@example.com",
            defaults={
                "last_name": "Иванов",
                "first_name": "Иван",
                "middle_name": "Иванович",
                "password_hash": hash_password("User123!"),
                "is_active": True,
                "is_staff": False,
            },
        )
        UserRole.objects.get_or_create(user=regular_user, role=user_role)

        self.stdout.write(self.style.SUCCESS("Тестовые данные успешно созданы."))
