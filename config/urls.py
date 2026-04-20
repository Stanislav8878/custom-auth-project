"""Маршруты проекта."""

from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from core.views import (
    LoginView,
    LogoutView,
    OrderCreateView,
    OrderDeleteView,
    OrderListView,
    OrderUpdateView,
    PermissionListView,
    PermissionUpdateView,
    ProductListView,
    ProfileView,
    RegisterView,
    SoftDeleteAccountView,
)

urlpatterns = [
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("api/auth/register/", RegisterView.as_view(), name="register"),
    path("api/auth/login/", LoginView.as_view(), name="login"),
    path("api/auth/logout/", LogoutView.as_view(), name="logout"),
    path("api/profile/", ProfileView.as_view(), name="profile"),
    path(
        "api/profile/delete/",
        SoftDeleteAccountView.as_view(),
        name="profile-delete",
    ),
    path(
        "api/access-rules/",
        PermissionListView.as_view(),
        name="access-rules-list",
    ),
    path(
        "api/access-rules/<int:permission_id>/",
        PermissionUpdateView.as_view(),
        name="access-rules-update",
    ),
    path("api/mock/products/", ProductListView.as_view(), name="mock-products"),
    path("api/mock/orders/", OrderListView.as_view(), name="mock-orders"),
    path(
        "api/mock/orders/create/",
        OrderCreateView.as_view(),
        name="mock-order-create",
    ),
    path(
        "api/mock/orders/<int:order_id>/",
        OrderUpdateView.as_view(),
        name="mock-order-update",
    ),
    path(
        "api/mock/orders/<int:order_id>/delete/",
        OrderDeleteView.as_view(),
        name="mock-order-delete",
    ),
]
