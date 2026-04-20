# Собственная система аутентификации и авторизации на Django

## Описание проекта
Проект реализует backend-приложение с **собственной системой аутентификации и авторизации**.

Решение **не основано полностью** на стандартном Django Auth и использует собственные сущности и таблицы:
- `users`
- `user_sessions`
- `roles`
- `user_roles`
- `resources`
- `role_permissions`

Стек:
- Python 3.13
- Django 5
- Django REST Framework
- PostgreSQL
- Docker
- drf-spectacular (Swagger UI)
- pytest + coverage
- black / isort / flake8

---

## Основная идея

### Аутентификация
Аутентификация отвечает на вопрос:

**Кто пользователь?**

В проекте она реализована через:
- собственную таблицу пользователей `users`
- собственную таблицу сессий `user_sessions`
- `bcrypt` для хеширования паролей
- кастомный `middleware`, который извлекает пользователя из session token

### Авторизация
Авторизация отвечает на вопрос:

**Что пользователю разрешено делать?**

В проекте она реализована через RBAC-модель:
- `roles`
- `user_roles`
- `resources`
- `role_permissions`

---

## Схема БД

### 1. users
Таблица пользователей.

Поля:
- `id`
- `last_name`
- `first_name`
- `middle_name`
- `email`
- `password_hash`
- `is_active`
- `is_staff`
- `deleted_at`
- `created_at`
- `updated_at`

### 2. user_sessions
Таблица серверных пользовательских сессий.

Поля:
- `id`
- `user_id`
- `session_token_hash`
- `user_agent`
- `ip_address`
- `expires_at`
- `is_active`
- `closed_at`
- `created_at`
- `updated_at`

### 3. roles
Роли пользователей в системе.

Поля:
- `id`
- `code`
- `name`
- `description`
- `created_at`
- `updated_at`

### 4. user_roles
Связующая таблица пользователь → роль.

Поля:
- `id`
- `user_id`
- `role_id`
- `created_at`
- `updated_at`

### 5. resources
Ресурсы приложения, к которым применяется доступ.

Поля:
- `id`
- `code`
- `name`
- `description`
- `created_at`
- `updated_at`

### 6. role_permissions
Права роли на ресурс.

Поля:
- `id`
- `role_id`
- `resource_id`
- `read_permission`
- `read_all_permission`
- `create_permission`
- `update_permission`
- `update_all_permission`
- `delete_permission`
- `delete_all_permission`
- `created_at`
- `updated_at`

---

## Логика разграничения прав

### Общий принцип
Пользователь получает доступ к ресурсам **не напрямую**, а через свои роли.

Каждая роль имеет набор правил для каждого ресурса.

### Смысл полей прав
- `read_permission` — можно читать **свои** объекты
- `read_all_permission` — можно читать **все** объекты
- `create_permission` — можно создавать
- `update_permission` — можно изменять **свои** объекты
- `update_all_permission` — можно изменять **все** объекты
- `delete_permission` — можно удалять **свои** объекты
- `delete_all_permission` — можно удалять **все** объекты

---

## Реализованные роли

В тестовых данных создаются роли:
- `admin`
- `manager`
- `user`
- `guest`

### Пример логики ролей

#### admin
Имеет все права на все ресурсы.

#### manager
Может работать с товарами и заказами шире, чем обычный пользователь.

#### user
Может:
- просматривать и изменять свой профиль
- удалять свой аккаунт
- видеть товары
- работать только со своими заказами

#### guest
Имеет минимальные права только на публичные ресурсы.

---

## Реализованная аутентификация

### Регистрация
Endpoint:
- `POST /api/auth/register/`

Пользователь передаёт:
- фамилию
- имя
- отчество
- email
- пароль
- подтверждение пароля

После регистрации:
- создаётся запись в `users`
- пароль сохраняется как bcrypt-хеш
- пользователю назначается роль `user`

### Login
Endpoint:
- `POST /api/auth/login/`

Пользователь передаёт:
- email
- пароль

После успешного login:
- создаётся запись в `user_sessions`
- генерируется session token
- в БД сохраняется **хеш токена**
- клиент получает token
- дополнительно ставится cookie `session_id`

### Logout
Endpoint:
- `POST /api/auth/logout/`

При logout:
- текущая сессия завершается
- `is_active=False`
- выставляется `closed_at`

### Soft delete
Endpoint:
- `DELETE /api/profile/delete/`

При мягком удалении:
- `users.is_active = False`
- записывается `deleted_at`
- все активные сессии пользователя закрываются
- повторный вход невозможен

### Идентификация пользователя после login
Для каждого следующего запроса:
- middleware ищет токен в:
  - `Authorization: Bearer <token>`
  - или cookie `session_id`
- находит активную сессию
- определяет пользователя
- записывает его в `request.user`

---

## Реализованная авторизация

### Основные правила ответа
- если пользователь **не определён** → `401 Unauthorized`
- если пользователь определён, но прав **недостаточно** → `403 Forbidden`

### Административный API для правил доступа
Реализованы endpoint'ы:
- `GET /api/access-rules/`
- `PATCH /api/access-rules/{id}/`

Их может вызывать только пользователь с правами администратора.

---

## Mock-ресурсы бизнес-приложения


- `GET /api/mock/products/`
- `GET /api/mock/orders/`
- `POST /api/mock/orders/create/`
- `PATCH /api/mock/orders/{id}/`
- `DELETE /api/mock/orders/{id}/delete/`

### Что демонстрируют mock endpoint'ы
- чтение ресурсов
- фильтрацию доступа к своим / чужим объектам
- работу кодов `401` и `403`
- проверку прав на create / update / delete

---

## Swagger UI
Подключён Swagger UI через `drf-spectacular`.

Доступ:
- `/api/schema/`
- `/api/docs/`

Swagger показывает:
- endpoint'ы
- входные и выходные схемы
- кнопку `Authorize`

### Важно
В проекте используется **не JWT**, а **собственный session token**.

Поэтому в Swagger в поле авторизации нужно вставлять:
```text
Bearer <token>

где <token> получен после login.

## Тестовые пользователи
Администратор
email: admin@example.com
password: Admin123!
Обычный пользователь
email: user@example.com
password: User123!
API endpoint'ы
Аутентификация
POST /api/auth/register/
POST /api/auth/login/
POST /api/auth/logout/
Профиль
GET /api/profile/
PATCH /api/profile/
DELETE /api/profile/delete/
Правила доступа
GET /api/access-rules/
PATCH /api/access-rules/{id}/
Mock-ресурсы
GET /api/mock/products/
GET /api/mock/orders/
POST /api/mock/orders/create/
PATCH /api/mock/orders/{id}/
DELETE /api/mock/orders/{id}/delete/
Swagger
GET /api/schema/
GET /api/docs/


Установка локально без Docker
1. Создать виртуальное окружение
py -m venv venv
2. Активировать
PowerShell
venv\Scripts\Activate.ps1
cmd
venv\Scripts\activate
3. Установить зависимости
python -m pip install --upgrade pip
pip install -r requirements.txt
4. Настроить PostgreSQL

Создать БД и пользователя:

CREATE DATABASE auth_db;
CREATE USER auth_user WITH PASSWORD 'auth_pass';
GRANT ALL PRIVILEGES ON DATABASE auth_db TO auth_user;
5. Создать .env

Скопировать .env.example в .env

6. Выполнить миграции
python manage.py makemigrations core
python manage.py migrate
7. Заполнить тестовыми данными
python manage.py seed_test_data
8. Запустить сервер
python manage.py runserver
Запуск через Docker
1. Поднять контейнеры
docker compose up --build -d
2. Проверить статус
docker compose ps
3. Посмотреть логи
docker compose logs web
4. Swagger
http://127.0.0.1:8001/api/docs/
5. Приложение
http://127.0.0.1:8001/

## Тесты

Запуск pytest
docker compose exec web pytest

Запуск coverage
docker compose exec web coverage run -m pytest
docker compose exec web coverage report -m
Результат:
Name                                         Stmts   Miss  Cover   Missing
--------------------------------------------------------------------------
core/admin.py                                    0      0   100%
core/apps.py                                     4      0   100%
core/auth_utils.py                              17      0   100%
core/management/commands/seed_test_data.py      31      0   100%
core/middleware.py                              27      0   100%
core/models.py                                  89      0   100%
core/permissions.py                             13      0   100%
core/serializers.py                             58      0   100%
core/services.py                                29      0   100%
core/views.py                                  140      0   100%
--------------------------------------------------------------------------
TOTAL                                          408      0   100%
все тесты проходят
покрытие: 100%

Линтеры и форматирование
flake8
docker compose exec web flake8 .
black
docker compose exec web black . --check
isort
docker compose exec web isort . --check-only