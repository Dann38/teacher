# Этап 03 — Core: аутентификация и API-шлюз

Цель: единая точка входа — Flask-приложение с JWT-аутентификацией и проксированием к materials. Без своей БД — все данные через storage.

Статус: **Выполнен**

Спецификации: `core-overview.md`, `core-api-auth.md`, `core-api-gateway.md`, `core-model-user.md`
ADR: `001-service-architecture.md`, `002-database-migrations.md`
Зависимость: этап 02 (storage запущен, пользователь создан)

## Задачи

### 03.01 — Каркас Flask-приложения и Docker
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `core-overview.md`, `.env.template`
- Файлы:
  - `services/core/app.py` (67 строк) — Flask, CORS, JWTManager, health-check `GET /api/health`
  - `services/core/requirements.txt` (6 строк) — flask, flask-cors, flask-jwt-extended, python-dotenv, requests, bcrypt
  - `services/core/Dockerfile` (12 строк) — python:3.12-slim, `CMD flask run --host=0.0.0.0 --port=${CORE_PORT:-2100}`

### 03.02 — Storage-клиент
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `core-overview.md`
- Файлы:
  - `services/core/storage_client.py` (28 строк) — HTTP-клиент, методы `get_users(username)`, `get_user(id)`, таймаут 5 сек
  - `get_users()` передаёт `with_password=1` для получения хеша пароля

### 03.03 — Эндпоинты аутентификации
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `core-api-auth.md`, `core-overview.md`
- Файлы:
  - `services/core/auth.py` (79 строк) — Blueprint `/api/auth` с login, me, refresh
  - Импорт: `import storage_client` (абсолютный, не относительный)

### 03.04 — JWT middleware и защита эндпоинтов
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `core-overview.md`
- Файлы:
  - `services/core/app.py` — `@app.before_request` проверяет JWT на `/api/*` кроме `/api/auth/*` и `/api/health`
  - 4 JWT error handler'а: все возвращают `{"error": "unauthorized"}, 401`

### 03.05 — API-шлюз: проксирование запросов
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `core-api-gateway.md`
- Файлы:
  - `services/core/gateway.py` (74 строки) — Blueprint gateway, универсальная `_proxy()`
  - `/api/materials/*` → прокси на materials:2101
  - `/api/checker/*`, `/api/grades/*` → 503 (не MVP)
  - `/api/storage/*` — нет маршрута (internal only)

### 03.06 — Docker Compose: интеграция
- Статус: Выполнено
- Роль: worker
- Тип: код
- Файлы:
  - `docker-compose.yml` (51 строка) — сервисы storage + core + materials (заглушка)
  - Сеть `teacher-net` (bridge)
  - core depends_on storage

## Dev-notes

### Проблема password_hash
Storage API (`data_api._model_to_dict`) исключает `password_hash` из ответа по умолчанию. Для аутентификации core нужен хеш пароля.

**Решение:**
- `storage/data_api.py:34` — `_model_to_dict(instance, include_hash=False)` — флаг управляет выдачей
- `storage/data_api.py:102` — при `?with_password=1` в `_handle_list` для users передаётся `include_hash=True`
- `core/storage_client.py:22` — `get_users()` отправляет `with_password=1`

### Импорты
- `auth.py`: `import storage_client` — абсолютный импорт (относительный не работает при запуске Flask вне пакета)
- `app.py`: `from auth import auth_bp`, `from gateway import gateway_bp`

## Результат этапа

| Файл | Строк |
|------|-------|
| `services/core/app.py` | 67 |
| `services/core/auth.py` | 79 |
| `services/core/gateway.py` | 74 |
| `services/core/storage_client.py` | 28 |
| `services/core/requirements.txt` | 6 |
| `services/core/Dockerfile` | 12 |
| `docker-compose.yml` | 51 |
| `services/storage/data_api.py` | изменён (+3 строки) |

Контейнер `core:2100` — stateless. Принимает внешние запросы, аутентифицирует через JWT (пользователи в storage), проксирует `/api/materials/*`. Готов к интеграции с модулем методичек.
