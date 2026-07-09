# Спецификация модели данных — Assessment

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `Assessment` |
| Таблица | `assessments` |
| Модуль | `checker` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `material_id` | `int` | `NOT NULL`, `UNIQUE` | ID материала из сервиса materials |
| `title` | `string(255)` | `NOT NULL` | Название конфигурации проверки |
| `description` | `text` | `NULL` | Описание |
| `overall_criteria` | `json` | `NULL` | Общие критерии (для всей работы): `[{name, max_points, description}]` |
| `overall_max` | `int` | `NOT NULL`, `DEFAULT 0` | Сумма баллов общих критериев |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## Структура `overall_criteria` (JSON)

```json
[
  {"name": "Оформление", "max_points": 5, "description": "Аккуратность кода, комментарии, PEP8"},
  {"name": "Сроки", "max_points": 5, "description": "Работа сдана в срок"}
]
```

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| `AssessmentTask` | 1:N | `assessment_id` | Задания внутри проверки |
| `Submission` | 1:N | `assessment_id` | Работы студентов |

## JSON-представление

```json
{
  "id": 1,
  "material_id": 5,
  "title": "Лабораторная №1 — Циклы",
  "description": "Проверка лабораторной работы по циклам и условиям",
  "overall_criteria": [{"name": "Оформление", "max_points": 5, "description": "..."}],
  "overall_max": 10,
  "created_at": "2026-07-09T10:00:00Z",
  "updated_at": "2026-07-09T10:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `material_id` | `UNIQUE` | Одна конфигурация на материал |

## Валидация

| Поле | Правило |
|------|---------|
| `title` | `min=3, max=255` |
| `overall_criteria` | массив, 0–10 элементов |
| `overall_criteria[].name` | `min=2, max=100`, уникальность |
| `overall_criteria[].max_points` | `min=1, max=100` |

## Примечания

- `material_id` — ссылка на сервис materials, внешний ключ не enforced на уровне БД (сервисы независимы).
- `overall_max` вычисляется автоматически как сумма `overall_criteria[].max_points`.
- При создании Assessment, сервис читает материал через materials API и создает AssessmentTask для каждого блока `assignment`.

---

# Спецификация модели данных — AssessmentTask

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `AssessmentTask` |
| Таблица | `assessment_tasks` |
| Модуль | `checker` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `assessment_id` | `int` | `NOT NULL`, `FK → assessments.id ON DELETE CASCADE` | Конфигурация-владелец |
| `block_id` | `int` | `NOT NULL` | ID блока `assignment` из materials |
| `title` | `string(255)` | `NOT NULL` | Название задания |
| `description` | `text` | `NULL` | Текст задания (из блока) |
| `max_points` | `int` | `NOT NULL`, `DEFAULT 0` | Максимальный балл за задание |
| `check_type` | `string(20)` | `NOT NULL`, `DEFAULT 'manual'` | Тип проверки |
| `expected_output` | `text` | `NULL` | Эталонный ответ/вывод |
| `criteria` | `json` | `NULL` | Критерии оценки: `[{name, max_points, description}]` |
| `sort_order` | `int` | `NOT NULL`, `DEFAULT 0` | Порядок задания |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## `check_type` — типы проверки

| Значение | Описание |
|----------|----------|
| `manual` | Ручная проверка (по умолчанию) |
| `exact_match` | Точное совпадение вывода с эталоном |
| `output_compare` | Сравнение stdout с эталоном |
| `image_assess` | Оценка изображения/скриншота |
| `text_review` | Качественная оценка текста |

## Структура `criteria` (JSON)

Критерии оценки конкретного задания:

```json
[
  {"name": "Корректный вывод", "max_points": 10, "description": "Программа выводит ожидаемый результат"},
  {"name": "Обработка ошибок", "max_points": 5, "description": "Код не падает на невалидном вводе"}
]
```

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| `Assessment` | N:1 | `assessment_id` | Родительская конфигурация |
| `Comment` | 1:N | `assessment_task_id` | Комментарии к заданию |

## JSON-представление

```json
{
  "id": 10,
  "assessment_id": 1,
  "block_id": 42,
  "title": "Задание 1. Факториал",
  "description": "Напишите функцию factorial(n)...",
  "max_points": 15,
  "check_type": "exact_match",
  "expected_output": "120",
  "criteria": [
    {"name": "Корректный вывод", "max_points": 10, "description": "..."},
    {"name": "Обработка ошибок", "max_points": 5, "description": "..."}
  ],
  "sort_order": 0,
  "created_at": "2026-07-09T10:00:00Z",
  "updated_at": "2026-07-09T10:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `assessment_id, sort_order` | `UNIQUE` | Уникальный порядок в конфигурации |

## Валидация

| Поле | Правило |
|------|---------|
| `title` | `min=2, max=255` |
| `max_points` | `min=1, max=100` |
| `check_type` | `choices=["manual","exact_match","output_compare","image_assess","text_review"]` |
| `expected_output` | `max=50000` |
| `criteria` | массив, 0–10 элементов |

## Примечания

- `block_id` — ссылка на блок в сервисе materials, не enforced как FK.
- `expected_output` используется AI/автоматической проверкой для сравнения.
- Критерии могут быть пустыми (null) до генерации или ручного заполнения.

---

# Спецификация модели данных — Submission

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `Submission` |
| Таблица | `submissions` |
| Модуль | `checker` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `assessment_id` | `int` | `NOT NULL`, `FK → assessments.id ON DELETE RESTRICT` | Конфигурация проверки |
| `student_name` | `string(200)` | `NOT NULL` | Имя студента |
| `files` | `json` | `NOT NULL` | Файлы: `[{storage_id, name, type, size}]` |
| `status` | `string(20)` | `NOT NULL`, `DEFAULT 'pending'` | Статус: `pending`, `checking`, `checked` |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата загрузки |
| `updated_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата обновления |

## Структура `files` (JSON)

```json
[
  {"storage_id": "a1b2c3d4-...", "name": "lab1.zip", "type": "zip", "size": 2048000},
  {"storage_id": "b2c3d4e5-...", "name": "report.docx", "type": "docx", "size": 512000}
]
```

| Поле элемента | Тип | Описание |
|---------------|-----|----------|
| `storage_id` | `string` | UUID файла в storage |
| `name` | `string` | Оригинальное имя файла |
| `type` | `string` | Тип: `zip`, `docx`, `pdf`, `ipynb`, `py`, `txt`, `other` |
| `size` | `int` | Размер в байтах |

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| `Assessment` | N:1 | `assessment_id` | Конфигурация проверки |
| `Comment` | 1:N | `submission_id` | Комментарии |
| `CheckResult` | 1:N | `submission_id` | Результаты проверок |

## JSON-представление

```json
{
  "id": 1,
  "assessment_id": 1,
  "student_name": "Иванов И.И.",
  "files": [
    {"storage_id": "uuid-1", "name": "lab1.zip", "type": "zip", "size": 2048000}
  ],
  "status": "pending",
  "created_at": "2026-07-09T11:00:00Z",
  "updated_at": "2026-07-09T11:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `assessment_id` | `INDEX` | Фильтр по конфигурации |
| `status` | `INDEX` | Фильтр по статусу |
| `student_name` | `INDEX` | Поиск по студенту |
| `created_at` | `INDEX` | Сортировка по дате |

## Валидация

| Поле | Правило |
|------|---------|
| `student_name` | `min=2, max=200` |
| `files` | массив, 1–20 элементов |
| `files[].type` | `choices=["zip","docx","pdf","ipynb","py","txt","other"]` |
| `status` | `choices=["pending","checking","checked"]` |
| Суммарный размер | max 100 МБ (проверяется при создании) |

## Примечания

- Файлы хранятся в сервисе `storage`. `submission.files` только метаданные + ссылки.
- `ON DELETE RESTRICT` для assessment_id — нельзя удалить конфигурацию, пока есть работы.
- При удалении Submission файлы в storage не удаляются (ручное управление).

---

# Спецификация модели данных — Comment

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `Comment` |
| Таблица | `comments` |
| Модуль | `checker` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `submission_id` | `int` | `NOT NULL`, `FK → submissions.id ON DELETE CASCADE` | Работа |
| `assessment_task_id` | `int` | `NULL`, `FK → assessment_tasks.id ON DELETE SET NULL` | Задание (опционально) |
| `author` | `string(20)` | `NOT NULL`, `DEFAULT 'teacher'` | Автор: `teacher`, `ai` |
| `text` | `text` | `NOT NULL` | Текст комментария |
| `file_reference` | `string(500)` | `NULL` | Имя файла, к которому относится |
| `position` | `json` | `NULL` | Позиция в файле: `{line, column, end_line, end_column}` |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата создания |

## Структура `position` (JSON)

```json
{"line": 15, "column": 1, "end_line": 15, "end_column": 20}
```

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| `Submission` | N:1 | `submission_id` | Работа |
| `AssessmentTask` | N:1 | `assessment_task_id` | Задание (опционально) |

## JSON-представление

```json
{
  "id": 1,
  "submission_id": 1,
  "assessment_task_id": 10,
  "author": "teacher",
  "text": "Здесь ошибка: вместо `<=` нужно `<`",
  "file_reference": "lab1/main.py",
  "position": {"line": 15, "column": 1, "end_line": 15, "end_column": 20},
  "created_at": "2026-07-09T12:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `submission_id` | `INDEX` | Комментарии к работе |
| `assessment_task_id` | `INDEX` | Комментарии к заданию |

## Валидация

| Поле | Правило |
|------|---------|
| `text` | `min=1, max=5000` |
| `author` | `choices=["teacher", "ai"]` |
| `file_reference` | `max=500` |

---

# Спецификация модели данных — CheckResult

## Метаданные

| Поле | Значение |
|------|----------|
| Модель | `CheckResult` |
| Таблица | `check_results` |
| Модуль | `checker` |
| Статус | Утверждён |

## Поля

| Поле | Тип | Ограничения | Описание |
|------|-----|------------|----------|
| `id` | `int` | PK, auto | Уникальный идентификатор |
| `submission_id` | `int` | `NOT NULL`, `FK → submissions.id ON DELETE CASCADE` | Работа |
| `task_scores` | `json` | `NOT NULL` | Баллы по заданиям: `[{assessment_task_id, score, max_points, comment}]` |
| `overall_score` | `int` | `NOT NULL`, `DEFAULT 0` | Баллы по общим критериям |
| `overall_max` | `int` | `NOT NULL`, `DEFAULT 0` | Макс. балл общих критериев |
| `total_score` | `int` | `NOT NULL` | Итоговый балл (sum task_scores + overall) |
| `max_score` | `int` | `NOT NULL` | Максимально возможный балл |
| `feedback` | `text` | `NULL` | Итоговый отзыв |
| `checked_by` | `string(10)` | `NOT NULL`, `DEFAULT 'manual'` | Кто проверил: `manual`, `ai` |
| `ai_model` | `string(50)` | `NULL` | Модель AI (если `checked_by=ai`) |
| `status` | `string(20)` | `NOT NULL`, `DEFAULT 'done'` | Статус: `processing`, `done`, `error` |
| `error_message` | `text` | `NULL` | Ошибка (если `status=error`) |
| `created_at` | `datetime` | `NOT NULL`, `DEFAULT NOW()` | Дата проверки |

## Структура `task_scores` (JSON)

```json
[
  {"assessment_task_id": 10, "score": 12, "max_points": 15, "comment": "Хорошо, но нет проверки на отрицательные числа"},
  {"assessment_task_id": 11, "score": 20, "max_points": 20, "comment": "Отлично"}
]
```

## Связи

| Модель | Тип связи | Через поле | Описание |
|--------|----------|------------|----------|
| `Submission` | N:1 | `submission_id` | Проверяемая работа |

## JSON-представление

```json
{
  "id": 3,
  "submission_id": 1,
  "task_scores": [
    {"assessment_task_id": 10, "score": 12, "max_points": 15, "comment": "Хорошо, но есть недочет"}
  ],
  "overall_score": 7,
  "overall_max": 10,
  "total_score": 52,
  "max_score": 70,
  "feedback": "В целом работа хорошая. Обрати внимание на оформление кода.",
  "checked_by": "manual",
  "ai_model": null,
  "status": "done",
  "error_message": null,
  "created_at": "2026-07-09T13:00:00Z"
}
```

## Индексы

| Поля | Тип | Описание |
|------|-----|----------|
| `submission_id, created_at` | `INDEX` | История проверок работы (от новых к старым) |

## Валидация

| Поле | Правило |
|------|---------|
| `task_scores[] .score` | `0 ≤ score ≤ max_points` |
| `task_scores[] .max_points` | `1 ≤ max_points ≤ 100` |
| `total_score` | `≤ max_score`, вычисляется автоматически |
| `checked_by` | `choices=["manual", "ai"]` |
| `status` | `choices=["processing", "done", "error"]` |

## Примечания

- `total_score` = sum(task_scores.score) + overall_score. Вычисляется при создании.
- `max_score` = sum(task_scores.max_points) + overall_max.
- При каждом вызове `check` или `ai-check` создается новый CheckResult — полная история.
- `status=processing` используется для асинхронной AI-проверки.
- `error_message` заполняется при ошибке AI (невалидный JSON в ответе, таймаут).
