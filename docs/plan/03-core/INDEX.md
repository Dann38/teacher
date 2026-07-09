# Этап 03 — Core: аутентификация и API-шлюз

Цель: единая точка входа — Flask-приложение с JWT-аутентификацией и проксированием к materials. Без своей БД — все данные через storage.

Статус: **Ожидание**

Спецификации: `core-overview.md`, `core-api-auth.md`, `core-api-gateway.md`, `core-model-user.md`
ADR: `001-service-architecture.md`, `002-database-migrations.md`
Зависимость: этап 02 (storage запущен, пользователь создан)

## Задачи

### 03.01 — Каркас Flask-приложения и Docker
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-overview.md`, `.env.template`
- Критерии:
  - `services/core/app.py` — инициализация Flask, загрузка `.env`, health-check `GET /api/health`
  - `services/core/requirements.txt` — flask, flask-cors, flask-jwt-extended, python-dotenv, requests, bcrypt
  - `services/core/Dockerfile` — python:3.12-slim, CMD: `flask run --host=0.0.0.0 --port=${CORE_PORT}`
  - **Нет:** SQLAlchemy, flask-migrate, alembic, models.py, database.py (core stateless)
  - `docker compose up core` — приложение отвечает на `/api/health`

### 03.02 — Storage-клиент
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-overview.md`
- Критерии:
  - `services/core/storage_client.py` — HTTP-клиент для вызовов storage data API
  - Методы: `get_users(username)`, `get_user(id)` — обертка над `GET /api/storage/data/users`
  - Адрес storage из `.env`: `STORAGE_HOST`, `STORAGE_PORT`
  - Обработка ошибок: таймаут 5 сек, 502 если storage недоступен

### 03.03 — Эндпоинты аутентификации
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-api-auth.md`, `core-overview.md`
- Критерии:
  - `POST /api/auth/login` — вызов `storage_client.get_users(username)`, проверка пароля (bcrypt), возврат access_token (1h) + refresh_token (30d)
  - `GET /api/auth/me` — извлечение user_id из JWT, вызов `storage_client.get_user(id)`, возврат данных (без password_hash)
  - `POST /api/auth/refresh` — обновление токенов по refresh_token
  - Ошибки: 400 (валидация), 401 (неверный логин/пароль/токен), 502 (storage недоступен)
  - Доступ без токена только к `/api/auth/login`, `/api/auth/refresh`, `/api/health`

### 03.04 — JWT middleware и защита эндпоинтов
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-overview.md`
- Критерии:
  - Flask-JWT-Extended настроен: обязательный токен на все `/api/*` кроме auth/health
  - 401 с `{"error": "unauthorized"}` при отсутствии/невалидности токена
  - Токен извлекается из `Authorization: Bearer <token>`

### 03.05 — API-шлюз: проксирование запросов
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-api-gateway.md`
- Критерии:
  - `services/core/gateway.py` — универсальная функция проксирования
  - Маршруты `/api/materials/*` проксируются на materials
  - `/api/storage/*` — НЕ проксируется наружу (storage — internal only)
  - Сохраняются: метод, query-параметры, тело, заголовки (кроме Host)
  - При недоступности сервиса — 502 `{"error": "service_unavailable", "service": "<name>"}`
  - Адреса сервисов из `.env` (`MATERIALS_HOST`, `MATERIALS_PORT`)
  - Сервисы не-MVP (checker, grades) → 503

### 03.06 — Docker Compose: интеграция
- Статус: Ожидание
- Роль: worker
- Тип: код
- Критерии:
  - `docker-compose.yml` — сервисы `storage` + `core` + `materials` (заглушка), сеть `teacher-net`
  - Порядок запуска: storage → core (depends_on)
  - Core: build из `services/core/`, порт `2100:2100`
  - `docker compose up --build` запускает storage + core, авторизация работает

## Результат этапа

Контейнер `core:2100` — stateless. Принимает внешние запросы, аутентифицирует через JWT (пользователи в storage), проксирует `/api/materials/*`. Готов к интеграции с модулем методичек.
