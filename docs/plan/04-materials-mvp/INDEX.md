# Этап 04 — MVP: Модуль методических руководств

Цель: Flask-сервис с бизнес-логикой учебных материалов и AI-генерацией. Без своей БД — все данные через storage.

Статус: **Ожидание**

Спецификации: `materials.md`, `materials-api.md`, `materials-model.md`
ADR: `001-service-architecture.md`, `002-database-migrations.md`
Зависимость: этап 02 (storage), этап 03 (core)

## Задачи

### 04.01 — Каркас сервиса и Docker
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials.md`
- Критерии:
  - `services/materials/app.py` — Flask-приложение на `MATERIALS_PORT`, `/api/materials/health`
  - `services/materials/requirements.txt` — flask, python-dotenv, requests
  - **Нет:** SQLAlchemy, flask-migrate, alembic, models.py, database.py (materials stateless)
  - `services/materials/Dockerfile` — python:3.12-slim, CMD: `flask run --host=0.0.0.0 --port=${MATERIALS_PORT}`

### 04.02 — Storage-клиент
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials.md`, `storage-api.md`
- Критерии:
  - `services/materials/storage_client.py` — HTTP-клиент для вызовов storage data API
  - Методы для всех сущностей: `list_materials(filters)`, `create_material(data)`, `get_material(id)`, `update_material(id, data)`, `delete_material(id)`
  - `list_blocks(material_id)`, `create_block(material_id, data)`, `update_block(mid, bid, data)`, `delete_block(mid, bid)`, `reorder_blocks(mid, order)`
  - `list_drafts(material_id, block_id?)`, `create_draft(material_id, data)`, `update_draft(mid, did, data)`, `delete_draft(mid, did)`
  - `list_templates(material_type?)`, `create_template(data)`, `get_template(id)`, `update_template(id, data)`, `delete_template(id)`
  - `list_topics(flat?)`, `create_topic(data)`, `update_topic(id, data)`, `delete_topic(id)`
  - Адрес storage из `.env`: `STORAGE_HOST`, `STORAGE_PORT`. Таймаут 5 сек.

### 04.03 — API: Материалы (CRUD + бизнес-логика)
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` раздел «Материалы»
- Критерии:
  - Каждый эндпоинт реализует бизнес-логику и делегирует CRUD в `storage_client`:
    - `GET /api/materials` — фильтры (q, type, topic_id, page/per_page), вызов `storage_client.list_materials()`, добавление `block_count` и `topic_name` через доп. запросы к storage
    - `POST /api/materials` — валидация title (3–255), type (choices), опционально начальные блоки. Вызов `storage_client.create_material()` → `create_block()` для каждого блока. 201.
    - `GET /api/materials/<id>` — вызов `storage_client.get_material(id)` + `list_blocks(mid)`. 200/404.
    - `PUT /api/materials/<id>` — обновление метаданных. 200/400/404.
    - `DELETE /api/materials/<id>` — каскадное удаление (storage сам удалит блоки и черновики через FK CASCADE). 200/404.
  - Ошибки в JSON: `{"error": "..."}`. 502 если storage недоступен.

### 04.04 — API: Блоки (CRUD + перестановка)
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` раздел «Блоки»
- Критерии:
  - Эндпоинты с бизнес-валидацией + делегирование в storage_client:
    - `GET /api/materials/<id>/blocks` — `storage_client.list_blocks(mid)`
    - `POST /api/materials/<id>/blocks` — валидация type, content (1–50000), лимит 200 блоков. Вызов `storage_client.create_block(mid, data)`. 201.
    - `PUT /api/materials/<id>/blocks/<bid>` — `storage_client.update_block(mid, bid, data)`. 200.
    - `DELETE /api/materials/<id>/blocks/<bid>` — `storage_client.delete_block(mid, bid)`. 200.
    - `PUT /api/materials/<id>/blocks/reorder` — проверка принадлежности ID материалу, `storage_client.reorder_blocks(mid, order)`. 200/400.
  - Лимит 200 блоков — проверяется на стороне materials перед созданием

### 04.05 — API: Черновики, Темы, Шаблоны (CRUD)
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` разделы «Черновики», «Темы», «Шаблоны»
- Критерии:
  - **Drafts:** CRUD через storage_client. Лимит 50 черновиков на материал (проверка в materials). Валидация content (1–10000).
  - **Topics:** CRUD через storage_client. Бизнес-правило: запрет удаления при наличии подтем или материалов (materials проверяет через доп. запросы к storage перед DELETE). `flat=false` — client-side сборка иерархии из flat-списка. Глубина ≤3.
  - **Templates:** CRUD через storage_client. Уникальность name+material_type (storage возвращает 409 при нарушении). CSS (1–50000).
  - Валидация, коды ошибок по спецификации

### 04.06 — API: AI-генерация (текст, диаграммы, чат-агент)
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials-api.md` раздел «AI-генерация»
- Критерии:
  - `services/materials/ai_client.py` — клиент routerai.ru (AI_API_KEY, AI_API_URL, модели из `.env`)
  - `POST /api/materials/ai/text` — промпт (3–2000) → markdown. Таймаут 60 сек → 504. Ошибка AI API → 502.
  - `POST /api/materials/ai/diagram` — описание → mermaid/image. Таймаут 90 сек.
  - `POST /api/materials/<id>/ai/chat` — контекст: последние 50 блоков (запрос к storage) + история (Flask session, до 10 сообщений). Ответ: `{"reply", "operations": [...]}`. Операции не применяются автоматически. Таймаут 120 сек.

### 04.07 — Веб-интерфейс: редактор методички
- Статус: Ожидание
- Роль: worker
- Тип: код
- Контекст: `materials.md` раздел «MVP: Методичка»
- Критерии:
  - `services/materials/templates/` — Jinja2:
    - `base.html` — общий layout
    - `index.html` — список материалов, фильтр, кнопка «Создать»
    - `editor.html` — редактор: поля title/type/topic/template, панель блоков (добавить/удалить/изменить), drag-and-drop сортировка
    - `preview.html` — предпросмотр с CSS-шаблоном (`<div class="block-{type}" data-...>`)
  - `services/materials/static/editor.js` — fetch к API, drag-and-drop
  - `services/materials/views.py` — роуты страниц
  - Страницы доступны через core (проксирование)

### 04.08 — Интеграция: полный цикл
- Статус: Ожидание
- Роль: worker
- Тип: код
- Критерии:
  - `docker compose up --build` — запуск storage + core + materials
  - Порядок: storage → core + materials (depends_on storage)
  - Проверка: `POST /api/auth/login` → токен → `POST /api/materials {"title":"Тест","type":"method_guide"}` → 201
  - Веб-интерфейс открывается через core: `http://localhost:2100/materials/`
  - Миграции выполняются автоматически (storage), seed-данные созданы

## Результат этапа

Три контейнера: `storage:2103` (данные+файлы), `core:2100` (auth+шлюз), `materials:2101` (бизнес-логика+AI+UI). Преподаватель входит, создает методичку из блоков через веб-интерфейс, генерирует контент через AI. Все данные — в storage.

Это и есть MVP v1.
