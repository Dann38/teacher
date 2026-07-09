# Спецификация API — Учебные материалы

> Все эндпоинты требуют заголовок `Authorization: Bearer <token>`. Ошибка 401 — для всех при отсутствии/невалидности токена.

---

## Материалы (Materials)

### GET /api/materials

Список материалов с поиском, фильтрацией и пагинацией.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `q` | `string` | — | Поиск по title и description |
| `type` | `string` | — | Фильтр по формату |
| `topic_id` | `int` | — | Фильтр по теме |
| `course_id` | `int` | — | Фильтр по курсу |
| `status` | `string` | — | Фильтр по статусу |
| `page` | `int` | `1` | Страница |
| `per_page` | `int` | `20` | На странице (max 100) |

**200:**
```json
{"items": [{"id": 1, "title": "...", "type": "method_guide", "topic_name": "Python", "status": "draft", "block_count": 12, "updated_at": "..."}], "total": 42, "page": 1, "per_page": 20}
```
> `block_count` — количество блоков, `topic_name` — через JOIN. Без `blocks` и `description`.

**Ошибки:** `400` (невалидный type/status или per_page > 100)

### POST /api/materials

Создание материала. Можно сразу передать начальные блоки.

**Тело:**
```json
{"title": "Введение в Python", "description": "...", "type": "method_guide", "template_id": 2, "topic_id": 5, "blocks": [{"type": "heading", "content": "Введение", "meta": {"level": 1}}, {"type": "text", "content": "Python — это..."}]}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `title` | `string` | Да | 3–255 символов |
| `description` | `string` | Нет | Краткое описание |
| `type` | `string` | Да | Формат материала |
| `template_id` | `int` | Нет | Шаблон верстки (влияет только на предпросмотр) |
| `topic_id` | `int` | Нет | Тема |
| `blocks` | `array` | Нет | Начальные блоки (если не указан template) |

**201:** полный объект Material с `blocks`.

**Ошибки:** `400` (невалидные данные), `404` (template/topic не найден)

### GET /api/materials/<id>

Получение материала с блоками.

**200:**
```json
{"id": 1, "title": "...", "description": "...", "type": "method_guide", "template_id": 2, "topic_id": 5, "status": "draft", "blocks": [{"id": 10, "sort_order": 0, "type": "heading", "content": "...", "meta": {...}}, ...], "created_at": "...", "updated_at": "..."}
```

**Ошибки:** `404` (не найден)

### PUT /api/materials/<id>

Обновление метаданных материала. Все поля опциональны.

**Тело:** `{"title": "...", "description": "...", "type": "...", "template_id": 2, "topic_id": 3, "status": "published"}`

**200:** обновленный Material (без blocks).

**Ошибки:** `400`, `404`

### DELETE /api/materials/<id>

Удаление материала вместе с блоками и черновиками.

**200:** `{"deleted": true}`

**Ошибки:** `404`

---

## Блоки (Blocks)

### GET /api/materials/<id>/blocks

Блоки материала, отсортированные по `sort_order`.

**200:**
```json
{"items": [{"id": 10, "sort_order": 0, "type": "heading", "content": "...", "meta": {...}}, ...]}
```

### POST /api/materials/<id>/blocks

Добавление блока. Если не указан `sort_order` — в конец.

**Тело:**
```json
{"type": "text", "content": "Новый абзац...", "meta": null, "sort_order": 5}
```

**201:** созданный Block. **Ошибки:** `400`, `404` (материал)

### PUT /api/materials/<id>/blocks/<bid>

Обновление содержимого или типа блока.

**Тело:** `{"content": "...", "meta": {"level": 2}}`

**200:** обновленный Block. **Ошибки:** `400`, `404`

### DELETE /api/materials/<id>/blocks/<bid>

Удаление блока. Следующие блоки сдвигаются (sort_order пересчитывается).

**200:** `{"deleted": true}`. **Ошибки:** `404`

### PUT /api/materials/<id>/blocks/reorder

Перестановка блоков.

**Тело:** `{"order": [15, 12, 10, 18]}` — массив block_id в новом порядке. Все ID должны принадлежать материалу.

**200:** `{"reordered": true}`. **Ошибки:** `400` (не все ID присутствуют/принадлежат материалу)

---

## Черновики (Drafts)

### GET /api/materials/<id>/drafts

Черновики материала.

**Query:** `block_id` (int, опционально) — фильтр по блоку.

**200:**
```json
{"items": [{"id": 7, "block_id": 10, "content": "Добавить пример", "created_at": "...", "updated_at": "..."}]}
```

### POST /api/materials/<id>/drafts

Создание черновика.

**Тело:**
```json
{"content": "Нужен пример с циклом for", "block_id": 10}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `content` | `string` | Да | 1–10000 символов |
| `block_id` | `int` | Нет | Привязка к блоку |

**201:** созданный Draft. **Ошибки:** `400`, `404` (материал или блок)

### PUT /api/materials/<id>/drafts/<did>

Обновление черновика.

**Тело:** `{"content": "Обновленная заметка"}`

**200:** обновленный Draft. **Ошибки:** `400`, `404`

### DELETE /api/materials/<id>/drafts/<did>

Удаление черновика.

**200:** `{"deleted": true}`. **Ошибки:** `404`

---

## Шаблоны (Templates)

### GET /api/materials/templates

Список шаблонов.

**Query:** `material_type` (string, опционально) — фильтр по формату.

**200:**
```json
{"items": [{"id": 1, "name": "Стандартная методичка", "description": "...", "material_type": "method_guide", "created_at": "..."}]}
```

### POST /api/materials/templates

Создание шаблона. На каждый `material_type` — один шаблон.

**Тело:**
```json
{"name": "Методичка ТУСУР", "description": "...", "material_type": "method_guide", "css": ".block-text { font-size: 12pt; ... }"}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `name` | `string` | Да | Название |
| `description` | `string` | Нет | Описание |
| `material_type` | `string` | Да | Формат материала |
| `css` | `string` | Да | CSS-верстка (1–50000 символов) |

**201:** созданный Template. **Ошибки:** `400`, `409` (name или material_type уже занят)

### GET /api/materials/templates/<id>

Получение шаблона с полным CSS.

**200:** полный Template. **Ошибки:** `404`

### PUT /api/materials/templates/<id>

Обновление шаблона (название, описание, CSS).

**Тело:** `{"name": "...", "description": "...", "css": "..."}` — все поля опциональны.

**200:** обновленный Template. **Ошибки:** `400`, `404`, `409`

### DELETE /api/materials/templates/<id>

Удаление шаблона. Материалы, использовавшие шаблон, не удаляются (FK SET NULL).

**200:** `{"deleted": true}`. **Ошибки:** `404`

---

## Темы (Topics)

### GET /api/materials/topics

Список тем.

**Query:** `flat` (bool, default `true`) — `false` для вложенной иерархии.

**200 (flat=true):**
```json
{"items": [{"id": 5, "name": "Циклы", "description": "...", "parent_id": 2, "material_count": 3}]}
```
**200 (flat=false):** добавляется `"children": [...]`.

### POST /api/materials/topics

Создание темы.

**Тело:** `{"name": "Списки", "description": "...", "parent_id": 2}`

**201:** созданная Topic. **Ошибки:** `400` (глубина > 3), `404` (родитель), `409` (name занят)

### PUT /api/materials/topics/<id>

Обновление темы. `parent_id` не меняется.

**Тело:** `{"name": "...", "description": "..."}`

**200:** обновленная Topic. **Ошибки:** `400`, `404`, `409`

### DELETE /api/materials/topics/<id>

Удаление темы. Запрещено если есть подтемы или материалы.

**200:** `{"deleted": true}`. **Ошибки:** `400` (есть зависимости), `404`

---

## Курсы / Пособия / Планы (Courses)

### GET /api/materials/courses

Список курсов.

**Query:** `type` (string, опционально) — `course`, `study_guide`, `syllabus`.

**200:**
```json
{"items": [{"id": 1, "title": "Python 101", "description": "...", "type": "course", "status": "draft", "item_count": 8, "updated_at": "..."}]}
```

### POST /api/materials/courses

Создание курса/пособия/плана.

**Тело:** `{"title": "Python 101", "description": "...", "type": "course"}`

**201:** созданный Course. **Ошибки:** `400`

### GET /api/materials/courses/<id>

Получение курса с элементами (items), сгруппированными по `section_title`. Материалы внутри секции отсортированы по `sort_order`.

**200:**
```json
{"id": 1, "title": "Python 101", "description": "...", "type": "course", "status": "draft", "sections": [{"title": "Модуль 1. Базовые понятия", "items": [{"id": 10, "material_id": 1, "material_title": "Введение", "material_type": "method_guide", "sort_order": 0}]}, {"title": null, "items": [...]}], "created_at": "...", "updated_at": "..."}
```

**Ошибки:** `404`

### PUT /api/materials/courses/<id>

Обновление метаданных курса.

**Тело:** `{"title": "...", "description": "...", "status": "published"}`

**200:** обновленный Course (без items). **Ошибки:** `400`, `404`

### DELETE /api/materials/courses/<id>

Удаление курса и всех CourseItem. Материалы не удаляются.

**200:** `{"deleted": true}`. **Ошибки:** `404`

### POST /api/materials/courses/<id>/items

Добавление материала в курс.

**Тело:**
```json
{"material_id": 5, "section_title": "Модуль 2. Циклы", "sort_order": 3}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `material_id` | `int` | Да | ID материала |
| `section_title` | `string` | Нет | Заголовок секции |
| `sort_order` | `int` | Нет | Позиция (по умолчанию в конец) |

**201:** созданный CourseItem. **Ошибки:** `400` (уже в курсе), `404` (курс или материал)

### DELETE /api/materials/courses/<id>/items/<iid>

Удаление материала из курса. Материал не удаляется.

**200:** `{"deleted": true}`. **Ошибки:** `404`

### PUT /api/materials/courses/<id>/items/reorder

Перестановка элементов курса.

**Тело:** `{"order": [10, 12, 15]}` — массив CourseItem.id в новом порядке.

**200:** `{"reordered": true}`. **Ошибки:** `400`

### POST /api/materials/courses/<from_id>/items/<iid>/move

Перенос элемента в другой курс.

**Тело:** `{"to_course_id": 3, "section_title": "...", "sort_order": 0}`

**200:** обновленный CourseItem с новым `course_id`. **Ошибки:** `400` (уже в целевом курсе), `404`

### POST /api/materials/courses/<id>/items/<iid>/copy

Копирование материала в другой курс (создается новый CourseItem с тем же material_id).

**Тело:** `{"to_course_id": 3, "section_title": "...", "sort_order": 0}`

**201:** новый CourseItem. **Ошибки:** `400` (уже в целевом курсе), `404`

---

## AI-генерация

### POST /api/materials/ai/text

Генерация текстового блока.

**Тело:**
```json
{"prompt": "Напиши введение в тему циклов Python для студентов 1 курса", "block_type": "text", "context": {"topic": "Циклы", "style": "академический"}}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `prompt` | `string` | Да | Запрос (3–2000 символов) |
| `block_type` | `string` | Нет | Тип блока (`text` по умолчанию) |
| `context` | `object` | Нет | Дополнительный контекст |

**200:**
```json
{"content": "# Циклы в Python\n\nЦиклы — это...", "block_type": "text", "meta": null}
```

**Ошибки:** `400` (пустой/слишком длинный prompt), `502` (ошибка AI API), `504` (таймаут 60 сек)

### POST /api/materials/ai/diagram

Генерация диаграммы/схемы.

**Тело:**
```json
{"description": "Блок-схема алгоритма бинарного поиска", "diagram_type": "mermaid"}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `description` | `string` | Да | Описание схемы |
| `diagram_type` | `string` | Нет | `mermaid` (по умолчанию) или `image` |

**200:**
```json
{"content": "graph TD\n  A[Start] --> B{...}", "diagram_type": "mermaid", "meta": {"diagram_type": "mermaid", "source": "ai"}}
```

**Ошибки:** `400`, `502`, `504` (таймаут 90 сек)

### POST /api/materials/<id>/ai/chat

Интерактивный AI-агент для работы над материалом. Отправляет контекст материала (блоки) и промпт преподавателя. Возвращает список предлагаемых операций.

**Тело:**
```json
{"message": "Добавь задание после второго блока на тему вычисления факториала"}
```

**200:**
```json
{"reply": "Добавил задание после блока «Цикл for». Вот текст: ...", "operations": [{"action": "create_block", "after_block_id": 12, "block": {"type": "assignment", "content": "Напишите программу...", "meta": {"points": 5}}}]}
```

| Поле ответа | Тип | Описание |
|-------------|-----|----------|
| `reply` | `string` | Текстовый ответ агента |
| `operations` | `array` | Список предлагаемых операций над материалом |

**Типы операций:**
- `create_block` — создать блок (`after_block_id` или `sort_order`)
- `update_block` — изменить блок (`block_id`, `block` с новыми полями)
- `delete_block` — удалить блок (`block_id`)
- `reorder` — переставить (`order: [...]`)
- `add_assignment` — пометить блок как задание (`block_id`, `meta.points`)

> Операции НЕ применяются автоматически. Фронтенд показывает их преподавателю, который подтверждает или отклоняет каждую.

**Контекст агента:** последние 50 блоков материала + история диалога (до 10 сообщений).

**Ошибки:** `400` (пустой message), `404` (материал), `502`, `504` (таймаут 120 сек)
