# Этап 02 — Storage: слой данных, миграции, файлы

Цель: центральный сервис хранения — единая БД, все модели, Alembic-миграции, CRUD API для данных и файлов.

Статус: **Выполнено**

Спецификации: `storage.md`, `storage-api.md`, `storage-model.md`, `core-model-user.md`, `materials-model.md`
ADR: `001-service-architecture.md`, `002-database-migrations.md`

## Задачи

### 02.01 — Каркас Flask-приложения и Docker
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `storage.md`, `.env.template`, ADR-001
- Критерии:
  - `services/storage/app.py` — Flask-приложение на `STORAGE_PORT`, health-check `GET /api/storage/health`
  - `services/storage/requirements.txt` — flask, flask-sqlalchemy, flask-migrate, alembic, python-dotenv
  - `services/storage/Dockerfile` — python:3.12-slim, CMD: `alembic upgrade head && python seed.py && flask run --host=0.0.0.0 --port=2103`
  - В `docker-compose.yml` добавлен сервис `storage` (порт `2103`, volume `instance/` и `uploads/`)
  - `docker compose up storage` — приложение отвечает на `/api/storage/health`

### 02.02 — Все модели данных единым файлом
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `core-model-user.md`, `materials-model.md`, `storage-model.md`
- Критерии:
  - `services/storage/models.py` — **все** модели MVP в одном файле:
    - `User` (из `core-model-user.md`) — id, username, password_hash, created_at
    - `Material` (из `materials-model.md`) — id, title, description, type, template_id FK, topic_id FK, status, timestamps
    - `Block` (из `materials-model.md`) — id, material_id FK, sort_order, type, content, meta JSON, timestamps. UNIQUE(material_id, sort_order)
    - `Draft` (из `materials-model.md`) — id, material_id FK, block_id FK NULL, content, timestamps
    - `Template` (из `materials-model.md`) — id, name UNIQUE, description, material_type UNIQUE, css, timestamps
    - `Topic` (из `materials-model.md`) — id, name, description, parent_id FK self NULL. UNIQUE(name, parent_id)
    - `StoredFile` (из `storage-model.md`) — id UUID, name, storage_path, mime_type, size, category, group_key, version, context JSON, checksum, download_count, deleted_at, timestamps
    - `FileVersion` (из `storage-model.md`) — id UUID, file_id FK, version, name, storage_path, size, checksum, created_at
  - Индексы, constraints согласно спецификациям моделей
  - `services/storage/database.py` — SQLAlchemy + Flask-Migrate, URL из `DATABASE_URL`

### 02.03 — Alembic: первая миграция
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: ADR-002
- Критерии:
  - `services/storage/alembic/` — `alembic init`
  - `alembic.ini` — `sqlalchemy.url` из `DATABASE_URL`
  - `alembic/env.py` — импорт моделей из `models.py`, `target_metadata = Base.metadata`
  - `alembic revision --autogenerate -m "init: all MVP tables"` — первая миграция создает все 8 таблиц + индексы
  - `create_all` не используется — только `alembic upgrade head`
  - Docker entrypoint выполняет миграции перед запуском

### 02.04 — Data API: универсальный CRUD
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `storage-api.md` раздел «Данные»
- Критерии:
  - `services/storage/data_api.py` — универсальные CRUD-эндпоинты для всех сущностей:
    - `GET /api/storage/data/<entity>` — список, query-фильтры по любым полям, пагинация (page/per_page), поиск `q`
    - `POST /api/storage/data/<entity>` — создание, валидация полей, 201/400/409
    - `GET /api/storage/data/<entity>/<id>` — получение, 200/404
    - `PUT /api/storage/data/<entity>/<id>` — обновление полей, 200/400/404/409
    - `DELETE /api/storage/data/<entity>/<id>` — удаление с учетом FK (CASCADE/SET NULL/RESTRICT), 200/400/404
  - Специальные эндпоинты: `PUT data/materials/<mid>/blocks/reorder`, `GET data/topics?flat=false`
  - Для вложенных сущностей (blocks/drafts материала) — фильтр по `material_id` через query
  - Ответы в JSON, обработка ошибок: `{"error": "..."}`

### 02.05 — File API: загрузка и скачивание
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `storage-api.md` раздел «Файлы»
- Критерии:
  - `services/storage/file_api.py` — эндпоинты:
    - `POST /api/storage/files/upload` — multipart + JSON(base64), валидация MIME и размера, UUID-имена на диске, запись метаданных
    - `GET /api/storage/files` — список с фильтрами (category, group_key, mime_type, q), пагинация
    - `GET /api/storage/files/<id>` — метаданные
    - `GET /api/storage/files/<id>/download` — отдача файла, Content-Disposition, счетчик скачиваний
    - `DELETE /api/storage/files/<id>` — мягкое удаление (deleted_at)
    - `GET /api/storage/files/<id>/versions` — история версий
    - `POST /api/storage/files/<id>/versions` — загрузка новой версии
    - `GET /api/storage/files/<id>/versions/<vid>/download` — скачивание версии
    - `GET /api/storage/categories` — справочник категорий
    - `GET /api/storage/stats` — статистика (total_files, total_size, by_category)
  - Лимиты: 100 МБ на файл, 200 МБ на запрос, 50 файлов за раз, 100 версий
  - Мягкое удаление: файл на диске остается

### 02.06 — Seed-данные
- Статус: Выполнено
- Роль: worker
- Тип: код
- Контекст: `storage.md`, `.env.template`
- Критерии:
  - `services/storage/seed.py` — создает записи только если таблицы пусты:
    - Пользователь: username из `ADMIN_USERNAME`, password из `ADMIN_PASSWORD` (bcrypt)
    - Шаблон: «Стандартная методичка», material_type=`method_guide`, CSS по умолчанию
    - Тема: «Без темы» (parent_id=NULL)
    - Категории файлов: submission, material, temp (в коде, не в БД)
  - Выполняется после `alembic upgrade head` (entrypoint)

### 02.07 — Интеграция: проверка API
- Статус: Выполнено
- Роль: worker
- Тип: код
- Критерии:
  - `docker compose up storage` — сервис стартует, миграции применяются, seed выполняется
  - `curl http://localhost:2103/api/storage/health` → 200
  - `curl http://localhost:2103/api/storage/data/users?username=admin` → 200, массив с пользователем
  - `curl -X POST http://localhost:2103/api/storage/data/materials -H 'Content-Type: application/json' -d '{"title":"Test","type":"method_guide"}'` → 201
  - `curl http://localhost:2103/api/storage/stats` → статистика

## Результат этапа

Контейнер `storage:2103` — единственный владелец БД и миграций. Предоставляет HTTP API для CRUD над всеми сущностями и файлами. Готов обслуживать core и materials.
