# Спецификация модели данных — GradeEntry

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `GradeEntry` |
| Таблица | `grade_entries` |
| Модуль | `grades` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `assessment_id` | `int` | `NOT NULL` | ID проверки из сервиса checker |
| `submission_id` | `int` | `NOT NULL`, `UNIQUE` | ID работы из сервиса checker |
| `student_name` | `string(200)` | `NOT NULL` | Имя студента |
| `total_score` | `int` | `NOT NULL` | Итоговый балл |
| `max_score` | `int` | `NOT NULL` | Максимально возможный балл |
| `percentage` | `float` | `NOT NULL` | Процент выполнения (вычисляется: total/max * 100) |
| `grade` | `string(20)` | `NOT NULL` | Оценка по шкале («5», «4», «3», «2», «зачет», «незачет») |
| `feedback` | `text` | `NULL` | Итоговый отзыв |
| `checked_by` | `string(10)` | `NOT NULL`, `DEFAULT 'manual'` | Кто проверил: `manual`, `ai` |
| `synced_at` | `datetime` | `NULL` | Дата последней синхронизации из checker |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания записи |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| — | — | — | Внешние ссылки на checker (не FK) |

## JSON-представление

```json
{
  "id": 1,
  "assessment_id": 1,
  "assessment_title": "Лаб. №1 — Циклы",
  "submission_id": 5,
  "student_name": "Иванов И.И.",
  "total_score": 52,
  "max_score": 70,
  "percentage": 74.3,
  "grade": "4",
  "feedback": "В целом работа хорошая. Обрати внимание на оформление.",
  "checked_by": "manual",
  "synced_at": "2026-07-09T13:00:00Z",
  "created_at": "2026-07-09T13:00:00Z",
  "updated_at": "2026-07-09T13:00:00Z"
}
```

> `assessment_title` — заполняется при ответе через запрос к checker (не хранится в БД).

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `submission_id` | `UNIQUE` | Одна запись на одну работу |
| `assessment_id` | `INDEX` | Фильтр по проверке |
| `student_name` | `INDEX` | Поиск по студенту |
| `grade` | `INDEX` | Фильтр по оценке |
| `created_at` | `INDEX` | Сортировка по дате |

## Валидация

| Поле | Правило |
|------|---------|
| `student_name` | `min=2, max=200` |
| `total_score` | `min=0`, `≤ max_score` |
| `max_score` | `min=1` |
| `percentage` | `min=0.0, max=100.0`, вычисляется автоматически |
| `grade` | `max=20`, вычисляется автоматически |
| `checked_by` | `choices=["manual", "ai"]` |
| `feedback` | `max=10000` |

## Примечания

- `assessment_id` и `submission_id` — ссылки на сервис checker, внешние ключи не enforced на уровне БД (сервисы независимы).
- `percentage` = `round(total_score / max_score * 100, 1)`. Если `max_score = 0`, то `percentage = 0`.
- `grade` вычисляется по шкале `GradeScaleRule`. При отсутствии подходящего правила — `null`.
- `synced_at = NULL` означает, что запись создана вручную, а не через синхронизацию.
- При удалении Submission/Assessment в checker, запись в grades сохраняется.
- При ручном обновлении `total_score` через `PUT`, `percentage` и `grade` пересчитываются.

---

# Спецификация модели данных — GradeScaleRule

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `GradeScaleRule` |
| Таблица | `grade_scale_rules` |
| Модуль | `grades` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `assessment_id` | `int` | `NULL` | ID проверки. NULL = глобальная шкала |
| `name` | `string(100)` | `NOT NULL` | Название шкалы |
| `scale_type` | `string(20)` | `NOT NULL`, `DEFAULT 'custom'` | Тип: `five_point`, `pass_fail`, `custom` |
| `min_percentage` | `int` | `NOT NULL` | Нижняя граница процентов (включительно) |
| `max_percentage` | `int` | `NOT NULL` | Верхняя граница процентов (включительно) |
| `grade` | `string(20)` | `NOT NULL` | Оценка |
| `sort_order` | `int` | `NOT NULL`, `DEFAULT 0` | Порядок правила в шкале |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| — | — | — | Внешняя ссылка на checker.assessment (не FK) |

## JSON-представление

```json
{
  "id": 1,
  "assessment_id": null,
  "name": "Пятибалльная",
  "scale_type": "five_point",
  "min_percentage": 85,
  "max_percentage": 100,
  "grade": "5",
  "sort_order": 0,
  "created_at": "2026-07-09T10:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `assessment_id, sort_order` | `UNIQUE` | Уникальный порядок в шкале |
| `assessment_id, min_percentage` | `UNIQUE` | Диапазоны не пересекаются |

## Валидация

| Поле | Правило |
|------|---------|
| `name` | `min=3, max=100` |
| `scale_type` | `choices=["five_point", "pass_fail", "custom"]` |
| `min_percentage` | `min=0, max=99` |
| `max_percentage` | `min=1, max=100`, `> min_percentage` |
| `grade` | `min=1, max=20` |
| `sort_order` | `min=0, max=9` |

## Примечания

- Глобальная шкала (`assessment_id = NULL`) создается автоматически при инициализации сервиса (seed).
- Правила одной шкалы не должны пересекаться по диапазонам `[min_percentage, max_percentage]`.
- Диапазоны должны покрывать 0–100 без разрывов (проверяется при создании/обновлении всей шкалы).
- Максимум 10 правил на одну шкалу.
- При вычислении оценки для GradeEntry: поиск правила где `min_percentage ≤ percentage ≤ max_percentage`.
- Если для assessment есть своя шкала — используется она. Иначе — глобальная.
- `sort_order` определяет порядок правил в списке/отображении (от высшего балла к низшему).
