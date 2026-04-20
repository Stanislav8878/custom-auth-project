"""Интеграционные тесты API."""

from core.auth_utils import hash_password
from core.models import Resource, Role, User, UserRole


def auth_header(token):
    """Возвращает заголовок авторизации."""
    return {"HTTP_AUTHORIZATION": f"Bearer {token}"}


def login_and_get_token(api_client, email, password):
    """Логинит пользователя и возвращает токен."""
    response = api_client.post(
        "/api/auth/login/",
        {"email": email, "password": password},
        format="json",
    )
    return response.data["token"]


def test_register_success(api_client, seeded_db):
    """Проверяет успешную регистрацию пользователя."""
    response = api_client.post(
        "/api/auth/register/",
        {
            "last_name": "Петров",
            "first_name": "Петр",
            "middle_name": "Петрович",
            "email": "petrov@example.com",
            "password": "StrongPass123!",
            "password_repeat": "StrongPass123!",
        },
        format="json",
    )
    assert response.status_code == 201


def test_register_validation_errors(api_client, seeded_db):
    """Проверяет ошибки валидации при регистрации."""
    response = api_client.post(
        "/api/auth/register/",
        {
            "last_name": "Петров",
            "first_name": "Петр",
            "middle_name": "",
            "email": "admin@example.com",
            "password": "12345678",
            "password_repeat": "87654321",
        },
        format="json",
    )
    assert response.status_code == 400


def test_register_duplicate_email(api_client, seeded_db):
    """Проверяет ошибку регистрации при уже существующем email."""
    response = api_client.post(
        "/api/auth/register/",
        {
            "last_name": "Петров",
            "first_name": "Петр",
            "middle_name": "Петрович",
            "email": "admin@example.com",
            "password": "StrongPass123!",
            "password_repeat": "StrongPass123!",
        },
        format="json",
    )
    assert response.status_code == 400


def test_login_success_and_profile(api_client, seeded_db):
    """Проверяет успешный login и получение профиля."""
    token = login_and_get_token(api_client, "admin@example.com", "Admin123!")
    response = api_client.get("/api/profile/", **auth_header(token))
    assert response.status_code == 200
    assert response.data["email"] == "admin@example.com"


def test_login_wrong_credentials(api_client, seeded_db):
    """Проверяет ошибку неверного пароля."""
    response = api_client.post(
        "/api/auth/login/",
        {"email": "admin@example.com", "password": "WrongPass"},
        format="json",
    )
    assert response.status_code == 401


def test_login_inactive_user(api_client, seeded_db):
    """Проверяет невозможность входа для мягко удаленного пользователя."""
    user = User.objects.get(email="user@example.com")
    user.is_active = False
    user.save()

    response = api_client.post(
        "/api/auth/login/",
        {"email": "user@example.com", "password": "User123!"},
        format="json",
    )
    assert response.status_code == 401


def test_logout(api_client, seeded_db):
    """Проверяет logout пользователя."""
    from core.models import UserSession

    token = login_and_get_token(api_client, "admin@example.com", "Admin123!")
    response = api_client.post(
        "/api/auth/logout/",
        {},
        format="json",
        **auth_header(token),
    )
    assert response.status_code == 200
    assert UserSession.objects.filter(is_active=True).count() == 0


def test_logout_without_auth(api_client, seeded_db):
    """Проверяет logout без токена."""
    response = api_client.post("/api/auth/logout/", {}, format="json")
    assert response.status_code == 401


def test_profile_update(api_client, seeded_db):
    """Проверяет обновление профиля."""
    token = login_and_get_token(api_client, "admin@example.com", "Admin123!")
    response = api_client.patch(
        "/api/profile/",
        {"first_name": "Новый"},
        format="json",
        **auth_header(token),
    )
    assert response.status_code == 200

    profile_response = api_client.get("/api/profile/", **auth_header(token))
    assert profile_response.data["first_name"] == "Новый"


def test_profile_without_auth(api_client, seeded_db):
    """Проверяет профиль без аутентификации."""
    response = api_client.get("/api/profile/")
    assert response.status_code == 401


def test_soft_delete_account(api_client, seeded_db):
    """Проверяет мягкое удаление аккаунта."""
    from core.models import UserSession

    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.delete("/api/profile/delete/", **auth_header(token))
    assert response.status_code == 200

    user = User.objects.get(email="user@example.com")
    assert user.is_active is False
    assert user.deleted_at is not None
    assert UserSession.objects.filter(user=user, is_active=True).count() == 0


def test_access_rules_admin(api_client, seeded_db):
    """Проверяет просмотр правил доступа администратором."""
    token = login_and_get_token(api_client, "admin@example.com", "Admin123!")
    response = api_client.get("/api/access-rules/", **auth_header(token))
    assert response.status_code == 200
    assert len(response.data) > 0


def test_access_rules_forbidden_for_regular_user(api_client, seeded_db):
    """Проверяет запрет на просмотр правил доступа обычным пользователем."""
    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.get("/api/access-rules/", **auth_header(token))
    assert response.status_code == 403


def test_access_rules_unauthorized(api_client, seeded_db):
    """Проверяет 401 для правил доступа без токена."""
    response = api_client.get("/api/access-rules/")
    assert response.status_code == 401


def test_access_rule_update_success(api_client, seeded_db):
    """Проверяет изменение правила доступа администратором."""
    from core.models import RolePermission

    token = login_and_get_token(api_client, "admin@example.com", "Admin123!")
    permission = RolePermission.objects.first()

    response = api_client.patch(
        f"/api/access-rules/{permission.id}/",
        {"create_permission": False},
        format="json",
        **auth_header(token),
    )
    assert response.status_code == 200


def test_access_rule_update_not_found(api_client, seeded_db):
    """Проверяет 404 при изменении несуществующего правила."""
    token = login_and_get_token(api_client, "admin@example.com", "Admin123!")
    response = api_client.patch(
        "/api/access-rules/999999/",
        {"create_permission": False},
        format="json",
        **auth_header(token),
    )
    assert response.status_code == 404


def test_products_success(api_client, seeded_db):
    """Проверяет получение товаров."""
    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.get("/api/mock/products/", **auth_header(token))
    assert response.status_code == 200
    assert len(response.data) == 3


def test_products_unauthorized(api_client, seeded_db):
    """Проверяет 401 для товаров без токена."""
    response = api_client.get("/api/mock/products/")
    assert response.status_code == 401


def test_orders_list_returns_only_owned_for_regular_user(api_client, seeded_db):
    """Проверяет, что обычный пользователь видит только свои заказы."""
    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.get("/api/mock/orders/", **auth_header(token))
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["id"] == 1


def test_orders_list_forbidden_without_order_permissions(api_client, db):
    """Проверяет 403 для пользователя без прав на чтение заказов."""
    role = Role.objects.create(code="limited", name="Limited")
    Resource.objects.get_or_create(code="orders", defaults={"name": "Orders"})
    user = User.objects.create(
        last_name="Безправов",
        first_name="Петр",
        middle_name="",
        email="limited@example.com",
        password_hash=hash_password("Limited123!"),
        is_active=True,
    )
    UserRole.objects.create(user=user, role=role)

    token = login_and_get_token(api_client, "limited@example.com", "Limited123!")
    response = api_client.get("/api/mock/orders/", **auth_header(token))

    assert response.status_code == 403


def test_order_create(api_client, seeded_db):
    """Проверяет создание заказа."""
    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.post(
        "/api/mock/orders/create/",
        {},
        format="json",
        **auth_header(token),
    )
    assert response.status_code == 200


def test_order_update_success(api_client, seeded_db):
    """Проверяет изменение своего заказа."""
    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.patch(
        "/api/mock/orders/1/",
        {},
        format="json",
        **auth_header(token),
    )
    assert response.status_code == 200


def test_order_update_forbidden(api_client, seeded_db):
    """Проверяет 403 при обновлении чужого заказа."""
    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.patch(
        "/api/mock/orders/2/",
        {},
        format="json",
        **auth_header(token),
    )
    assert response.status_code == 403


def test_order_update_not_found(api_client, seeded_db):
    """Проверяет 404 при обновлении несуществующего заказа."""
    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.patch(
        "/api/mock/orders/999/",
        {},
        format="json",
        **auth_header(token),
    )
    assert response.status_code == 404


def test_order_delete_success(api_client, seeded_db):
    """Проверяет удаление своего заказа."""
    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.delete(
        "/api/mock/orders/1/delete/",
        **auth_header(token),
    )
    assert response.status_code == 200


def test_order_delete_not_found(api_client, seeded_db):
    """Проверяет 404 при удалении несуществующего заказа."""
    token = login_and_get_token(api_client, "user@example.com", "User123!")
    response = api_client.delete(
        "/api/mock/orders/999/delete/",
        **auth_header(token),
    )
    assert response.status_code == 404


def test_swagger_and_schema_available(api_client, seeded_db):
    """Проверяет доступность OpenAPI schema и Swagger UI."""
    schema_response = api_client.get("/api/schema/")
    docs_response = api_client.get("/api/docs/")

    assert schema_response.status_code == 200
    assert docs_response.status_code == 200
