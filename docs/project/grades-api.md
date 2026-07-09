# Спецификация API — Учет оценок

> Все эндпоинты требуют заголовок `Authorization: Bearer <token>`. Ошибка 401 — для всех при отсутствии/невалидности токена.

---

## Записи журнала (Grade Entries)

### GET /api/grades/entries

Список записей журнала с фильтрацией и пагинацией.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `q` | `string` | — | Поиск по student_name |
| `assessment_id` | `int` | — | Фильтр по работе |
| `grade` | `string` | — | Фильтр по оценке |
| `checked_by` | `string` | — | Фильтр: `manual`, `ai` |
| `date_from` | `date` | — | С даты (YYYY-MM-DD) |
| `date_to` | `date` | — | По дату (YYYY-MM-DD) |
| `page` | `int` | `1` | Страница |
| `per_page` | `int` | `20` | На странице (max 50) |
| `sort` | `string` | `-created_at` | Сортировка: `student_name`, `percentage`, `created_at`, префикс `-` для DESC |

**200:**
```json
{"items": [{"id": 1, "assessment_id": 1, "assessment_title": "Лаб. №1 — Циклы", "submission_id": 5, "student_name": "Иванов И.И.", "total_score": 52, "max_score": 70, "percentage": 74.3, "grade": "4", "checked_by": "manual", "synced_at": "2026-07-09T13:00:00Z", "created_at": "2026-07-09T13:00:00Z"}], "total": 120, "page": 1, "per_page": 20}
```

**Ошибки:** `400` (невалидный sort, per_page > 50)

### GET /api/grades/entries/<id>

Получение одной записи журнала.

**200:**
```json
{"id": 1, "assessment_id": 1, "assessment_title": "Лаб. №1 — Циклы", "submission_id": 5, "student_name": "Иванов И.И.", "total_score": 52, "max_score": 70, "percentage": 74.3, "grade": "4", "feedback": "В целом работа хорошая. Обрати внимание на оформление.", "checked_by": "manual", "synced_at": "2026-07-09T13:00:00Z", "created_at": "2026-07-09T13:00:00Z", "updated_at": "2026-07-09T13:00:00Z"}
```

**Ошибки:** `404`

### POST /api/grades/entries

Ручное создание записи (для внешних/бумажных работ).

**Тело:**
```json
{"assessment_id": 1, "submission_id": 5, "student_name": "Петров П.П.", "total_score": 60, "max_score": 70, "feedback": "Хорошая работа", "checked_by": "manual"}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `assessment_id` | `int` | Да | ID проверки в checker |
| `submission_id` | `int` | Да | ID работы в checker |
| `student_name` | `string` | Да | 2–200 символов |
| `total_score` | `int` | Да | Итоговый балл (≥ 0) |
| `max_score` | `int` | Да | Максимальный балл (≥ 1) |
| `feedback` | `string` | Нет | Отзыв |
| `checked_by` | `string` | Нет | `manual` (default), `ai` |

> `percentage` и `grade` вычисляются автоматически.

**201:**
```json
{"id": 2, "assessment_id": 1, "submission_id": 5, "student_name": "Петров П.П.", "total_score": 60, "max_score": 70, "percentage": 85.7, "grade": "5", "feedback": "Хорошая работа", "checked_by": "manual", "synced_at": null, "created_at": "2026-07-09T14:00:00Z"}
```

**Ошибки:** `400` (невалидные данные, total_score > max_score), `409` (запись для этого submission_id уже существует)

### PUT /api/grades/entries/<id>

Корректировка оценки преподавателем. Можно изменить баллы и отзыв.

**Тело:**
```json
{"total_score": 65, "feedback": "Пересмотрено: +5 баллов за оформление"}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `total_score` | `int` | Нет | Новый балл |
| `feedback` | `string` | Нет | Обновленный отзыв |

> `percentage` и `grade` пересчитываются. `max_score` не меняется.

**200:** обновленная GradeEntry. **Ошибки:** `400` (total_score > max_score), `404`

### DELETE /api/grades/entries/<id>

Удаление записи из журнала.

**200:** `{"deleted": true}`. **Ошибки:** `404`

---

## Синхронизация (Sync)

### POST /api/grades/sync

Запуск синхронизации: запрашивает у checker все Submission со статусом `checked`, для которых еще нет GradeEntry, и создает записи.

**Тело (опционально):**
```json
{"date_from": "2026-07-01"}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `date_from` | `date` | Нет | Синхронизировать работы начиная с даты |

**200:**
```json
{"synced": 12, "skipped": 3, "errors": [], "message": "Синхронизация завершена. Создано 12 записей, пропущено 3 (уже существуют)."}
```

> `skipped` — записи уже есть. `errors` — список `[{submission_id, error}]` если какие-то не удалось синхронизировать.

**Ошибки:** `502` (checker недоступен), `504` (таймаут запроса к checker)

### POST /api/grades/sync/assessment/<id>

Синхронизация результатов одной проверки.

**200:**
```json
{"synced": 5, "skipped": 0, "errors": [], "message": "Синхронизация завершена. Создано 5 записей."}
```

**Ошибки:** `404` (assessment не найден в checker), `502`, `504`

---

## Статистика (Statistics)

### GET /api/grades/stats/assessment/<id>

Статистика по конкретной работе.

**200:**
```json
{"assessment_id": 1, "assessment_title": "Лаб. №1 — Циклы", "entry_count": 20, "score_min": 15, "score_max": 70, "score_avg": 48.3, "score_median": 50.0, "percentage_avg": 69.0, "grade_distribution": {"5": 4, "4": 8, "3": 5, "2": 3}, "pass_rate": 85.0, "histogram": [{"range": "0-9%", "count": 0}, {"range": "10-19%", "count": 0}, {"range": "20-29%", "count": 1}, {"range": "30-39%", "count": 2}, {"range": "40-49%", "count": 2}, {"range": "50-59%", "count": 3}, {"range": "60-69%", "count": 2}, {"range": "70-79%", "count": 4}, {"range": "80-89%", "count": 3}, {"range": "90-100%", "count": 3}]}
```

> `histogram` — шаг 10%, границы `[0-9, 10-19, ..., 90-100]`. `pass_rate` — % студентов с оценкой ≥ 3 (для пятибалльной) или «зачет».

**Ошибки:** `404` (нет записей для этой работы)

### GET /api/grades/stats/student

Статистика по студенту.

| Query-параметр | Тип | Обязательное | Описание |
|----------------|-----|-------------|----------|
| `student_name` | `string` | Да | Имя студента |

**200:**
```json
{"student_name": "Иванов И.И.", "entry_count": 5, "entries": [{"assessment_id": 1, "assessment_title": "Лаб. №1", "total_score": 52, "max_score": 70, "percentage": 74.3, "grade": "4", "created_at": "2026-07-05T10:00:00Z"}, {"assessment_id": 2, "assessment_title": "Лаб. №2", "total_score": 85, "max_score": 100, "percentage": 85.0, "grade": "5", "created_at": "2026-07-07T12:00:00Z"}], "percentage_avg": 79.7, "grade_counts": {"5": 2, "4": 2, "3": 1, "2": 0}}
```

**Ошибки:** `400` (student_name не указан), `404` (студент не найден)

### GET /api/grades/stats/overall

Сводная статистика по всем записям.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `date_from` | `date` | — | С даты |
| `date_to` | `date` | — | По дату |

**200:**
```json
{"total_entries": 120, "total_students": 25, "total_assessments": 6, "percentage_avg": 71.5, "grade_distribution": {"5": 30, "4": 45, "3": 25, "2": 20}, "pass_rate": 83.3, "top_students": [{"student_name": "Иванов И.И.", "percentage_avg": 92.0, "entry_count": 5}, {"student_name": "Петров П.П.", "percentage_avg": 88.5, "entry_count": 5}], "bottom_students": [{"student_name": "Сидоров С.С.", "percentage_avg": 35.0, "entry_count": 4}, {"student_name": "Кузнецов К.К.", "percentage_avg": 42.0, "entry_count": 5}]}
```

> `top_students` — топ-5 по среднему проценту (min 2 работы). `bottom_students` — аналогично снизу.

**Ошибки:** `404` (нет записей)

---

## Отчеты (Reports)

### GET /api/grades/reports/assessment/<id>

Отчет по работе в CSV или JSON.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `format` | `string` | `json` | Формат: `json`, `csv` |
| `sort` | `string` | `student_name` | Сортировка: `student_name`, `percentage`, `grade`, префикс `-` для DESC |

**200 (format=json):**
```json
{"assessment_id": 1, "assessment_title": "Лаб. №1 — Циклы", "generated_at": "2026-07-09T15:00:00Z", "rows": [{"student_name": "Иванов И.И.", "total_score": 52, "max_score": 70, "percentage": 74.3, "grade": "4", "checked_by": "manual", "checked_at": "2026-07-05T10:00:00Z"}, ...], "summary": {"count": 20, "percentage_avg": 69.0, "pass_rate": 85.0}}
```

**200 (format=csv):** `Content-Type: text/csv`
```csv
Студент,Балл,Максимум,Процент,Оценка,Проверил,Дата проверки
Иванов И.И.,52,70,74.3,4,manual,2026-07-05T10:00:00Z
...
```

**Ошибки:** `400` (невалидный format), `404` (нет записей)

### GET /api/grades/reports/student

Отчет по студенту.

| Query-параметр | Тип | Обязательное | Описание |
|----------------|-----|-------------|----------|
| `student_name` | `string` | Да | Имя студента |
| `format` | `string` | Нет | `json` (default), `csv` |

**200 (format=json):**
```json
{"student_name": "Иванов И.И.", "generated_at": "2026-07-09T15:00:00Z", "rows": [{"assessment_id": 1, "assessment_title": "Лаб. №1", "total_score": 52, "max_score": 70, "percentage": 74.3, "grade": "4", "checked_at": "2026-07-05T10:00:00Z"}, ...], "summary": {"entry_count": 5, "percentage_avg": 79.7, "total_score_sum": 398, "max_score_sum": 500}}
```

**Ошибки:** `400` (student_name не указан, невалидный format), `404`

### GET /api/grades/reports/summary

Сводный отчет по всем работам.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `format` | `string` | `json` | `json`, `csv` |
| `date_from` | `date` | — | С даты |
| `date_to` | `date` | — | По дату |

**200 (format=json):**
```json
{"generated_at": "2026-07-09T15:00:00Z", "rows": [{"assessment_id": 1, "assessment_title": "Лаб. №1 — Циклы", "entry_count": 20, "percentage_avg": 69.0, "pass_rate": 85.0}, {"assessment_id": 2, "assessment_title": "Лаб. №2 — Списки", "entry_count": 18, "percentage_avg": 73.5, "pass_rate": 88.9}], "summary": {"total_assessments": 6, "total_entries": 120, "percentage_avg": 71.5, "pass_rate": 83.3}}
```

**Ошибки:** `400` (невалидный format), `404` (нет записей)

---

## Шкалы оценок (Grade Scales)

### GET /api/grades/scales

Список шкал.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `assessment_id` | `int` | — | Фильтр по работе. Без параметра — все шкалы, включая глобальную. |

**200:**
```json
{"global": {"id": 0, "name": "Пятибалльная", "scale_type": "five_point", "rules": [{"id": 1, "min_percentage": 85, "max_percentage": 100, "grade": "5", "sort_order": 0}, {"id": 2, "min_percentage": 65, "max_percentage": 84, "grade": "4", "sort_order": 1}, {"id": 3, "min_percentage": 40, "max_percentage": 64, "grade": "3", "sort_order": 2}, {"id": 4, "min_percentage": 0, "max_percentage": 39, "grade": "2", "sort_order": 3}]}, "custom": [{"id": 2, "assessment_id": 5, "name": "Лаб. №3 — Строгая", "scale_type": "custom", "rules": [{"id": 10, "min_percentage": 90, "max_percentage": 100, "grade": "5", "sort_order": 0}, ...]}]}
```

### POST /api/grades/scales

Создание пользовательской шкалы для конкретной работы.

**Тело:**
```json
{"name": "Лаб. №3 — Строгая", "assessment_id": 5, "rules": [{"min_percentage": 90, "max_percentage": 100, "grade": "5"}, {"min_percentage": 75, "max_percentage": 89, "grade": "4"}, {"min_percentage": 50, "max_percentage": 74, "grade": "3"}, {"min_percentage": 0, "max_percentage": 49, "grade": "2"}]}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `name` | `string` | Да | Название шкалы (3–100) |
| `assessment_id` | `int` | Да | Привязка к работе |
| `rules` | `array` | Да | Правила (1–10 элементов) |
| `rules[].min_percentage` | `int` | Да | Нижняя граница (0–99) |
| `rules[].max_percentage` | `int` | Да | Верхняя граница (1–100) |
| `rules[].grade` | `string` | Да | Оценка (1–20 символов) |

> Диапазоны правил не должны пересекаться и должны покрывать 0–100 без разрывов.

**201:** созданная GradeScaleRule (родительская) с вложенными rules.

**Ошибки:** `400` (пересечение/разрывы диапазонов), `409` (шкала для assessment уже существует)

### GET /api/grades/scales/<id>

Получение шкалы с правилами.

**200:** полная шкала с rules (как элемент `custom[]` в списке). **Ошибки:** `404`

### PUT /api/grades/scales/<id>

Обновление шкалы. `rules` заменяет массив целиком.

**Тело:** `{"name": "...", "rules": [...]}` — все поля опциональны.

**200:** обновленная шкала. **Ошибки:** `400`, `404`

### DELETE /api/grades/scales/<id>

Удаление шкалы. Существующие записи журнала, привязанные к этому assessment, не удаляются и не пересчитываются.

**200:** `{"deleted": true}`. **Ошибки:** `404`

**Ошибки:** `400` (нельзя удалить глобальную шкалу)
