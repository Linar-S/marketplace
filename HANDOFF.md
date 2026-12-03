# Handoff / История проекта: Marketplace (MVP)

**Дата:** 03.12.2026  
**Рабочая директория:** `./marketplace` (или любая другая, где склонирован репозиторий)  
**Ветка git:** `main` (коммит `ff4702364ead91f9771a45353f30d6f011df25e0`)

---

## 1. Обзор проекта

Интернет-магазин (маркетплейс) с интеграцией 1С. Статус: MVP, каталог товаров работает, auth/корзина/заказы реализованы.

### Технологический стек
| Слой | Инструменты |
|------|-------------|
| Backend | Python 3.14, FastAPI 0.115.6, SQLAlchemy 2.0.36 (async), Alembic 1.14.0, Pydantic v2, PostgreSQL 16, Redis 7 |
| Frontend | Vue 3 (Composition API), Vite, Pinia, Vue Router, Axios |
| Инфраструктура | Docker, Docker Compose |

### Архитектура backend (слоистая)
```
backend/app/
├── api/v1/endpoints/   # auth, cart, catalog, orders, sync
├── services/           # auth, cart, catalog, order
├── crud/               # crud_user, crud_cart, crud_product, crud_order, base
├── models/             # User, Category, Product, Cart, CartItem, Order, OrderItem
├── schemas/            # Pydantic v2 схемы
├── core/               # config.py, database.py, security.py, redis.py
├── integrations/1c/    # client.py, sync.py
└── scripts/seed.py     # Наполнение тестовыми данными
```

## 2. Что уже реализовано (MVP)

- [x] **Каталог товаров**: `Category`, `Product` модели, схемы, CRUD, эндпоинты `/api/v1/catalog/*`
- [x] **JWT-авторизация**: Регистрация (`/auth/register`), логин (`/auth/login`), профиль (`/auth/me`), bcrypt хеширование, PyJWT токены
- [x] **Корзина**: гостевая (Redis, TTL 14 дней, заголовок `X-Cart-Token`), авторизованная (Postgres), эндпоинты `/api/v1/cart/*`
- [x] **Заказы**: модели `Order`, `OrderItem`, схемы, эндпоинты `/api/v1/orders/*`
- [x] **Синхронизация с 1С**: клиент `integrations/1c/client.py`, `sync.py`, эндпоинт `/api/v1/integrations/*`
- [x] **Alembic**: настроен, есть начальная миграция `0001_initial`, `env.py` использует async engine
- [x] **Docker Compose**: `db` (postgres:16), `redis` (redis:7), `backend`, `frontend`
- [x] **Prometheus метрики**: `/metrics` через `prometheus-fastapi-instrumentator`

## 3. Что сделано в этой сессии

### 3.1. Установлены зависимости (backend/requirements.txt)
Установлены все пакеты **кроме** `asyncpg==0.30.0` (требует Microsoft Visual C++ Build Tools). Установлен `asyncpg==0.32.0` (готовое wheel для Windows cp314).

Установленные пакеты: alembic 1.14.0, asyncpg 0.32.0, bcrypt 4.2.1, fastapi 0.115.6, greenlet 3.5.6, httpx 0.28.1, prometheus-fastapi-instrumentator 7.0.2, pydantic-settings 2.7.0, PyJWT 2.10.1, redis 5.2.1, SQLAlchemy 2.1.6, uvicorn 0.54.0

### 3.2. Исправлен путь к `.env` (`backend/app/core/config.py`)
**Было:** `env_file="../.env"` (относительный, зависел от CWD)  
**Стало:** `env_file=str(Path(__file__).resolve().parent.parent.parent.parent / ".env")`  
Теперь резолвится в `<корень репозитория>/.env` независимо от рабочей директории.

### 3.3. Добавлен `JWT_SECRET` в `.env`
Добавлена строка: `JWT_SECRET=change-me-in-production`  
⚠️ В продакшене обязательно сменить на случайную строку.

### 3.4. Проверен Alembic
- `alembic heads` → `0001_initial (head)` ✅
- `alembic history` → `<base> -> 0001_initial (head)` ✅
- `alembic current` / `alembic upgrade head` → **требует запущенной PostgreSQL** (Docker недоступен на текущем ПК)


## 4. Текущее состояние файлов (ключевые изменения)

### Изменённые файлы
| Файл | Изменение |
|------|-----------|
| `backend/app/core/config.py` | Абсолютный путь к `.env` через `Path(__file__)` |
| `.env` (корень проекта) | Добавлен `JWT_SECRET=change-me-in-production` |

### Неизменённые файлы (для справки)
- `backend/alembic/env.py` — уже настроен для async, загружает `Base.metadata`
- `backend/alembic/versions/0001_initial.py` — начальная миграция (таблицы: categories, products, users, carts, cart_items, orders, order_items)
- `backend/alembic.ini` — конфигурация Alembic
- `backend/app/models/__init__.py` — экспортирует все модели + Base
- `backend/app/main.py` — FastAPI приложение, lifespan с `seed_data`

## 5. Инструкции по развёртыванию на другом ПК

### 5.1. Предварительные требования
- Python 3.12+ (в проекте используется 3.14)
- Docker и Docker Compose (рекомендуемый способ запуска БД и Redis)
- Git

### 5.2. Клонирование и настройка
```bash
git clone https://github.com/Linar-S/marketplace.git
cd marketplace
cp .env.example .env   # или использовать существующий .env
# Отредактировать .env при необходимости (JWT_SECRET, DATABASE_URL, и т.д.)
```

### 5.3. Установка зависимостей backend
```bash
cd backend
pip install -r requirements.txt
```
⚠️ Если `asyncpg` не установится (нет Visual C++ Build Tools на Windows), попробуйте:
```bash
pip install asyncpg --only-binary :all:
```
Или установите уже совместимую версию вручную:
```bash
pip install asyncpg==0.32.0
```

### 5.4. Запуск через Docker Compose (рекомендуется)
```bash
cd ./marketplace
docker compose up -d
```
Это поднимет: `db` (postgres:16:5432), `redis` (6379), `backend` (8000), `frontend` (5173).

### 5.5. Запуск backend локально (без Docker)
```bash
cd backend
# Нужны запущенные PostgreSQL (5432) и Redis (6379)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5.6. Alembic миграции
Когда PostgreSQL будет доступна:
```bash
cd backend
alembic current          # проверить текущую ревизию в БД
alembic upgrade head     # применить все миграции
alembic revision --autogenerate -m "описание изменений"  # новая миграция из моделей
alembic stamp head       # если БД уже создана через create_all — пометить как актуальную
```

## 6. Конфигурация (`.env` в корне проекта)

```env
POSTGRES_USER=shop
POSTGRES_PASSWORD=shop
POSTGRES_DB=shop
DATABASE_URL=postgresql+asyncpg://shop:shop@db:5432/shop
REDIS_URL=redis://redis:6379/0
CORS_ORIGINS=http://localhost:5173
JWT_SECRET=change-me-in-production
```

Поля `sync_api_key`, `onec_base_url`, `onec_username`, `onec_password` — для интеграции с 1С (опционально, по умолчанию пустые).

## 7. Известные проблемы и ограничения

| Проблема | Описание | Решение |
|----------|----------|---------|
| Docker недоступен на текущем ПК | Нельзя запустить PostgreSQL/Redis через Docker Compose | Установить PostgreSQL и Redis вручную или на другом ПК |
| `asyncpg==0.30.0` не компилируется на Windows | Требует Visual C++ Build Tools | Использовать `asyncpg==0.32.0` (готовое wheel) или `--only-binary :all:` |
| `create_all` в `main.py` | При старте приложения вызывается `seed_data`, но таблицы не создаются автоматически через Alembic | Перед запуском выполнить `alembic upgrade head` |
| `JWT_SECRET=change-me-in-production` | Дефолтное значение, не для продакшена | Сгенерировать случайный секрет и прописать в `.env` |
| Python 3.14 | Некоторые пакеты могут не иметь готовых wheel для cp314 | Если что-то не устанавливается, попробовать `--only-binary :all:` или другую версию пакета |

## 8. Alembic — состояние и план

### Текущее
- Одна миграция: `0001_initial` (head)
- Таблицы: `categories`, `products`, `users`, `carts`, `cart_items`, `orders`, `order_items`
- `env.py` настроен для async SQLAlchemy, загружает `Base.metadata` из `app.models`

### Что сделать дальше (когда будет БД)
1. Запустить PostgreSQL и Redis (Docker Compose или вручную)
2. `cd backend && alembic upgrade head` — применить миграции
3. Проверить `alembic current` — должно показать `0001_initial`
4. При изменении моделей: `alembic revision --autogenerate -m "..."` → `alembic upgrade head`

## 9. Планы на будущее (ближайшие задачи по `.clinerules`)

1. **JWT-авторизацию доработать** — уже есть register/login/me, можно добавить refresh-токены, вывод пользователя в заказах
2. **Корзину** — гостевая в Redis + авторизованная в Postgres уже реализована, нужно протестировать
3. **Оформление заказов (Orders)** — модели и эндпоинты есть, нужна логика создания заказа из корзины
4. **Интеграция с 1С** — клиент и синхронизация существуют, нужно наладить обмен заказами и товарами
5. **Настроить Alembic полностью** — done (см. раздел 8)
6. **Frontend** — каталог работает, нужно добавить страницы корзины, заказов, авторизации

## 10. Полезные команды

```bash
# В корне проекта
cd ./marketplace

# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
python -m alembic heads
python -m alembic history
python -m alembic current
python -m alembic upgrade head
python -m alembic revision --autogenerate -m "description"

# Docker
docker compose up -d
docker compose down
docker compose logs backend

# Frontend
cd frontend
npm install
npm run dev
```

## 11. Контакты / репозиторий

- **Git:** `origin: https://github.com/Linar-S/marketplace.git`
- **Ветка:** `main`
- **Последний коммит:** `ff4702364ead91f9771a45353f30d6f011df25e0`

## 12. Что передать новой ИИ модели

При продолжении работы передайте этой модели:
1. Этот файл `HANDOFF.md`
2. Файл `.clinerules` (архитектурные правила)
3. Весь код в `backend/` и `frontend/`
4. Файл `.env` (или `.env.example`)
5. Информацию, что Docker пока недоступен, PostgreSQL и Redis нужно поднимать вручную

Последнее действие: исправлен путь к `.env` и добавлен `JWT_SECRET`. Следующим шагом — запустить БД и применить Alembic миграции.

## 13. Запуск в GitHub Codespaces

Проект поддерживает запуск в GitHub Codespaces через конфигурацию Dev Container (`.devcontainer/`).


## 13. Фронтенд (Vue 3 + Vite)

Реализована клиентская часть маркетплейса на Vue 3 с использованием Vite, Pinia и Axios.

### Стек технологий
| Инструмент | Назначение |
|------------|------------|
| Vue 3 | Composition API, script setup |
| Vue Router | Маршрутизация с защитой авторизации |
| Pinia | Глобальное состояние (авторизация, корзина, заказы) |
| Axios | HTTP-запросы к бэкенду |
| Vite | Сборка и dev-сервер |

### Архитектура frontend

```
frontend/src/
├── api/           # Axios клиент + auth/cart/orders API
├── components/ui/ # Button, Input, Card
├── stores/        # Pinia: auth, cart, orders
├── views/         # Страницы: Auth, Cart, Orders, Order, Product, Catalog
├── App.vue        # Каркас с шапкой навигации
└── router/        # Vue Router с Guards (requiresAuth)
```

### Маршрутизация

| Маршрут | Название | Доступность |
|---------|----------|-------------|
| `/` | catalog | Для всех пользователей |
| `/product/:slug` | product | Для всех пользователей |
| `/login` | login | Для всех (регистрация тоже) |
| `/register` | register | Для всех |
| `/profile` | profile | Только авторизованные |
| `/cart` | cart | Для всех (гостевая корзина + авторизованная) |
| `/orders` | orders | Только авторизованные |
| `/orders/:id` | order | Только авторизованные |

### Как запустить фронтенд

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

Фронтенд будет доступен по адресу: http://localhost:5173

### API прокси

Vite проксирует запросы `/api` на бэкенд `http://localhost:8000`.

Примеры запросов из фронтенда:

```javascript
// Из api/catalog.js
getProducts(), getProductBySlug(slug)

// Из api/auth.js
register(data), login(data), me()

// Из api/cart.js
getCart(), addCartItem(productId, quantity), updateCartItem(productId, quantity), removeCartItem(productId)

// Из api/orders.js
getOrders(), getOrder(orderId), checkout()
```

### Доступные страницы для ручного тестирования

| Страница | Адрес | Описание |
|----------|-------|----------|
| Каталог | http://localhost:5173/ | Список товаров с карточками |
| Товар | http://localhost:5173/product/smartphone | Страница товара с кнопкой "В корзину" |
| Вход | http://localhost:5173/login | Форма входа |
| Регистрация | http://localhost:5173/register | Форма регистрации |
| Профиль | http://localhost:5173/profile | Профиль пользователя (только залогиненным) |
| Корзина | http://localhost:5173/cart | Список товаров в корзине |
| Заказы | http://localhost:5173/orders | Мои заказы |
| Оформление заказа | http://localhost:5173/orders/checkout | Создание заказа из корзины |

### Зависимости (добавлены в `frontend/package.json`)

| Пакет | Версия | Назначение |
|-------|--------|------------|
| `axios` | ^1.7.9 | HTTP клиент |
| `pinia` | ^2.3.0 | State management (Store) |
| `vue` | ^3.5.13 | Фреймворк |
| `vue-router` | ^4.5.0 | Навигация |

### Изменения в `.env` (уже есть в репозитории)

В `.env` добавлено:
```
DATABASE_URL=sqlite+aiosqlite:///./marketplace.db
REDIS_URL=redis://localhost:6379/0
CORS_ORIGINS=http://localhost:5173
JWT_SECRET=dev-secret-change-me
```

### Как переключиться с SQLite на PostgreSQL

Верните в `.env` оригинальный URL:
```env
DATABASE_URL=postgresql+asyncpg://shop:shop@db:5432/shop
```
И установите `asyncpg` вместо `aiosqlite`.

### Что входит в конфигурацию

| Файл | Назначение |
|------|------------|
| `.devcontainer/devcontainer.json` | Конфигурация Codespaces: сборка, сервисы, проброс портов, расширения VS Code |
| `.devcontainer/Dockerfile` | Образ с Python 3.14, PostgreSQL клиентом, Redis клиентом, Node.js |
| `.devcontainer/docker-compose.yml` | Сервисы: `db` (Postgres 16), `redis` (Redis 7), `backend` (FastAPI) |
| `.devcontainer/README.md` | Подробная инструкция по быстрому старту |

### Пробрасываемые порты

| Порт | Сервис |
|------|--------|
| 8000 | Backend API |
| 5432 | PostgreSQL |
| 6379 | Redis |
| 5173 | Frontend |

### Быстрый старт

1. Откройте репозиторий на GitHub: `https://github.com/Linar-S/marketplace`
2. Нажмите **Code → Codespaces → Create codespace on main**
3. Дождитесь завершения установки (postCreateCommand установит `pip` и `npm` зависимости)
4. Создайте файл `.env` в корне проекта (пример в `.env.example`):
   ```env
   DATABASE_URL=postgresql+asyncpg://shop:shop@db:5432/shop
   REDIS_URL=redis://redis:6379/0
   CORS_ORIGINS=http://localhost:5173
   JWT_SECRET=dev-secret-change-me
   ```
5. Примените миграции Alembic:
   ```bash
   cd backend
   alembic upgrade head
   ```
6. Backend будет доступен по адресу: `https://<имя-codespace>-8000.app.github.dev`

### Полезные команды в Codespace

```bash
# Backend
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Alembic
alembic heads
alembic current
alembic upgrade head

# Frontend
cd frontend
npm run dev -- --host 0.0.0.0
```

### Ограничения

- `.env` не коммитится (в `.gitignore`) — создайте его вручную
- `JWT_SECRET=dev-secret-change-me` только для разработки, не для продакшена
- `asyncpg==0.32.0` вместо `0.30.0` (совместимость с окружением)