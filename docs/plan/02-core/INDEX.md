# Этап 02 — Ядро системы: аутентификация и API-шлюз

Цель: реализовать единую точку входа — Flask-приложение с JWT-аутентификацией и проксированием запросов к внутренним сервисам.

Статус: **Ожидание**

Спецификации: `core-overview.md`, `core-api-auth.md`, `core-api-gateway.md`, `core-model-user.md`

## Задачи

### 02.01 — Каркас Flask-приложения и Docker
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-overview.md`, `.env.template`
- Критерии:
  - `services/core/app.py` — инициализация Flask, загрузка `.env`, health-check `GET /api/health`
  - `services/core/requirements.txt` — flask, flask-cors, flask-jwt-extended, python-dotenv, requests, bcrypt
  - `services/core/Dockerfile` — python:3.12-slim, установка зависимостей, запуск на `CORE_PORT`
  - `docker-compose.yml` (корень) — сервис `core` с портом `2100`, volume `instance/`
  - При `docker compose up core` приложение стартует и отвечает на `/api/health`

### 02.02 — Модель User, инициализация БД, seed-пользователь
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-model-user.md`, `.env.template`
- Критерии:
  - `services/core/models.py` — модель `User` (id, username, password_hash, created_at)
  - `services/core/database.py` — SQLAlchemy + SQLite (`DATABASE_URL` из `.env`)
  - `services/core/init_db.py` — скрипт создания таблиц и seed-пользователя (username/password из `.env`: `ADMIN_USERNAME`, `ADMIN_PASSWORD`)
  - Выполняется при первом запуске (create_all)
  - Пароль хеширован bcrypt, раунды=12

### 02.03 — Эндпоинты аутентификации
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-api-auth.md`
- Критерии:
  - `POST /api/auth/login` — проверка username/password, возврат access_token (1h) + refresh_token (30d)
  - `GET /api/auth/me` — данные текущего пользователя (требует Authorization)
  - `POST /api/auth/refresh` — обновление токенов по refresh_token
  - Ошибки: 400 (валидация), 401 (неверный логин/пароль/токен)
  - Доступ без токена только к `/api/auth/login`, `/api/auth/refresh`, `/api/health`

### 02.04 — JWT middleware и защита эндпоинтов
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-overview.md`
- Критерии:
  - Flask-JWT-Extended настроен: обязательный токен на все `/api/*` кроме auth/health
  - 401 с `{"error": "unauthorized"}` при отсутствии/невалидности токена
  - Токен извлекается из `Authorization: Bearer <token>`

### 02.05 — API-шлюз: проксирование запросов
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `core-api-gateway.md`
- Критерии:
  - `services/core/gateway.py` — универсальная функция проксирования
  - Маршруты `/api/materials/*`, `/api/checker/*`, `/api/storage/*`, `/api/grades/*` проксируются на соответствующие сервисы
  - Сохраняются: метод, query-параметры, тело, заголовки (кроме Host)
  - При недоступности сервиса — 502 `{"error": "service_unavailable", "service": "<name>"}`
  - Адреса сервисов читаются из `.env` (`MATERIALS_HOST`, `MATERIALS_PORT`, ...)
  - Сервисы, которых нет в MVP (checker, storage, grades), игнорируются — шлюз возвращает 503

### 02.06 — Docker Compose: сборка и интеграция
- Статус: Ожидание
- Роль: worker
- Тип: код
- Критерии:
  - `docker-compose.yml` — сервисы `core` + `materials` (заглушка), сеть `teacher-net`
  - Core: build из `services/core/`, порт `2100:2100`
  - Materials: build из `services/materials/` (заглушка — возвращает 200 на health)
  - Переменные окружения читаются из `.env`
  - `docker compose up --build` запускает оба контейнера

## Результат этапа

Один контейнер `core` на порту 2100: принимает внешние запросы, аутентифицирует через JWT, проксирует `/api/materials/*` на сервис материалов. Готов к интеграции с модулем методичек.
