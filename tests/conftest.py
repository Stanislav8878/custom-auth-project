"""Общие фикстуры pytest."""

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    """Возвращает DRF APIClient."""
    return APIClient()


@pytest.fixture
def seeded_db(db):
    """Заполняет БД тестовыми данными."""
    call_command("seed_test_data")
    return True
