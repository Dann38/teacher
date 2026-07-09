# Спецификация модели данных — Material

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `Material` |
| Таблица | `materials` |
| Модуль | `materials` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `title` | `string(255)` | `NOT NULL` | Заголовок материала |
| `description` | `text` | `NULL` | Краткое описание |
| `type` | `string(20)` | `NOT NULL` | Формат: `method_guide`, `presentation`, `lecture_handout`, `lecture_teacher`, `practice`, `lab` |
| `template_id` | `int` | `NULL`, `FK → templates.id ON DELETE SET NULL` | Шаблон оформления |
| `topic_id` | `int` | `NULL`, `FK → topics.id ON DELETE SET NULL` | Тема |
| `status` | `string(20)` | `NOT NULL`, `DEFAULT 'draft'` | Статус: `draft`, `published` |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| `Template` | N:1 | `template_id` | Шаблон оформления |
| `Topic` | N:1 | `topic_id` | Тематическая принадлежность |
| `Block` | 1:N | `material_id` | Блоки контента |
| `Draft` | 1:N | `material_id` | Черновики |
| `Course` | N:M | `course_items` | Вхождение в курсы/пособия/планы |

## JSON-представление (полное)

```json
{
  "id": 1,
  "title": "Введение в Python",
  "description": "Базовые понятия языка",
  "type": "method_guide",
  "template_id": 2,
  "topic_id": 5,
  "status": "draft",
  "blocks": [ ... ],
  "created_at": "2026-07-09T10:00:00Z",
  "updated_at": "2026-07-09T12:00:00Z"
}
```

> `blocks` включается только при запросе одного материала (`GET /<id>`), отсутствует в списках.

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `title` | `INDEX` | Поиск по заголовку |
| `type` | `INDEX` | Фильтр по формату |
| `topic_id` | `INDEX` | Фильтр по теме |
| `status` | `INDEX` | Фильтр по статусу |
| `updated_at` | `INDEX` | Сортировка |

## Валидация

| Поле | Правило |
|------|---------|
| `title` | `min=3, max=255` |
| `type` | `choices=["method_guide", "presentation", "lecture_handout", "lecture_teacher", "practice", "lab"]` |
| `status` | `choices=["draft", "published"]` |

## Примечания

- Основной контент хранится в блоках, материал — контейнер.
- При удалении шаблона или темы связь обнуляется, материал не удаляется.

---

# Спецификация модели данных — Block

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `Block` |
| Таблица | `blocks` |
| Модуль | `materials` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `material_id` | `int` | `NOT NULL`, `FK → materials.id ON DELETE CASCADE` | Материал-владелец |
| `sort_order` | `int` | `NOT NULL`, `DEFAULT 0` | Порядковый номер |
| `type` | `string(20)` | `NOT NULL` | Тип: `text`, `heading`, `diagram`, `assignment`, `draft_anchor` |
| `content` | `text` | `NOT NULL` | Содержимое (markdown, URL или описание) |
| `meta` | `json` | `NULL` | Метаданные блока (зависят от типа) |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## Поле `meta` по типам блоков

| Тип блока | Ключи `meta` | Описание |
|-----------|-------------|----------|
| `heading` | `level: int (1–4)` | Уровень заголовка |
| `diagram` | `diagram_type: str`, `source: str` | Тип (mermaid/image) и источник |
| `assignment` | `points: int`, `deadline: str` | Баллы и срок |
| `text` | — | Без метаданных |
| `draft_anchor` | `anchor_id: uuid` | Идентификатор якоря для черновиков |

## JSON-представление

```json
{
  "id": 10,
  "material_id": 1,
  "sort_order": 3,
  "type": "text",
  "content": "Python — интерпретируемый язык...",
  "meta": null,
  "created_at": "2026-07-09T10:05:00Z",
  "updated_at": "2026-07-09T10:05:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `material_id, sort_order` | `UNIQUE` | Уникальный порядок в материале |

## Валидация

| Поле | Правило |
|------|---------|
| `type` | `choices=["text","heading","diagram","assignment","draft_anchor"]` |
| `content` | `min=1, max=50000` |
| `sort_order` | `min=0` |

---

# Спецификация модели данных — Draft

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `Draft` |
| Таблица | `drafts` |
| Модуль | `materials` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `material_id` | `int` | `NOT NULL`, `FK → materials.id ON DELETE CASCADE` | Материал-владелец |
| `block_id` | `int` | `NULL`, `FK → blocks.id ON DELETE CASCADE` | Привязка к блоку (опционально) |
| `content` | `text` | `NOT NULL` | Текст черновика |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## JSON-представление

```json
{
  "id": 7,
  "material_id": 1,
  "block_id": 10,
  "content": "Здесь нужно добавить пример с циклом for",
  "created_at": "2026-07-09T11:00:00Z",
  "updated_at": "2026-07-09T11:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `material_id` | `INDEX` | Выборка черновиков материала |
| `block_id` | `INDEX` | Выборка черновиков блока |

## Валидация

| Поле | Правило |
|------|---------|
| `content` | `min=1, max=10000` |

---

# Спецификация модели данных — Template

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `Template` |
| Таблица | `templates` |
| Модуль | `materials` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `name` | `string(100)` | `NOT NULL`, `UNIQUE` | Название шаблона |
| `description` | `text` | `NULL` | Описание |
| `material_type` | `string(20)` | `NOT NULL`, `UNIQUE` | Для какого формата (один шаблон на формат) |
| `css` | `text` | `NOT NULL` | CSS-верстка: правила отображения блоков |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## Поле `css` (текст CSS)

Шаблон содержит правила для селекторов, соответствующих типам блоков:

```css
/* Заголовки разделов */
.block-heading {
  font-family: "Arial", sans-serif;
  color: #1a1a2e;
  margin-top: 20px;
  margin-bottom: 10px;
}
.block-heading[data-level="1"] { font-size: 24pt; }
.block-heading[data-level="2"] { font-size: 18pt; }
.block-heading[data-level="3"] { font-size: 14pt; }

/* Основной текст */
.block-text {
  font-family: "Times New Roman", serif;
  font-size: 12pt;
  line-height: 1.5;
  text-indent: 1.25cm;
  margin-bottom: 6pt;
}

/* Диаграммы и схемы */
.block-diagram {
  display: block;
  margin: 16px auto;
  max-width: 100%;
  border: 1px solid #ccc;
}

/* Блоки заданий */
.block-assignment {
  background: #f5f5f5;
  border-left: 4px solid #e74c3c;
  padding: 12px 16px;
  margin: 16px 0;
}
.block-assignment::before {
  content: "Задание (" attr(data-points) " баллов)";
  font-weight: bold;
  color: #e74c3c;
  display: block;
  margin-bottom: 8px;
}

/* Страница целиком */
.material-page {
  width: 210mm;
  min-height: 297mm;
  padding: 2cm 3cm 2cm 2cm;
  margin: 0 auto;
  background: #fff;
}
```

> Селекторы используют классы `.block-{type}` и data-атрибуты (например `data-level` для заголовков, `data-points` для заданий).
> Преподаватель редактирует CSS напрямую как текст. Фронтенд применяет его при предпросмотре материала.

## JSON-представление

```json
{
  "id": 1,
  "name": "Методичка ТУСУР",
  "description": "Стандартное оформление методичек",
  "material_type": "method_guide",
  "css": ".block-text { font-size: 12pt; ... }",
  "created_at": "2026-07-09T10:00:00Z",
  "updated_at": "2026-07-09T12:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `material_type` | `UNIQUE` | Один шаблон на формат |

## Валидация

| Поле | Правило |
|------|---------|
| `name` | `min=2, max=100` |
| `material_type` | `choices=["method_guide","presentation","lecture_handout","lecture_teacher","practice","lab"]` |
| `css` | `min=1, max=50000` |

## Примечания

- На каждый `material_type` — ровно один шаблон (уникальность по полю).
- При создании материала шаблон НЕ предзаполняет блоки — он используется только для рендеринга.
- Смена CSS в шаблоне мгновенно применяется ко всем материалам этого формата при предпросмотре.
- Фронтенд вставляет блоки в форму, оборачивая каждый в `<div class="block-{type}" data-...="...">`.

---

# Спецификация модели данных — Topic

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `Topic` |
| Таблица | `topics` |
| Модуль | `materials` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `name` | `string(100)` | `NOT NULL` | Название темы |
| `description` | `text` | `NULL` | Описание |
| `parent_id` | `int` | `NULL`, `FK → topics.id ON DELETE RESTRICT` | Родительская тема |

## JSON-представление (плоское)

```json
{
  "id": 5,
  "name": "Циклы и условия",
  "description": "Управляющие конструкции",
  "parent_id": 2,
  "material_count": 3
}
```

> `material_count` — вычисляемое поле.

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `name, parent_id` | `UNIQUE` | Уникальность имени в рамках родителя |
| `parent_id` | `INDEX` | Поиск дочерних тем |

## Валидация

| Поле | Правило |
|------|---------|
| `name` | `min=2, max=100` |

## Примечания

- Глубина вложенности: до 3 уровней.
- `ON DELETE RESTRICT` — нельзя удалить тему с подтемами или материалами.

---

# Спецификация модели данных — Course

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `Course` |
| Таблица | `courses` |
| Модуль | `materials` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `title` | `string(255)` | `NOT NULL` | Название курса/пособия/плана |
| `description` | `text` | `NULL` | Описание |
| `type` | `string(20)` | `NOT NULL` | Тип: `course`, `study_guide`, `syllabus` |
| `status` | `string(20)` | `NOT NULL`, `DEFAULT 'draft'` | Статус: `draft`, `published` |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## Связи

| Модель | Тип связи | Через | Описание |
|--------|----------|-------|----------|
| `Material` | N:M | `course_items` | Материалы в составе курса |
| `CourseItem` | 1:N | `course_id` | Элементы курса |

## JSON-представление

```json
{
  "id": 1,
  "title": "Основы программирования на Python",
  "description": "Вводный курс для 1 семестра",
  "type": "course",
  "status": "draft",
  "items": [
    {
      "id": 10,
      "material_id": 1,
      "material_title": "Введение в Python",
      "section_title": "Модуль 1. Базовые понятия",
      "sort_order": 0
    }
  ],
  "created_at": "2026-07-09T10:00:00Z",
  "updated_at": "2026-07-09T10:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `type` | `INDEX` | Фильтр по типу |

## Валидация

| Поле | Правило |
|------|---------|
| `title` | `min=3, max=255` |
| `type` | `choices=["course", "study_guide", "syllabus"]` |
| `status` | `choices=["draft", "published"]` |

---

# Спецификация модели данных — CourseItem

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `CourseItem` |
| Таблица | `course_items` |
| Модуль | `materials` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `course_id` | `int` | `NOT NULL`, `FK → courses.id ON DELETE CASCADE` | Курс-владелец |
| `material_id` | `int` | `NOT NULL`, `FK → materials.id ON DELETE CASCADE` | Материал |
| `section_title` | `string(255)` | `NULL` | Заголовок секции (группировка внутри курса) |
| `sort_order` | `int` | `NOT NULL`, `DEFAULT 0` | Порядок в курсе |

## JSON-представление

```json
{
  "id": 10,
  "course_id": 1,
  "material_id": 5,
  "material_title": "Циклы for и while",
  "material_type": "method_guide",
  "section_title": "Модуль 2. Циклы",
  "sort_order": 3
}
```

> `material_title`, `material_type` — добавляются через JOIN.

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `course_id, material_id` | `UNIQUE` | Материал не может быть дважды в курсе |
| `course_id, sort_order` | `UNIQUE` | Уникальный порядок внутри курса |

## Примечания

- Секции (`section_title`) — логическая группировка внутри курса. Два элемента с одинаковым `section_title` объединяются в одну секцию при отображении.
- При переносе материала в другой курс — меняется `course_id`.
- При копировании — создается новый CourseItem с тем же `material_id` в целевом курсе.
