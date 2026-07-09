# Спецификация API — Хранение (данные + файлы)

> Все эндпоинты требуют заголовок `Authorization: Bearer <token>` при вызове через core-шлюз. Внутренние вызовы (межсервисные) — без токена.

---

## Данные (Data API)

Универсальный CRUD для всех сущностей. Путь: `/api/storage/data/<entity>`.

Список сущностей MVP: `users`, `materials`, `blocks`, `drafts`, `templates`, `topics`.

### GET /api/storage/data/<entity>

Список записей с фильтрацией и пагинацией.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `<field>` | — | — | Фильтр по любому полю модели |
| `q` | `string` | — | Полнотекстовый поиск (по полям title/name/content) |
| `page` | `int` | `1` | Страница |
| `per_page` | `int` | `20` | На странице (max 100) |
| `sort` | `string` | `-id` | Поле сортировки, `-` для убывания |

**200:**
```json
{"items": [...], "total": 42, "page": 1, "per_page": 20}
```

### POST /api/storage/data/<entity>

Создание записи. Тело — JSON с полями модели. Валидация: типы, обязательные поля, длина, FK.

**201:** созданный объект. **Ошибки:** `400` (валидация), `409` (unique constraint)

### GET /api/storage/data/<entity>/<id>

Получение по ID.

**200:** объект. **Ошибки:** `404`

### PUT /api/storage/data/<entity>/<id>

Обновление. Тело — JSON с изменяемыми полями.

**200:** обновленный объект. **Ошибки:** `400`, `404`, `409`

### DELETE /api/storage/data/<entity>/<id>

Удаление. Для моделей с FK — согласно `ON DELETE` правилу (CASCADE / SET NULL / RESTRICT).

**200:** `{"deleted": true}`. **Ошибки:** `404`, `400` (RESTRICT — есть зависимости)

### Специальные эндпоинты

#### PUT /api/storage/data/materials/<mid>/blocks/reorder

Перестановка блоков материала. Тело: `{"order": [15, 12, 10]}`.

**200:** `{"reordered": true}`. **Ошибки:** `400` (не все ID принадлежат материалу)

#### GET /api/storage/data/topics?flat=false

Иерархический список тем (с `children`).

**200:**
```json
{"items": [{"id": 1, "name": "Python", "children": [{"id": 2, "name": "Циклы", "children": []}]}]}
```

---

## Загрузка

### POST /api/storage/upload

Загрузка одного или нескольких файлов. Поддерживает `multipart/form-data` и JSON (base64).

**Заголовки (multipart):** `Content-Type: multipart/form-data`

**Поля формы (multipart):**

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `files` | `file[]` | Да | Один или несколько файлов |
| `category` | `string` | Нет | Категория: `submission`, `material`, `temp` |
| `group_key` | `string` | Нет | Ключ группы версий. Если передан и уже есть файл с таким ключом — создается новая версия |
| `context` | `json` | Нет | Произвольный контекст: `{"assessment_id": 1, "student_name": "..."}` |

**Тело (JSON, base64):**

```json
{
  "files": [
    {"name": "lab1.zip", "data": "<base64>", "mime_type": "application/zip"},
    {"name": "report.docx", "data": "<base64>", "mime_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
  ],
  "category": "submission",
  "group_key": null,
  "context": {"assessment_id": 1}
}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `files` | `array` | Да | 1–50 файлов |
| `files[].name` | `string` | Да | Оригинальное имя файла |
| `files[].data` | `string` | Да | Base64-содержимое |
| `files[].mime_type` | `string` | Да | MIME-тип |
| `category` | `string` | Нет | Категория |
| `group_key` | `string` | Нет | Ключ группы версий |
| `context` | `object` | Нет | Произвольный контекст |

**201:**

```json
{
  "files": [
    {
      "id": "a1b2c3d4-...",
      "name": "lab1.zip",
      "mime_type": "application/zip",
      "size": 2048000,
      "category": "submission",
      "group_key": null,
      "version": 1,
      "download_url": "/api/storage/files/a1b2c3d4-.../download",
      "created_at": "2026-07-09T11:00:00Z"
    }
  ],
  "total": 2
}
```

**Ошибки:** `400` (нет файлов, > 50 файлов, превышен размер, невалидный MIME), `413` (слишком большой файл)

---

## Файлы

### GET /api/storage/files

Список файлов с фильтрацией и пагинацией.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `q` | `string` | — | Поиск по имени файла |
| `category` | `string` | — | Фильтр по категории |
| `group_key` | `string` | — | Фильтр по ключу группы |
| `mime_type` | `string` | — | Фильтр по MIME-типу (частичное совпадение: `image/`, `application/pdf`) |
| `context.assessment_id` | `int` | — | Фильтр по assessment_id в контексте |
| `page` | `int` | `1` | Страница |
| `per_page` | `int` | `20` | На странице (max 50) |
| `sort` | `string` | `-created_at` | Сортировка: `created_at`, `-created_at`, `name`, `size` |

**200:**

```json
{
  "items": [
    {
      "id": "a1b2c3d4-...",
      "name": "lab1.zip",
      "mime_type": "application/zip",
      "size": 2048000,
      "category": "submission",
      "group_key": null,
      "version": 2,
      "context": {"assessment_id": 1, "student_name": "Иванов И.И."},
      "download_url": "/api/storage/files/a1b2c3d4-.../download",
      "created_at": "2026-07-09T11:00:00Z",
      "updated_at": "2026-07-09T12:00:00Z"
    }
  ],
  "total": 42,
  "page": 1,
  "per_page": 20
}
```

### GET /api/storage/files/<id>

Метаданные файла.

**200:**

```json
{
  "id": "a1b2c3d4-...",
  "name": "lab1.zip",
  "mime_type": "application/zip",
  "size": 2048000,
  "category": "submission",
  "group_key": "submission-1-lab1",
  "version": 2,
  "version_count": 2,
  "context": {"assessment_id": 1, "student_name": "Иванов И.И."},
  "download_count": 5,
  "download_url": "/api/storage/files/a1b2c3d4-.../download",
  "created_at": "2026-07-09T11:00:00Z",
  "updated_at": "2026-07-09T12:00:00Z"
}
```

**Ошибки:** `404`

### GET /api/storage/files/<id>/download

Скачать файл (активную версию).

**Заголовки ответа:**

| Заголовок | Значение |
|-----------|----------|
| `Content-Type` | MIME-тип файла |
| `Content-Disposition` | `attachment; filename="<original_name>"` |
| `Content-Length` | Размер в байтах |
| `Accept-Ranges` | `bytes` |

**200:** бинарное содержимое файла.

**Ошибки:** `404`, `410` (файл удален)

> Поддерживает `Range` (частичное скачивание): `Range: bytes=0-1023` → `206 Partial Content`.

### DELETE /api/storage/files/<id>

Мягкое удаление файла. Файл на диске не удаляется, помечается `deleted_at`.

**200:**

```json
{"deleted": true, "id": "a1b2c3d4-..."}
```

**Ошибки:** `404`

---

## Версионирование

### GET /api/storage/files/<id>/versions

История версий файла. Активная версия (последняя) — первая в списке.

**200:**

```json
{
  "items": [
    {
      "id": "v2-...",
      "version": 2,
      "name": "lab1-v2.zip",
      "size": 2100000,
      "created_at": "2026-07-09T12:00:00Z",
      "download_url": "/api/storage/files/a1b2c3d4-.../versions/v2-.../download"
    },
    {
      "id": "v1-...",
      "version": 1,
      "name": "lab1.zip",
      "size": 2048000,
      "created_at": "2026-07-09T11:00:00Z",
      "download_url": "/api/storage/files/a1b2c3d4-.../versions/v1-.../download"
    }
  ],
  "total": 2
}
```

**Ошибки:** `404`

### POST /api/storage/files/<id>/versions

Загрузить новую версию существующего файла. Текущий файл архивируется как `FileVersion`, новая загрузка становится активной.

**Заголовки (multipart):** `Content-Type: multipart/form-data`

**Поля формы (multipart):**

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `file` | `file` | Да | Новый файл |
| `name` | `string` | Нет | Имя (если отличается) |

**Тело (JSON):**

```json
{
  "name": "lab1-v2.zip",
  "data": "<base64>",
  "mime_type": "application/zip"
}
```

**201:**

```json
{
  "id": "a1b2c3d4-...",
  "version": 3,
  "name": "lab1-v2.zip",
  "size": 2150000,
  "download_url": "/api/storage/files/a1b2c3d4-.../download",
  "created_at": "2026-07-09T13:00:00Z"
}
```

**Ошибки:** `400` (превышен размер, > 100 версий), `404`

### GET /api/storage/files/<id>/versions/<vid>

Метаданные конкретной версии.

**200:**

```json
{
  "id": "v1-...",
  "file_id": "a1b2c3d4-...",
  "version": 1,
  "name": "lab1.zip",
  "size": 2048000,
  "download_url": "/api/storage/files/a1b2c3d4-.../versions/v1-.../download",
  "created_at": "2026-07-09T11:00:00Z"
}
```

**Ошибки:** `404`

### GET /api/storage/files/<id>/versions/<vid>/download

Скачать конкретную версию файла.

**Заголовки ответа:** аналогично `GET .../download`.

**200:** бинарное содержимое версии.

**Ошибки:** `404`

---

## Категории и статистика

### GET /api/storage/categories

Список категорий файлов.

**200:**

```json
{
  "items": [
    {"code": "submission", "label": "Работа студента", "file_count": 42},
    {"code": "material", "label": "Учебный материал", "file_count": 15},
    {"code": "temp", "label": "Временный", "file_count": 3}
  ]
}
```

### GET /api/storage/stats

Статистика хранилища.

**200:**

```json
{
  "total_files": 60,
  "total_size": 157286400,
  "by_category": {
    "submission": {"count": 42, "size": 104857600},
    "material": {"count": 15, "size": 47185920},
    "temp": {"count": 3, "size": 5242880}
  },
  "total_versions": 12,
  "deleted_files": 5
}
```

**Поля ответа:**

| Поле | Тип | Описание |
|------|-----|----------|
| `total_files` | `int` | Всего активных файлов |
| `total_size` | `int` | Суммарный размер активных файлов (байт) |
| `by_category` | `object` | Разбивка по категориям |
| `total_versions` | `int` | Общее количество сохраненных версий |
| `deleted_files` | `int` | Количество мягко удаленных файлов |

## Связанные модели

| Модель | Спецификация |
|--------|-------------|
| `StoredFile` | `storage-model.md` |
| `FileVersion` | `storage-model.md` |
