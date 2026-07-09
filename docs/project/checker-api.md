# Спецификация API — Проверка работ

> Все эндпоинты требуют заголовок `Authorization: Bearer <token>`. Ошибка 401 — для всех при отсутствии/невалидности токена.

---

## Конфигурации проверки (Assessments)

### GET /api/checker/assessments

Список конфигураций проверки.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `q` | `string` | — | Поиск по title |
| `material_id` | `int` | — | Фильтр по материалу |
| `page` | `int` | `1` | Страница |
| `per_page` | `int` | `20` | На странице (max 50) |

**200:**
```json
{"items": [{"id": 1, "material_id": 5, "title": "Лаб. №1 — Циклы", "task_count": 4, "max_score": 60, "submission_count": 12, "updated_at": "..."}], "total": 10, "page": 1, "per_page": 20}
```

### POST /api/checker/assessments

Создание конфигурации проверки из материала. Сервис читает материал через `materials`, находит блоки `assignment` и создает `AssessmentTask` для каждого.

**Тело:**
```json
{"material_id": 5, "title": "Лаб. №1 — Циклы", "description": "Проверка лабораторной работы по циклам", "overall_criteria": [{"name": "Оформление", "max_points": 5, "description": "Аккуратность кода, комментарии"}, {"name": "Сроки", "max_points": 5, "description": "Сдано вовремя"}]}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `material_id` | `int` | Да | ID материала из materials |
| `title` | `string` | Да | 3–255 символов |
| `description` | `string` | Нет | Описание |
| `overall_criteria` | `array` | Нет | Общие критерии (вне заданий) |

**201:** созданный Assessment с задачами.
```json
{"id": 1, "material_id": 5, "title": "...", "description": "...", "overall_criteria": [...], "tasks": [{"id": 10, "block_id": 42, "title": "Задание 1", "max_points": 15, "check_type": "manual", "expected_output": null, "criteria": null, "sort_order": 0}], "task_count": 4, "overall_max": 10, "max_score": 70, "created_at": "..."}
```
> `overall_max` — сумма баллов общих критериев. `max_score` = сумма баллов всех заданий + overall_max.

**Ошибки:** `400` (материал не найден или нет блоков assignment), `409` (для материала уже есть Assessment)

### GET /api/checker/assessments/<id>

Конфигурация с заданиями.

**200:** полный Assessment с tasks (как в 201). **Ошибки:** `404`

### PUT /api/checker/assessments/<id>

Обновление метаданных и общих критериев.

**Тело:**
```json
{"title": "...", "description": "...", "overall_criteria": [...]}
```
> `overall_criteria` заменяет массив целиком. `overall_max` пересчитывается.

**200:** обновленный Assessment (без tasks). **Ошибки:** `400`, `404`

### DELETE /api/checker/assessments/<id>

Удаление конфигурации. Запрещено, если есть работы (submissions).

**200:** `{"deleted": true}`. **Ошибки:** `400` (есть работы), `404`

---

## Задания внутри проверки (Assessment Tasks)

### PUT /api/checker/assessments/<id>/tasks/<tid>

Настройка задания: тип проверки, эталонный ответ, критерии.

**Тело:**
```json
{"check_type": "output_compare", "expected_output": "Hello, World!\nResult: 42", "criteria": [{"name": "Корректный вывод", "max_points": 10, "description": "Программа выводит ожидаемый результат"}, {"name": "Обработка ошибок", "max_points": 5, "description": "Код не падает на невалидном вводе"}], "max_points": 15}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `check_type` | `string` | Нет | Тип проверки |
| `expected_output` | `string/text` | Нет | Эталонный ответ/вывод |
| `criteria` | `array` | Нет | Критерии (1–10, заменяет массив) |
| `max_points` | `int` | Нет | Максимальный балл |

**200:** обновленный AssessmentTask. **Ошибки:** `400`, `404`

### POST /api/checker/assessments/<id>/tasks/generate

AI-генерация критериев для заданий на основе текста из блоков материала.

**Тело:**
```json
{"task_ids": [10, 11]}
```
> `task_ids` — какие задания обработать. Если не указано — все задания без критериев.

**200:**
```json
{"generated": [{"task_id": 10, "criteria": [{"name": "...", "max_points": 10, "description": "..."}]}], "failed": []}
```

**Ошибки:** `400` (нет заданий), `502` (AI error), `504` (таймаут 60 сек)

---

## Работы (Submissions)

### GET /api/checker/submissions

Список работ.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `q` | `string` | — | Поиск по student_name |
| `assessment_id` | `int` | — | Фильтр по конфигурации |
| `status` | `string` | — | Фильтр: `pending`, `checking`, `checked` |
| `page` | `int` | `1` | Страница |
| `per_page` | `int` | `20` | На странице (max 50) |

**200:**
```json
{"items": [{"id": 1, "assessment_id": 1, "assessment_title": "Лаб. №1", "student_name": "Иванов И.И.", "status": "checked", "file_count": 2, "has_result": true, "created_at": "..."}], "total": 42, "page": 1, "per_page": 20}
```

### POST /api/checker/submissions

Загрузка работы. Файлы передаются как массив ID из storage (файлы должны быть предварительно загружены в storage).

**Тело:**
```json
{"assessment_id": 1, "student_name": "Петров П.П.", "files": [{"storage_id": "uuid-1", "name": "lab1.zip", "type": "zip", "size": 2048000}, {"storage_id": "uuid-2", "name": "report.docx", "type": "docx", "size": 512000}]}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `assessment_id` | `int` | Да | Конфигурация проверки |
| `student_name` | `string` | Да | 2–200 символов |
| `files` | `array` | Да | 1–20 файлов |
| `files[].storage_id` | `string` | Да | ID файла в storage |
| `files[].name` | `string` | Да | Оригинальное имя |
| `files[].type` | `string` | Да | `zip`, `docx`, `pdf`, `ipynb`, `py`, `txt`, `other` |
| `files[].size` | `int` | Да | Размер в байтах |

**201:** созданный Submission.
```json
{"id": 1, "assessment_id": 1, "student_name": "...", "files": [...], "status": "pending", "created_at": "..."}
```

**Ошибки:** `400` (нет файлов, > 20 файлов, суммарно > 100 МБ), `404` (assessment)

### GET /api/checker/submissions/<id>

Получение работы с файлами, комментариями и последним результатом.

**200:**
```json
{"id": 1, "assessment_id": 1, "student_name": "...", "files": [{"storage_id": "uuid-1", "name": "lab1.zip", "type": "zip", "size": 2048000, "download_url": "/api/storage/files/uuid-1/download"}], "status": "checked", "last_result": {"id": 3, "task_scores": [...], "total_score": 52, "max_score": 70, ...}, "comments": [...], "created_at": "..."}
```
> `download_url` — ссылка на скачивание через storage. `last_result` — null если нет.

**Ошибки:** `404`

### DELETE /api/checker/submissions/<id>

Удаление работы, комментариев и результатов. Файлы в storage не удаляются.

**200:** `{"deleted": true}`. **Ошибки:** `404`

---

## Комментарии (Comments)

### GET /api/checker/submissions/<id>/comments

Список комментариев к работе.

| Query-параметр | Тип | По умолчанию | Описание |
|----------------|-----|-------------|----------|
| `task_id` | `int` | — | Фильтр по заданию (без — все) |

**200:**
```json
{"items": [{"id": 1, "assessment_task_id": 10, "author": "teacher", "text": "Здесь ошибка в условии цикла", "file_reference": "lab1/main.py", "position": {"line": 15, "column": 1}, "created_at": "..."}]}
```

### POST /api/checker/submissions/<id>/comments

Оставить комментарий.

**Тело:**
```json
{"text": "Здесь ошибка: вместо `<=` нужно `<`", "assessment_task_id": 10, "file_reference": "lab1/main.py", "position": {"line": 15, "column": 1, "end_line": 15, "end_column": 20}}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `text` | `string` | Да | Текст (1–5000) |
| `assessment_task_id` | `int` | Нет | Привязка к заданию |
| `file_reference` | `string` | Нет | Имя файла |
| `position` | `object` | Нет | Позиция: `{line, column, end_line, end_column}` |

**201:** созданный Comment. **Ошибки:** `400`, `404` (работа/задание)

---

## Проверка (Checking)

### POST /api/checker/submissions/<id>/check

Сохранение результата ручной проверки.

**Тело:**
```json
{"task_scores": [{"assessment_task_id": 10, "score": 12, "max_points": 15, "comment": "Хорошо, но есть недочет"}], "overall_score": 7, "overall_max": 10, "feedback": "В целом работа хорошая. Обрати внимание на оформление."}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `task_scores` | `array` | Да | Баллы по заданиям |
| `task_scores[].assessment_task_id` | `int` | Да | ID задания |
| `task_scores[].score` | `int` | Да | Балл (0 – max_points) |
| `task_scores[].max_points` | `int` | Да | Макс. балл |
| `task_scores[].comment` | `string` | Нет | Комментарий |
| `overall_score` | `int` | Да | Общий балл |
| `overall_max` | `int` | Да | Макс. общий балл |
| `feedback` | `string` | Нет | Итоговый отзыв |

**200:**
```json
{"id": 3, "submission_id": 1, "task_scores": [...], "overall_score": 7, "overall_max": 10, "total_score": 52, "max_score": 70, "feedback": "...", "checked_by": "manual", "created_at": "..."}
```
> `total_score` = sum(task_scores.score) + overall_score. Статус работы → `checked`.

**Ошибки:** `400` (не все задания оценены), `404`

### GET /api/checker/submissions/<id>/result

Последний результат проверки.

**200:** полный CheckResult (как в ответе `POST .../check`). `null` если проверки не было.

**Ошибки:** `404` (работа)

### POST /api/checker/submissions/<id>/ai-check

AI-проверка работы. Отправляет контекст: текст заданий, критерии, эталоны и содержимое файлов работы.

**Тело (опционально):**
```json
{"custom_instruction": "Проверь строго по критериям. Снижай баллы за неработающий код."}
```

**202:**
```json
{"submission_id": 1, "status": "checking", "message": "AI-проверка запущена"}
```
> Асинхронная операция. Результат сохраняется в CheckResult с `checked_by=ai`. Статус → `checking` → `checked`.

**Ошибки:** `400` (уже проверяется), `404`, `502` (AI error), `504` (таймаут 180 сек)

---

## Инструменты (Tools)

### POST /api/checker/tools/plagiarism

Проверка фрагмента текста на заимствования среди работ в рамках того же assessment.

**Тело:**
```json
{"assessment_id": 1, "text": "def factorial(n):\n    return 1 if n <= 1 else n * factorial(n-1)", "exclude_submission_id": 5}
```

| Поле | Тип | Обязательное | Описание |
|------|-----|-------------|----------|
| `assessment_id` | `int` | Да | В рамках какой проверки искать |
| `text` | `string` | Да | Фрагмент для поиска (50–5000 символов) |
| `exclude_submission_id` | `int` | Нет | Исключить свою работу |

**200:**
```json
{"matches": [{"submission_id": 3, "student_name": "Сидоров С.С.", "file_name": "lab1/task1.py", "similarity": 0.87, "matched_text": "def factorial..."}], "total_compared": 11}
```

### POST /api/checker/tools/ocr

Распознавание текста из изображения (скриншот терминала, фото).

**Тело:**
```json
{"storage_id": "uuid-3", "language": "rus+eng"}
```

**200:**
```json
{"text": ">>> python main.py\nHello, World!\nResult: 42\n>>>", "confidence": 0.95}
```

**Ошибки:** `400` (не изображение), `502` (AI error)

> Расширение: новые инструменты добавляются как `POST /api/checker/tools/<name>` с обработчиком в `tools/`.
