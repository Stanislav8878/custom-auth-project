"""API-представления системы аутентификации и авторизации."""

from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auth_utils import hash_password, verify_password
from core.models import Role, RolePermission, User, UserRole
from core.permissions import require_access, require_auth
from core.serializers import (
    EmptySerializer,
    LoginResponseSerializer,
    LoginSerializer,
    MessageSerializer,
    OrderSerializer,
    ProductSerializer,
    ProfileSerializer,
    RegisterSerializer,
    RolePermissionSerializer,
    RolePermissionUpdateSerializer,
    UpdateProfileSerializer,
)
from core.services import (
    close_all_user_sessions,
    close_session,
    create_user_session,
    has_access,
)


def build_mock_orders(user_id):
    """Возвращает список mock-заказов, включая один заказ пользователя и один чужой."""
    return [
        {"id": 1, "title": "Заказ №1", "owner_id": str(user_id)},
        {
            "id": 2,
            "title": "Заказ №2",
            "owner_id": "00000000-0000-0000-0000-000000000999",
        },
    ]


MOCK_PRODUCTS = [
    {"id": 1, "title": "Смартфон"},
    {"id": 2, "title": "Ноутбук"},
    {"id": 3, "title": "Наушники"},
]


class RegisterView(APIView):
    """Регистрация пользователя."""

    authentication_classes = []
    permission_classes = []

    @extend_schema(
        request=RegisterSerializer,
        responses={
            201: MessageSerializer,
            400: OpenApiResponse(description="Ошибка валидации"),
        },
        tags=["Auth"],
    )
    def post(self, request):
        """Создает нового пользователя и назначает роль user."""
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.create(
            last_name=data["last_name"],
            first_name=data["first_name"],
            middle_name=data.get("middle_name", ""),
            email=data["email"],
            password_hash=hash_password(data["password"]),
            is_active=True,
        )

        default_role = Role.objects.get(code="user")
        UserRole.objects.create(user=user, role=default_role)

        return Response(
            {"message": "Пользователь успешно зарегистрирован."},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Вход пользователя в систему."""

    authentication_classes = []
    permission_classes = []

    @extend_schema(
        request=LoginSerializer,
        responses={
            200: LoginResponseSerializer,
            401: OpenApiResponse(description="Неверный email или пароль"),
        },
        tags=["Auth"],
    )
    def post(self, request):
        """Проверяет логин и пароль, создает сессию и возвращает токен."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.filter(email=data["email"]).first()
        if not user or not user.is_active:
            return Response(
                {"detail": "Неверный email или пароль."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not verify_password(data["password"], user.password_hash):
            return Response(
                {"detail": "Неверный email или пароль."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        session, raw_token = create_user_session(user, request)

        response = Response(
            {
                "message": "Вход выполнен успешно.",
                "token": raw_token,
                "expires_at": session.expires_at,
            },
            status=status.HTTP_200_OK,
        )
        response.set_cookie(
            key="session_id",
            value=raw_token,
            httponly=True,
            samesite="Lax",
            secure=False,
            expires=session.expires_at,
        )
        return response


class LogoutView(APIView):
    """Выход пользователя из системы."""

    @extend_schema(
        request=None,
        responses={
            200: MessageSerializer,
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
        },
        tags=["Auth"],
    )
    def post(self, request):
        """Завершает текущую пользовательскую сессию."""
        require_auth(request)
        close_session(request.session_obj)

        response = Response(
            {"message": "Выход выполнен успешно."},
            status=status.HTTP_200_OK,
        )
        response.delete_cookie("session_id")
        return response


class ProfileView(APIView):
    """Просмотр и обновление профиля текущего пользователя."""

    @extend_schema(
        responses={
            200: ProfileSerializer,
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
        },
        tags=["Profile"],
    )
    def get(self, request):
        """Возвращает данные текущего пользователя."""
        require_auth(request)
        user = request.user
        return Response(
            {
                "id": user.id,
                "last_name": user.last_name,
                "first_name": user.first_name,
                "middle_name": user.middle_name,
                "email": user.email,
                "is_active": user.is_active,
            }
        )

    @extend_schema(
        request=UpdateProfileSerializer,
        responses={
            200: MessageSerializer,
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
        },
        tags=["Profile"],
    )
    def patch(self, request):
        """Обновляет профиль пользователя."""
        require_auth(request)

        serializer = UpdateProfileSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        user = request.user
        for field, value in serializer.validated_data.items():
            setattr(user, field, value)
        user.save()

        return Response({"message": "Профиль успешно обновлен."})


class SoftDeleteAccountView(APIView):
    """Мягкое удаление аккаунта."""

    @extend_schema(
        responses={
            200: MessageSerializer,
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
        },
        tags=["Profile"],
    )
    def delete(self, request):
        """Деактивирует аккаунт и закрывает все сессии."""
        require_auth(request)

        user = request.user
        user.is_active = False
        user.deleted_at = timezone.now()
        user.save(update_fields=["is_active", "deleted_at", "updated_at"])

        close_all_user_sessions(user)

        response = Response(
            {"message": "Аккаунт мягко удален. Повторный вход невозможен."},
            status=status.HTTP_200_OK,
        )
        response.delete_cookie("session_id")
        return response


class PermissionListView(APIView):
    """Просмотр правил доступа администратором."""

    @extend_schema(
        responses={
            200: RolePermissionSerializer(many=True),
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
            403: OpenApiResponse(description="Недостаточно прав"),
        },
        tags=["Access Rules"],
    )
    def get(self, request):
        """Возвращает список всех правил доступа."""
        require_access(request, "access_rules", "read")
        permissions = RolePermission.objects.select_related("role", "resource").all()
        serializer = RolePermissionSerializer(permissions, many=True)
        return Response(serializer.data)


class PermissionUpdateView(APIView):
    """Изменение правил доступа администратором."""

    @extend_schema(
        request=RolePermissionUpdateSerializer,
        responses={
            200: MessageSerializer,
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
            403: OpenApiResponse(description="Недостаточно прав"),
            404: OpenApiResponse(description="Правило доступа не найдено"),
        },
        tags=["Access Rules"],
    )
    def patch(self, request, permission_id):
        """Частично обновляет правило доступа."""
        require_access(request, "access_rules", "update")

        permission = RolePermission.objects.filter(id=permission_id).first()
        if not permission:
            return Response(
                {"detail": "Правило доступа не найдено."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RolePermissionUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        for key, value in serializer.validated_data.items():
            setattr(permission, key, value)

        permission.save()
        return Response({"message": "Правило доступа успешно обновлено."})


class ProductListView(APIView):
    """Mock endpoint списка товаров."""

    @extend_schema(
        responses={
            200: ProductSerializer(many=True),
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
            403: OpenApiResponse(description="Недостаточно прав"),
        },
        tags=["Mock Resources"],
    )
    def get(self, request):
        """Возвращает список товаров при наличии прав."""
        require_access(request, "products", "read")
        return Response(MOCK_PRODUCTS)


class OrderListView(APIView):
    """Mock endpoint списка заказов."""

    @extend_schema(
        responses={
            200: OrderSerializer(many=True),
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
            403: OpenApiResponse(description="Недостаточно прав"),
        },
        tags=["Mock Resources"],
    )
    def get(self, request):
        """Возвращает заказы, доступные текущему пользователю."""
        require_auth(request)

        can_read_own = has_access(
            request.user,
            "orders",
            "read",
            owner_id=request.user.id,
        )
        can_read_all = has_access(
            request.user,
            "orders",
            "read",
            owner_id="other-user-id",
        )

        if not can_read_own and not can_read_all:
            return Response(
                {"detail": "Недостаточно прав для выполнения действия."},
                status=status.HTTP_403_FORBIDDEN,
            )

        orders = build_mock_orders(request.user.id)

        visible_orders = []
        for order in orders:
            if has_access(
                request.user,
                "orders",
                "read",
                owner_id=order["owner_id"],
            ):
                visible_orders.append(order)

        return Response(visible_orders)


class OrderCreateView(APIView):
    """Mock endpoint создания заказа."""

    @extend_schema(
        request=EmptySerializer,
        responses={
            200: MessageSerializer,
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
            403: OpenApiResponse(description="Недостаточно прав"),
        },
        tags=["Mock Resources"],
    )
    def post(self, request):
        """Имитирует создание заказа."""
        require_access(request, "orders", "create")
        return Response({"message": "Mock-заказ успешно создан."})


class OrderUpdateView(APIView):
    """Mock endpoint обновления заказа."""

    @extend_schema(
        request=EmptySerializer,
        responses={
            200: MessageSerializer,
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
            403: OpenApiResponse(description="Недостаточно прав"),
            404: OpenApiResponse(description="Заказ не найден"),
        },
        tags=["Mock Resources"],
    )
    def patch(self, request, order_id):
        """Имитирует обновление заказа."""
        orders = build_mock_orders(request.user.id) if request.user else []
        order = next((item for item in orders if item["id"] == order_id), None)
        if not order:
            return Response(
                {"detail": "Заказ не найден."},
                status=status.HTTP_404_NOT_FOUND,
            )

        require_access(request, "orders", "update", owner_id=order["owner_id"])
        return Response({"message": f"Mock-заказ {order_id} успешно обновлен."})


class OrderDeleteView(APIView):
    """Mock endpoint удаления заказа."""

    @extend_schema(
        request=None,
        responses={
            200: MessageSerializer,
            401: OpenApiResponse(description="Пользователь не аутентифицирован"),
            403: OpenApiResponse(description="Недостаточно прав"),
            404: OpenApiResponse(description="Заказ не найден"),
        },
        tags=["Mock Resources"],
    )
    def delete(self, request, order_id):
        """Имитирует удаление заказа."""
        orders = build_mock_orders(request.user.id) if request.user else []
        order = next((item for item in orders if item["id"] == order_id), None)
        if not order:
            return Response(
                {"detail": "Заказ не найден."},
                status=status.HTTP_404_NOT_FOUND,
            )

        require_access(request, "orders", "delete", owner_id=order["owner_id"])
        return Response({"message": f"Mock-заказ {order_id} успешно удален."})
