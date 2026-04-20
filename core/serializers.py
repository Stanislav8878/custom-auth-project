"""Сериализаторы API."""

from rest_framework import serializers

from core.models import RolePermission, User


class RegisterSerializer(serializers.Serializer):
    """Сериализатор регистрации пользователя."""

    last_name = serializers.CharField(max_length=128)
    first_name = serializers.CharField(max_length=128)
    middle_name = serializers.CharField(
        max_length=128,
        required=False,
        allow_blank=True,
    )
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    password_repeat = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        """Проверяет совпадение паролей и уникальность email."""
        if attrs["password"] != attrs["password_repeat"]:
            raise serializers.ValidationError("Пароли не совпадают.")

        if User.objects.filter(email=attrs["email"]).exists():
            raise serializers.ValidationError(
                "Пользователь с таким email уже существует."
            )

        return attrs


class LoginSerializer(serializers.Serializer):
    """Сериализатор входа в систему."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class UpdateProfileSerializer(serializers.Serializer):
    """Сериализатор обновления профиля."""

    last_name = serializers.CharField(max_length=128, required=False)
    first_name = serializers.CharField(max_length=128, required=False)
    middle_name = serializers.CharField(
        max_length=128,
        required=False,
        allow_blank=True,
    )


class RolePermissionSerializer(serializers.ModelSerializer):
    """Сериализатор правил доступа."""

    role = serializers.CharField(source="role.code", read_only=True)
    resource = serializers.CharField(source="resource.code", read_only=True)

    class Meta:
        model = RolePermission
        fields = [
            "id",
            "role",
            "resource",
            "read_permission",
            "read_all_permission",
            "create_permission",
            "update_permission",
            "update_all_permission",
            "delete_permission",
            "delete_all_permission",
        ]


class RolePermissionUpdateSerializer(serializers.Serializer):
    """Сериализатор частичного изменения правил доступа."""

    read_permission = serializers.BooleanField(required=False)
    read_all_permission = serializers.BooleanField(required=False)
    create_permission = serializers.BooleanField(required=False)
    update_permission = serializers.BooleanField(required=False)
    update_all_permission = serializers.BooleanField(required=False)
    delete_permission = serializers.BooleanField(required=False)
    delete_all_permission = serializers.BooleanField(required=False)


class ProductSerializer(serializers.Serializer):
    """Сериализатор mock-товара."""

    id = serializers.IntegerField()
    title = serializers.CharField()


class OrderSerializer(serializers.Serializer):
    """Сериализатор mock-заказа."""

    id = serializers.IntegerField()
    title = serializers.CharField()
    owner_id = serializers.CharField()


class LoginResponseSerializer(serializers.Serializer):
    """Сериализатор ответа login."""

    message = serializers.CharField()
    token = serializers.CharField()
    expires_at = serializers.DateTimeField()


class MessageSerializer(serializers.Serializer):
    """Сериализатор универсального ответа с сообщением."""

    message = serializers.CharField()


class ProfileSerializer(serializers.Serializer):
    """Сериализатор профиля пользователя."""

    id = serializers.UUIDField()
    last_name = serializers.CharField()
    first_name = serializers.CharField()
    middle_name = serializers.CharField()
    email = serializers.EmailField()
    is_active = serializers.BooleanField()


class EmptySerializer(serializers.Serializer):
    """Пустой сериализатор для endpoint'ов без тела запроса."""

    pass
