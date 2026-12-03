# Handoff / История проекта: Marketplace (MVP)

**Дата:** 03.12.2026

**Обновлено:** 03.12.2026, 17:12 — локальный запуск проверен

**Рабочая директория:** `./marketplace`

**Ветка git:** `main`

**Последний коммит до сессии:** `09ad058` (`docs: add section 13 about Vue 3 frontend`)

---

## 1. Статус проекта

MVP интернет-магазина с интеграцией 1С. Каталог, JWT-авторизация, корзина и заказы реализованы; авторизация и регистрация починены и покрыты автотестами.

| Что | Состояние |
|-----|-----------|
| Каталог (категории, товары) | Работает |
| Регистрация / вход / профиль | Работает (исправлено в этой сессии) |
| JWT и защищённые эндпоинты | Работает, есть тесты |
| Корзина авторизованного пользователя | Работает, есть тесты |
| Гостевая корзина | Требует Redis (см. раздел 9) |
| Заказы и оформление из корзины | Работает, есть тесты |
| Alembic | Работает на SQLite и PostgreSQL |
| Автотесты | 29 backend + 34 frontend, все зелёные |
| Локальный запуск | Backend `:8000` + Vite `:5173` работают, проверено 03.12.2026 (см. раздел 12) |
| Docker Compose | Настроен на PostgreSQL (не запускался в этой сессии) |

### Стек (фактические версии)

| Слой | Версии |
|------|---------|
| Backend | Python 3.14.10 (локально), FastAPI 0.162.0, SQLAlchemy 2.1.6 (async), Pydantic 2.14.2, Alembic 1.14.0 |
| БД | SQLite (`aiosqlite` 0.22.1) сейчас; PostgreSQL 16 через `asyncpg` 0.32.0 |
| Auth | bcrypt 4.2.1, PyJWT 2.10.1 |
| Метрики | prometheus-client 0.26.0, эндпоинт `/metrics` |
| Кэш | Redis 7 (`redis` 5.2.1) — только гостевая корзина |
| Frontend | Vue 3.5 (Composition API), Vite 6, Pinia 2.3, Vue Router 4.5, Axios 1.x |
| Тесты | backend: стандартный `unittest`; frontend: встроенный `node:test` + `@vue/compiler-sfc` |

---

## 2. Что было сломано и что исправлено в этой сессии

### 2.1. Все API-запросы возвращали 500 (главная причина)

Установленный FastAPI 0.162.0 несовместим с `prometheus-fastapi-instrumentator==7.0.2`: библиотека обращается к `route.path` у внутреннего объекта `_IncludedRouter`, из-за чего падал **любой** запрос (не только auth).

**Решение:** `prometheus-fastapi-instrumentator` удалён. Метрики реализованы в `backend/app/core/metrics.py` на низкоуровневом ASGI-middleware и `prometheus_client`. Это не зависит от внутренностей Starlette/FastAPI и переживает обновления.

- `http_requests_total{method,path,status}`
- `http_request_duration_seconds{method,path}`
- `http_requests_in_progress`
- `/metrics` исключён из собственного учёта, чтобы не засорять метрики.

### 2.2. Backend auth

- `POST /api/v1/auth/register`, `/login`, `GET /me` проверены end-to-end: 201/200, повторный email → 409, неверный пароль/токен → 401, неактивный пользователь → 403.
- Добавлена валидация длины пароля **в байтах** для bcrypt (72 байта). Кириллический пароль из 40 символов — это 80 байт; раньше это давало 500, теперь 422.
- Пароли хешируются bcrypt, в API не возвращаются.

### 2.3. Путь к SQLite зависел от рабочей директории

`sqlite+aiosqlite:///./marketplace.db` создавал разные БД в зависимости от того, откуда запущен uvicorn/alembic. Теперь относительный путь в `DATABASE_URL` резолвится относительно `backend/`, поэтому и приложение, и Alembic, и тесты видят `backend/marketplace.db`. PostgreSQL-URL не меняются.

Дополнительно: для SQLite используется `NullPool` и `timeout=30`, чтобы не делить соединение между event loop'ами и переживать блокировки.

### 2.4. Frontend: причины «не работает вход»

| Проблема | Исправление |
|----------|-------------|
| Axios нигде не добавлял `Authorization` | Request-interceptor в `src/api/client.js` |
| `Input.vue` падал с `ReferenceError: defineRef is not defined` на каждой форме | Заменено на `ref(null)`, добавлены `min/max/step/autocomplete`, числовой `v-model` |
| После перезагрузки страницы пользователь «терялся» | `authStore.ensureSession()` в router guard и `App.vue` |
| `detail` из 422 (массив) выводился как `[object Object]` | `src/utils/errors.js` с разбором строки/массива/сети и переводом типовых auth-ошибок |
| 401 не разлогинивал | Response-interceptor чистит токен и шлёт `auth:unauthorized`; `App.vue` показывает форму входа |
| После логина не переносилась гостевая корзина | `cartStore.mergeGuest()` + `X-Cart-Token` |
| Кнопка «Оформить заказ» ссылалась на несуществующую функцию | Реализован `checkout()` с редиректом на заказ |
| Количество в корзине менялось только локально | `update:model-value` → `cartStore.setQuantity()` |
| На странице товара сравнение `quantity.value` было всегда `undefined` | Исправлено на `quantity` (ref auto-unwrap в шаблоне) |
| `/login` и `/register` были доступны авторизованному | `meta.guestOnly` в router |

### 2.5. Корзина: устаревший ответ после удаления товара

`DELETE /cart/items/{id}` возвращал товар, хотя из БД он уже удалён: SQLAlchemy identity map хранил старую коллекцию. В `crud_cart.get_cart` добавлено `execution_options(populate_existing=True)`, теперь ответ всегда читается из БД.

### 2.6. Docker / PostgreSQL

- `docker-compose.yml` теперь **всегда** передаёт backend контейнеру PostgreSQL-URL (`postgresql+asyncpg://...@db:5432/...`), даже если локальный `.env` указывает на SQLite.
- Healthcheck'и для PostgreSQL и Redis, `depends_on: service_healthy`.
- Vite-прокси читает `VITE_API_PROXY_TARGET`; в Compose это `http://backend:8000` (иначе `localhost` указывал на сам frontend-контейнер).
- `frontend/Dockerfile` переведён на Node 22 и `npm ci`; добавлены `.dockerignore` для обоих сервисов.
- Alembic в Docker запускается автоматически: `alembic upgrade head && uvicorn ...`.

---

## 3. Запуск локально на SQLite (текущий режим)

```bash
cd marketplace/backend
pip install -r requirements.txt
python -m alembic upgrade head        # создаст backend/marketplace.db
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Можно запускать и из корня репозитория:

```bash
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd marketplace/frontend
npm install
npm run dev
```

- API: http://localhost:8000 (Swagger: `/docs`, health: `/health`, метрики: `/metrics`)
- Frontend: http://localhost:5173

Проверка:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/api/v1/catalog/products
```

Если схема БД отсутствует, приложение теперь падает с понятным сообщением: *«Database schema is not initialized. Run `alembic upgrade head`…»*.

### Переменные окружения (`.env` в корне)

```env
DATABASE_URL=sqlite+aiosqlite:///./marketplace.db
REDIS_URL=redis://localhost:6379/0
CORS_ORIGINS=http://localhost:5173
JWT_SECRET=dev-secret-change-me

POSTGRES_USER=shop
POSTGRES_PASSWORD=shop
POSTGRES_DB=shop
```

`JWT_SECRET` обязателен и должен быть заменён в продакшене. Остальные настройки 1С (`sync_api_key`, `onec_base_url`, `onec_username`, `onec_password`) опциональны; при пустом `onec_base_url` заказы сохраняются локально с `onec_status=pending`.

---

## 4. Автотесты

### Backend — 29 тестов

```bash
cd marketplace/backend
python -m unittest discover -s tests -t . -v
```

Покрыто:

- регистрация: успех, хеш пароля, дубликат email (регистронезависимо), 422-валидация (email/пароль/имя/кириллица >72 байт);
- вход: успех, неверный пароль, неизвестный email, неактивный пользователь, регистронезависимый email;
- `/auth/me`: без токена, валидный, битый, просроченный, токен несуществующего пользователя;
- каталог: список, поиск, пагинация, товар по slug, 404, категории;
- корзина: CRUD авторизованного пользователя, нехватка stock, гость без `X-Cart-Token`, битый UUID;
- заказы: пустая корзина, успешное оформление (списание stock, очистка корзины, список/детали), приватность заказов, 401;
- `/health` и `/metrics`.

Каждый тест получает свою in-memory SQLite БД и подменяет `get_db`; реальная `backend/marketplace.db` не затрагивается. 1С принудительно отключена в тестах.

### Frontend — 34 теста

```bash
cd marketplace/frontend
npm test
```

`npm test` = `node --test --test-isolation=none tests`. Покрыто:

- `src/utils/storage.js` — токен и guest-cart-token;
- `src/utils/errors.js` — строковые/массивные ошибки FastAPI, сеть, fallback;
- `src/api/client.js` — Bearer, `X-Cart-Token` только для `/cart`, 401-разлогин, исключение login/register;
- `src/stores/auth.js` — login, register, восстановление сессии, ошибки, logout;
- `src/stores/cart.js` — загрузка, merge гостевой корзины, ошибки;
- компиляция **всех** `.vue` файлов через `@vue/compiler-sfc` (ловит синтаксис шаблонов и `<script setup>`).

> В текущей песочнице нельзя запустить `vite build`/`vite dev`: esbuild порождает дочерний процесс, а песочница блокирует его (`spawn EPERM`). Это ограничение окружения; на обычной машине `npm run build` работает. Компиляция SFC в тестах является заменой проверки сборки.

---

## 5. Переключение на PostgreSQL

### Вариант A. Docker Compose (рекомендуется)

```bash
cd marketplace
cp .env.example .env     # выставить JWT_SECRET
docker compose up -d --build
docker compose logs -f backend
```

Что происходит:

1. `db` (postgres:16-alpine) и `redis` (redis:7-alpine) стартуют с healthcheck'ами;
2. backend получает `DATABASE_URL=postgresql+asyncpg://shop:shop@db:5432/shop` из `environment` в compose;
3. контейнер backend выполняет `alembic upgrade head` и запускает uvicorn;
4. frontend проксирует `/api` на `http://backend:8000`.

Остановка: `docker compose down` (с данными: `docker compose down -v`).

### Вариант B. Локальный PostgreSQL без Docker

```env
DATABASE_URL=postgresql+asyncpg://shop:shop@localhost:5432/shop
```

```bash
cd backend
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

`asyncpg` уже есть в `requirements.txt`; `aiosqlite` можно оставить — он не мешает.

### Alembic

```bash
cd backend
python -m alembic current
python -m alembic upgrade head
python -m alembic revision --autogenerate -m "описание"
```

`alembic/env.py` включает `render_as_batch=True`, поэтому будущие миграции с изменением колонок корректно работают и на SQLite.

---

## 6. Структура проекта

```
backend/app/
├── api/v1/endpoints/   # auth, cart, catalog, orders, sync
├── services/           # auth, cart, catalog, order
├── crud/               # crud_user, crud_cart, crud_product, crud_order, base
├── models/             # User, Category, Product, Cart, CartItem, Order, OrderItem
├── schemas/            # Pydantic v2
├── core/               # config, database, security, redis, metrics
├── integrations/1c/    # client.py, sync.py
└── scripts/seed.py     # тестовые категории/товары

backend/tests/          # unittest: base.py, test_auth.py, test_catalog.py, test_cart_orders.py
backend/alembic/        # env.py + versions/0001_initial.py

frontend/src/
├── api/                # client.js + auth/cart/orders/catalog
├── stores/             # auth, cart, orders (Pinia)
├── views/              # Auth, Catalog, Product, Cart, Orders, Order
├── components/ui/      # Button, Input, Card
├── utils/              # storage.js, errors.js
├── router/             # guard: ensureSession + requiresAuth/guestOnly
└── App.vue
frontend/tests/         # node:test: storage, errors, client, stores, SFC-компиляция
```

### Роутинг frontend

| Маршрут | Доступ |
|---------|--------|
| `/`, `/product/:slug`, `/cart` | всем |
| `/login`, `/register` | только гостям |
| `/profile`, `/orders`, `/orders/:id` | только авторизованным |

При 401 на защищённом маршруте пользователь возвращается на `/login?redirect=...`.

### Auth API

| Метод | Путь | Ответ |
|-------|------|-------|
| POST | `/api/v1/auth/register` | `201 {access_token, token_type}` |
| POST | `/api/v1/auth/login` | `200 {access_token, token_type}` |
| GET | `/api/v1/auth/me` | `200 {id, email, full_name}` |

Токен — JWT HS256, `sub` = id пользователя, срок жизни 60 минут (`ACCESS_TOKEN_EXPIRE_MINUTES`).

---

## 7. Ручной чек-лист проверки

1. Открыть http://localhost:5173/register, создать аккаунт → должен произойти автоматический вход и редирект в каталог.
2. Обновить страницу → пользователь остаётся в системе (шапка показывает «Профиль»/«Заказы»).
3. `/profile` → имя и email пользователя.
4. «Выйти» → шапка снова показывает «Войти»/«Регистрация».
5. Войти с неверным паролем → «Неверный email или пароль», без разлогина.
6. Зарегистрировать тот же email → «Аккаунт с таким email уже существует».
7. Короткий пароль / некорректный email → понятное сообщение валидации.
8. Добавить товар в корзину, изменить количество, удалить → список и сумма обновляются.
9. Оформить заказ → создаётся заказ, корзина пустеет, остаток товара уменьшается.
10. `/orders` → список заказов; чужой заказ по id → 404.

Для гостевой корзины нужен Redis (см. ниже); авторизованная корзина работает без него.

---

## 8. Известные ограничения

| Ограничение | Детали / решение |
|-------------|------------------|
| Гостевая корзина требует Redis | Без Redis запросы гостя к `/cart` возвращают 503 `Cart storage is unavailable`. Авторизованная корзина хранится в основной БД. Для локальной работы: `docker run -p 6379:6379 redis:7-alpine` |
| Нет refresh-токенов | Только access-токен на 60 минут; по истечении — повторный вход |
| `JWT_SECRET` по умолчанию dev-only | Обязательно заменить в продакшене |
| 1С не настроена | Заказы сохраняются локально, `onec_status=pending`; синхронизация — при заполнении переменных 1С |
| Docker не запускался в этой сессии | Конфигурация проверена статически; первый запуск стоит проверить `docker compose logs` |
| `vite build/dev` в песочнице DSH | Запуск Vite требует полного доступа (esbuild порождает процесс, песочница блокирует `spawn EPERM`). На обычной машине `npm run dev` / `npm run build` работают штатно |
| Python 3.14 на Windows | `asyncpg` ставится колёсами 0.32.0; в Docker используется Python 3.12 |

---

## 9. Полезные команды

```bash
# Backend
cd backend
pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
python -m unittest discover -s tests -t . -v

# Frontend
cd frontend
npm install
npm run dev
npm test

# Docker
docker compose up -d --build
docker compose logs -f backend
docker compose exec backend alembic current
docker compose down

# SQLite (быстрый просмотр)
python -c "import sqlite3; c=sqlite3.connect('backend/marketplace.db'); print(c.execute('select id,email from users').fetchall())"
```

---

## 10. Ближайшие задачи

1. **Закоммитить текущие изменения** — сейчас всё лежит в рабочем дереве (см. раздел 11), коммита не было.
2. **Поднять Redis** и проверить гостевую корзину: `docker run --rm -p 6379:6379 redis:7-alpine`. Без Redis анонимные `/cart` и `/cart/merge` дают 503 — это ожидаемо, авторизованная корзина работает.
3. **Проверить сценарий в браузере** по чек-листу из раздела 7 (регистрация, вход, профиль, корзина, checkout).
4. **Проверить Docker + PostgreSQL** на машине с Docker: `docker compose up -d --build`, затем `docker compose logs -f backend`.
5. Refresh-токены или продление сессии; хранение токена в httpOnly cookie (сейчас localStorage).
6. Гостевая корзина без Redis (SQLite/Postgres) или fallback, чтобы не требовать Redis локально.
7. UI повторной синхронизации заказа с 1С (`POST /orders/{id}/sync` уже есть).
8. Админка каталога/заказов.
9. CI: `unittest` + `node --test` + сборка фронтенда; прогон на PostgreSQL.
10. Production-сборка frontend (nginx) вместо `vite dev` в Docker.
11. Расширение тестов: merge гостевой корзины при логине (с Redis), синхронизация 1С, миграции Alembic.

---

## 11. Git

- `origin: https://github.com/Linar-S/marketplace.git`
- Ветка: `main`
- Последний коммит: `09ad058` (`docs: add section 13 about Vue 3 frontend`)
- **Всё, что сделано в этой сессии, не закоммичено.** Рабочее дерево содержит изменения из разделов 2–12.

### Новые файлы

| Файл | Назначение |
|------|------------|
| `backend/app/core/metrics.py` | Prometheus-метрики на ASGI-middleware |
| `backend/tests/` | 29 автотестов (base, auth, catalog, cart/orders) |
| `backend/.dockerignore` | исключения для Docker-сборки |
| `frontend/src/utils/storage.js` | токен + guest-cart-token в localStorage |
| `frontend/src/utils/errors.js` | разбор ошибок FastAPI/Pydantic |
| `frontend/tests/` | 34 автотеста (storage, errors, client, stores, SFC) |
| `frontend/.dockerignore` | исключения для Docker-сборки |

### Изменённые файлы

- **Backend:** `app/main.py`, `app/core/config.py`, `app/core/database.py`, `app/crud/crud_cart.py`, `app/schemas/user.py`, `requirements.txt`, `alembic/env.py`, `Dockerfile`.
- **Frontend:** `src/App.vue`, `src/router/index.js`, `src/api/{client,auth,cart,catalog,orders}.js`, `src/stores/{auth,cart,orders}.js`, `src/components/ui/{Button,Input}.vue`, `src/views/Auth/{Login,Register}View.vue`, `src/views/Cart/CartView.vue`, `src/views/Orders/OrdersView.vue`, `src/views/Product/ProductView.vue`, `vite.config.js`, `Dockerfile`, `package.json`.
- **Инфраструктура/доки:** `docker-compose.yml`, `.env.example`, `HANDOFF.md`.

### Удалено

- `backend/app/api/v1/endpoints/oreders.py` — пустой файл с опечаткой в имени, нигде не использовался.

### Перед коммитом

- `git status` не должен содержать `backend/marketplace.db`, `.env`, `node_modules`, `__pycache__`.
- В рабочем дереве есть посторонние untracked-элементы, которые **не относятся к изменениям проекта**: `.dsh-code-index/` (индекс среды) и корневой `package-lock.json`. Их не добавлять.
- В `backend/marketplace.db` остались данные ручной проверки пользователя (`test@test.ru`, 4 заказа) — это локальная БД, она не коммитится.

---

## 12. Состояние на момент передачи (03.12.2026, 17:12)

### Что запущено

| Сервис | Команда | Адрес | Статус |
|--------|---------|-------|--------|
| Backend | `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` из `backend/` | http://127.0.0.1:8000 | работает |
| Frontend | `npm run dev` из `frontend/` | http://localhost:5173 | работает (Vite 6.4.6) |

Проверено вручную:

- `GET /health` → `200 {"status":"ok"}`
- `GET /api/v1/catalog/products` → `200`, 3 товара
- `GET http://localhost:5173/` → `200`
- `GET http://localhost:5173/api/v1/catalog/products` (Vite-прокси) → `200`
- регистрация → `201`, `GET /auth/me` → `200`, повторный вход → `200` — через прокси фронтенда
- при живом фронтенде работает HMR Vite: правки в `frontend/src` подхватываются без перезапуска

### База данных

`backend/marketplace.db` (SQLite), миграция `0001_initial (head)`.

| Таблица | Содержимое |
|---------|------------|
| categories | 2 |
| products | 3 (остатки уменьшены тестовыми заказами) |
| users | 1: `test@test.ru` (Linar S) |
| orders | 4 |
| cart_items / carts | пусто |

**Не удалять пользователя и заказы без необходимости** — это данные ручного тестирования. Если нужна чистая БД:

```powershell
cd backend
Remove-Item marketplace.db   # если нужна чистая БД
python -m alembic upgrade head
```

### Как остановить и перезапустить

В обычном терминале — `Ctrl+C`. В текущей сессии DSH оба процесса запущены как фоновые задачи; их можно остановить по портам:

```powershell
# найти PID и остановить (Windows)
Get-NetTCPConnection -LocalPort 8000,5173 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess }
```

Перезапуск:

```powershell
# Backend (терминал 1)
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Frontend (терминал 2)
cd frontend
npm run dev
```

> В песочнице DSH для Vite нужен полный доступ (иначе esbuild падает с `spawn EPERM`). На обычной машине это не требуется.

### Если хочешь продолжить с этого места

1. Открой http://localhost:5173/register и пройди чек-лист из раздела 7.
2. Проверь гостевую корзину — сейчас она даёт 503, потому что Redis не запущен:
   ```bash
   docker run --rm -p 6379:6379 redis:7-alpine
   ```
   После этого `GET /cart` с `X-Cart-Token` и `POST /cart/merge` должны работать.
3. Посмотри логи backend: в них видно все запросы фронтенда и статусы (удобно ловить 500/503).
4. Закоммить изменения (раздел 11), затем переходи к задачам из раздела 10.
5. Docker/PostgreSQL проверять на машине с Docker: `docker compose up -d --build` (в этой сессии Docker CLI недоступен).

### Быстрые проверки состояния

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/catalog/products
curl http://localhost:5173/api/v1/catalog/products
curl http://127.0.0.1:8000/metrics
```

```bash
cd backend
python -m unittest discover -s tests -t . -v   # 29 тестов
cd ../frontend
npm test                                        # 34 теста
```
