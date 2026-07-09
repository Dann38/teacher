# Этап 03 — MVP: Модуль методических руководств

Цель: Flask-сервис, позволяющий создавать, редактировать и предпросматривать методические руководства с блоковой структурой, CSS-шаблонами, черновиками и AI-генерацией контента.

Статус: **Ожидание**

Спецификации: `materials.md`, `materials-api.md`, `materials-model.md`

## Задачи

### 03.01 — Каркас сервиса, модели и БД
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials.md`, `materials-model.md`
- Критерии:
  - `services/materials/app.py` — Flask-приложение на `MATERIALS_PORT`, `/api/materials/health`
  - `services/materials/requirements.txt` — flask, flask-sqlalchemy, python-dotenv, requests
  - `services/materials/database.py` — SQLAlchemy, SQLite (`MATERIALS_DB_PATH`)
  - `services/materials/models.py` — модели: Material, Block, Draft, Template, Topic (поля, связи, валидация по спецификации)
  - При запуске авто-create_all таблиц
  - `services/materials/Dockerfile` — python:3.12-slim

### 03.02 — API: Материалы (CRUD)
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` раздел «Материалы»
- Критерии:
  - `GET /api/materials` — список, query-фильтры: q, type, topic_id, page/per_page. Ответ: items[], total, page, per_page. `block_count` и `topic_name` через JOIN.
  - `POST /api/materials` — создание, можно с начальными блоками. Валидация title (3–255), type (choices). 201.
  - `GET /api/materials/<id>` — материал с блоками, отсортированными по sort_order. 200/404.
  - `PUT /api/materials/<id>` — обновление метаданных. 200/400/404.
  - `DELETE /api/materials/<id>` — каскадное удаление блоков и черновиков. 200/404.
  - Обработка ошибок в JSON: `{"error": "..."}`

### 03.03 — API: Блоки (CRUD + перестановка)
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` раздел «Блоки»
- Критерии:
  - `GET /api/materials/<id>/blocks` — блоки, сортировка по sort_order
  - `POST /api/materials/<id>/blocks` — создание блока, sort_order в конец если не указан. Валидация: type (choices), content (1–50000). 201.
  - `PUT /api/materials/<id>/blocks/<bid>` — обновление content/meta. 200.
  - `DELETE /api/materials/<id>/blocks/<bid>` — удаление, пересчет sort_order остальных. 200.
  - `PUT /api/materials/<id>/blocks/reorder` — `{"order": [15,12,10]}`, проверка принадлежности всех ID материалу. 200/400.
  - Лимит: 200 блоков на материал (400 при превышении)

### 03.04 — API: Черновики (CRUD)
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` раздел «Черновики»
- Критерии:
  - `GET /api/materials/<id>/drafts` — список, опциональный query `block_id`
  - `POST /api/materials/<id>/drafts` — создание, content (1–10000), block_id опционально. FK проверки. 201.
  - `PUT /api/materials/<id>/drafts/<did>` — обновление content. 200.
  - `DELETE /api/materials/<id>/drafts/<did>` — удаление. 200.
  - Лимит: 50 черновиков на материал (400 при превышении)

### 03.05 — API: Шаблоны и Темы (CRUD)
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` разделы «Шаблоны» и «Темы»
- Критерии:
  - **Templates:** GET (список, фильтр `material_type`), POST (name+material_type уникальны, css 1–50000, 409 при дубликате), GET/<id> (полный CSS), PUT/<id>, DELETE/<id> (NULL FK у материалов)
  - **Topics:** GET (список, `flat=true/false` для иерархии, `material_count`), POST (parent_id, глубина ≤3, 409 name+parent уникально), PUT/<id> (parent_id не меняется), DELETE/<id> (RESTRICT — нельзя при наличии подтем/материалов). `material_count` — вычисляемое поле.
  - Валидация, коды ошибок по спецификации

### 03.06 — API: AI-генерация (текст и диаграммы)
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` раздел «AI-генерация», `.env.template`
- Критерии:
  - `services/materials/ai_client.py` — модуль работы с routerai.ru API (чтение `AI_API_KEY`, `AI_API_URL`, `AI_TEXT_MODEL`, `AI_IMAGE_MODEL` из `.env`)
  - `POST /api/materials/ai/text` — промпт (3–2000 символов) → markdown-текст. Таймаут 60 сек → 504. Ошибка AI API → 502.
  - `POST /api/materials/ai/diagram` — описание → mermaid/image. Таймаут 90 сек → 504. Ошибка AI API → 502.
  - Ответы в формате: `{"content": "...", "block_type": "...", "meta": {...}}`

### 03.07 — API: AI-чат-агент
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` раздел «AI-чат-агент»
- Критерии:
  - `POST /api/materials/<id>/ai/chat` — интерактивный диалог с контекстом материала
  - Контекст: последние 50 блоков материала + история диалога (до 10 сообщений, хранится в `session` Flask)
  - Ответ: `{"reply": "...", "operations": [...]}` — список предлагаемых операций (create_block, update_block, delete_block, reorder, add_assignment)
  - Операции НЕ применяются автоматически — только предложения
  - Таймаут 120 сек → 504. Ошибка AI API → 502.
  - Модель из `.env`: `AI_AGENT_MODEL`

### 03.08 — Веб-интерфейс: редактор методички
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials.md` раздел «MVP: Методичка»
- Критерии:
  - `services/materials/templates/` — Jinja2 шаблоны:
    - `base.html` — общий layout (навигация, скрипты, стили)
    - `index.html` — список материалов, фильтр по типу/теме, кнопка «Создать»
    - `editor.html` — редактор материала: название, тема, шаблон; панель блоков с кнопками «добавить заголовок/текст/диаграмму/задание»; drag-and-drop сортировка блоков (минимальный JS, fetch к API)
    - `preview.html` — предпросмотр с применением CSS-шаблона (блоки рендерятся в `<div class="block-{type}" data-...>`)
  - `services/materials/static/` — `editor.js` (drag-and-drop через SortableJS или нативный DnD API)
  - `services/materials/views.py` — роуты для страниц
  - Все страницы требуют авторизацию через core (редирект на login при 401)

### 03.09 — Seed-данные и интеграция
- Статус: Ожидание
- Роль: worker
- Тип: код
- Критерии:
  - `services/materials/seed.py` — создание дефолтного шаблона «Стандартная методичка» (material_type=method_guide, CSS), темы «Без темы»
  - Запускается при первом старте (если таблицы пусты)
  - Проверка интеграции: core проксирует `/api/materials/*`, материалы видны через `http://localhost:2100/api/materials`
  - `docker compose up --build` поднимает core + materials, все эндпоинты доступны

## Результат этапа

Два контейнера (`core:2100`, `materials:2101`). Преподаватель входит в систему, открывает веб-интерфейс, создает методичку: выбирает тему и шаблон, наполняет блоками (текст, заголовки, диаграммы, задания), перетаскивает их, генерирует текст/диаграммы через AI, ведет черновики, предпросматривает результат с применением CSS-шаблона.

Это и есть MVP v1.
