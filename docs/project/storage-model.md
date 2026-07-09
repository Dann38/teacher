# Спецификация модели данных — StoredFile

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `StoredFile` |
| Таблица | `stored_files` |
| Модуль | `storage` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `string(36)` | PK, UUID | Уникальный идентификатор файла |
| `name` | `string(500)` | `NOT NULL` | Оригинальное имя файла |
| `storage_path` | `string(1000)` | `NOT NULL` | Путь к файлу на диске относительно `STORAGE_UPLOAD_DIR` |
| `mime_type` | `string(255)` | `NOT NULL` | MIME-тип файла |
| `size` | `int` | `NOT NULL` | Размер в байтах |
| `category` | `string(50)` | `NULL` | Категория: `submission`, `material`, `temp` |
| `group_key` | `string(255)` | `NULL` | Ключ группы версий |
| `version` | `int` | `NOT NULL`, `DEFAULT 1` | Номер текущей версии |
| `context` | `json` | `NULL` | Произвольный контекст |
| `checksum` | `string(64)` | `NULL` | SHA-256 хеш содержимого (для проверки целостности) |
| `download_count` | `int` | `NOT NULL`, `DEFAULT 0` | Счетчик скачиваний |
| `deleted_at` | `datetime` | `NULL` | Дата мягкого удаления |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## Структура `context` (JSON)

```json
{
  "assessment_id": 1,
  "student_name": "Иванов И.И.",
  "material_id": null,
  "extra": {}
}
```

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| `FileVersion` | 1:N | `file_id` | История версий файла |

## JSON-представление

```json
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "name": "lab1.zip",
  "mime_type": "application/zip",
  "size": 2048000,
  "category": "submission",
  "group_key": "submission-1-lab1",
  "version": 2,
  "version_count": 2,
  "context": {"assessment_id": 1, "student_name": "Иванов И.И."},
  "checksum": "e3b0c442...",
  "download_count": 5,
  "download_url": "/api/storage/files/a1b2c3d4-.../download",
  "created_at": "2026-07-09T11:00:00Z",
  "updated_at": "2026-07-09T12:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `category` | `INDEX` | Фильтр по категории |
| `group_key` | `INDEX` | Поиск по группе версий |
| `deleted_at` | `INDEX` | Фильтрация удаленных |
| `created_at` | `INDEX` | Сортировка по дате |
| `context` | `INDEX` (JSON expression) | Поиск по assessment_id в контексте |

## Валидация

| Поле | Правило |
|------|---------|
| `name` | `min=1, max=500` |
| `mime_type` | Белый список: `image/*`, `application/pdf`, `application/zip`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document`, `application/x-ipynb+json`, `text/*` |
| `size` | `> 0`, `≤ STORAGE_MAX_FILE_SIZE` |
| `category` | `nullable`, `choices=["submission", "material", "temp"]` |
| `group_key` | `max=255` |
| `version` | `≥ 1`, `≤ 100` |

## Примечания

- `id` — UUID v4, генерируется при создании. Не автоинкрементный int для безопасности (не угадываемые URL).
- `storage_path` — относительный путь: `<category>/<uuid>.<ext>` или `<uuid>.<ext>` если без категории.
- `checksum` — SHA-256, вычисляется при загрузке для проверки целостности и обнаружения дубликатов.
- `deleted_at` — мягкое удаление. Файл на диске не удаляется. В списках по умолчанию исключается (`WHERE deleted_at IS NULL`).
- При создании новой версии через `group_key`: текущий `StoredFile.version` и `storage_path` заменяются, а старая версия сохраняется в `FileVersion`.

---

# Спецификация модели данных — FileVersion

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `FileVersion` |
| Таблица | `file_versions` |
| Модуль | `storage` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `string(36)` | PK, UUID | Уникальный идентификатор версии |
| `file_id` | `string(36)` | `NOT NULL`, `FK → stored_files.id ON DELETE CASCADE` | Родительский файл |
| `version` | `int` | `NOT NULL` | Номер версии |
| `name` | `string(500)` | `NOT NULL` | Имя файла в этой версии |
| `storage_path` | `string(1000)` | `NOT NULL` | Путь к файлу версии на диске |
| `size` | `int` | `NOT NULL` | Размер в байтах |
| `checksum` | `string(64)` | `NULL` | SHA-256 хеш |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания версии |

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| `StoredFile` | N:1 | `file_id` | Родительский файл |

## JSON-представление

```json
{
  "id": "v1-a1b2c3d4-...",
  "file_id": "a1b2c3d4-...",
  "version": 1,
  "name": "lab1.zip",
  "size": 2048000,
  "download_url": "/api/storage/files/a1b2c3d4-.../versions/v1-a1b2c3d4-.../download",
  "created_at": "2026-07-09T11:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `file_id, version` | `UNIQUE` | Уникальный номер версии в рамках файла |
| `file_id` | `INDEX` | Все версии одного файла |

## Валидация

| Поле | Правило |
|------|---------|
| `version` | `≥ 1` |
| `name` | `min=1, max=500` |
| `size` | `> 0` |

## Примечания

- Создается автоматически при загрузке новой версии через `group_key` или `POST .../versions`.
- При удалении `StoredFile` (CASCADE) все версии также удаляются, но файлы на диске остаются (мягкое удаление).
- Максимум 100 версий на один файл. При попытке создать 101-ю — ошибка `400`.
- `storage_path` версии: `versions/<file_uuid>/<version>/<original_name>`.
