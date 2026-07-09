# Спецификация модуля storage (Хранение данных и файлов)

> Центральный слой данных: единая БД, миграции, CRUD API для всех сущностей, файловое хранилище.

## Метаданные

| Поле | Значение |
|------|----------|
| Модуль | `storage` |
| Порт | `2103` |
| Статус | Утверждён |

## Назначение

Единственный сервис, владеющий базой данных. Все остальные сервисы (core, materials, checker, grades) — stateless, читают/пишут данные только через storage. Storage также управляет файловым хранилищем (загрузка, скачивание, версионирование) и миграциями БД (Alembic).

## Ключевые сущности

Storage владеет **всеми** моделями данных приложения:

| Сущность | Таблица | Принадлежность | Спецификация |
|----------|---------|---------------|-------------|
| `User` | `users` | core | `core-model-user.md` |
| `Material` | `materials` | materials | `materials-model.md` |
| `Block` | `blocks` | materials | `materials-model.md` |
| `Draft` | `drafts` | materials | `materials-model.md` |
| `Template` | `templates` | materials | `materials-model.md` |
| `Topic` | `topics` | materials | `materials-model.md` |
| `StoredFile` | `stored_files` | storage | `storage-model.md` |
| `FileVersion` | `file_versions` | storage | `storage-model.md` |

> Модели Course, CourseItem, Assessment, Submission, GradeEntry и др. добавляются в следующих фазах.

## Зависимости

| Сервис | Назначение |
|--------|------------|
| — | Storage не зависит от других сервисов. Запускается первым. |

> Все остальные сервисы зависят от storage: core, materials, checker, grades.

## API: данные (data)

Каждая сущность имеет стандартный набор CRUD-эндпоинтов в пространстве `/api/storage/data/`. Спецификация: `storage-api.md`.

| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/api/storage/data/<entity>` | Список с фильтрами и пагинацией |
| `POST` | `/api/storage/data/<entity>` | Создание записи |
| `GET` | `/api/storage/data/<entity>/<id>` | Получение по ID |
| `PUT` | `/api/storage/data/<entity>/<id>` | Обновление |
| `DELETE` | `/api/storage/data/<entity>/<id>` | Удаление |

Специальные эндпоинты (бизнес-логика хранения, не generic CRUD):
- `PUT /api/storage/data/materials/<mid>/blocks/reorder` — перестановка блоков
- `POST /api/storage/data/materials/<mid>/blocks` — блоки вложены в материал
- `GET /api/storage/data/materials/<mid>/blocks` — блоки материала
- `GET/POST/PUT/DELETE /api/storage/data/materials/<mid>/drafts` — черновики
- `GET /api/storage/data/topics?flat=false` — иерархия тем

## API: файлы (files)

Файловые эндпоинты в пространстве `/api/storage/files/`. Спецификация: `storage-api.md`.

| Метод | Путь | Описание |
|-------|------|----------|
| `POST` | `/api/storage/files/upload` | Загрузка файлов |
| `GET` | `/api/storage/files` | Список с фильтрами |
| `GET` | `/api/storage/files/<id>` | Метаданные |
| `GET` | `/api/storage/files/<id>/download` | Скачивание |
| `DELETE` | `/api/storage/files/<id>` | Мягкое удаление |
| `GET/POST` | `/api/storage/files/<id>/versions` | Версионирование |
| `GET` | `/api/storage/categories` | Категории файлов |
| `GET` | `/api/storage/stats` | Статистика хранилища |

## Конфигурация (.env)

| Переменная | Тип | По умолчанию | Описание |
|------------|-----|-------------|----------|
| `STORAGE_PORT` | int | `2103` | Порт сервиса |
| `DATABASE_URL` | str | `sqlite:///instance/teacher.db` | Единая БД для всего приложения |
| `STORAGE_UPLOAD_DIR` | str | `uploads/` | Директория для файлов |
| `STORAGE_MAX_FILE_SIZE` | int | `104857600` | Макс. размер файла (100 МБ) |
| `ADMIN_USERNAME` | str | `admin` | Логин seed-пользователя |
| `ADMIN_PASSWORD` | str | — | Пароль seed-пользователя |

## Миграции БД

1. Alembic инициализирован в `services/storage/alembic/` (см. ADR-002).
2. `alembic.ini` читает `DATABASE_URL` из `.env`.
3. Первая миграция создает все таблицы (User, Material, Block, Draft, Template, Topic, StoredFile, FileVersion).
4. Docker entrypoint: `alembic upgrade head && python seed.py && flask run`.
5. Seed-скрипт создает: пользователя, шаблон «Стандартная методичка», тему «Без темы», категории файлов.

## Бизнес-логика

### CRUD данных

1. Storage не реализует бизнес-правила сервисов — только валидацию полей (типы, длина, FK, уникальность).
2. Бизнес-логика (например, «нельзя удалить тему с материалами») — в вызывающем сервисе.
3. Storage возвращает стандартные HTTP-коды: 200/201/400/404/409.

### Файлы

1. Загрузка через `multipart/form-data`, хранение в `STORAGE_UPLOAD_DIR`.
2. Версионирование через `group_key`.
3. Мягкое удаление (`deleted_at`).

### Межсервисные вызовы

- Внутренние сервисы (core, materials) вызывают storage напрямую по HTTP (не через core-шлюз).
- Адрес: `http://{STORAGE_HOST}:{STORAGE_PORT}`.
- Токен аутентификации не требуется для внутренних вызовов (сервисы в одной Docker-сети).

## Ограничения

- Единая БД SQLite для MVP (PostgreSQL позже).
- Максимальный размер файла: 100 МБ.
- Максимум 200 блоков на материал, 50 черновиков, 100 версий файла.
- Все эндпоинты данных также доступны через core-шлюз (`/api/storage/*`).
