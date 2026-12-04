# Handoff / История проекта: Marketplace (MVP)

**Дата:** 04.12.2026

**Обновлено:** 04.12.2026, 13:05 — добавлен микросервис PayTest API, заказ создаётся после оплаты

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
| Заказы | Создаются только после подтверждения оплаты (PayTest API) |
| Оплата | PayTest API: страница карты, Luhn-валидация, подтверждение, webhook |
| Alembic | Работает на SQLite и PostgreSQL, ревизия `0002_payments` |
| Автотесты | 39 backend + 22 PayTest + 37 frontend, все зелёные |
| Локальный запуск | Backend `:8000` + PayTest `:8100` + Vite `:5173` работают |
| Docker Compose | Настроен на PostgreSQL + PayTest (не запускался в этой сессии) |

### Стек (фактические версии)

| Слой | Версии |
|------|---------|
| Backend | Python 3.14.10 (локально), FastAPI 0.162.0, SQLAlchemy 2.1.6 (async), Pydantic 2.14.2, Alembic 1.14.0 |
| БД | SQLite (`aiosqlite` 0.22.1) сейчас; PostgreSQL 16 через `asyncpg` 0.32.0 |
| Auth | bcrypt 4.2.1, PyJWT 2.10.1 |
| Метрики | prometheus-client 0.26.0, эндпоинт `/metrics` |
| Кэш | Redis 7 (`redis` 5.2.1) — только гостевая корзина |
| Frontend | Vue 3.5 (Composition API), Vite 6, Pinia 2.3, Vue Router 4.5, Axios 1.x |
| PayTest API | Python 3.12/3.14, FastAPI, SQLite (stdlib), HTML + Vanilla JS |
| Тесты | backend/PayTest: стандартный `unittest`; frontend: встроенный `node:test` + `@vue/compiler-sfc` |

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
| Кнопка «Оформить заказ» ссылалась на несуществующую функцию | Заменена на `startCheckout()`: создаёт платёжную сессию и переходит на страницу PayTest |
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

### 2.7. PayTest API и оплата заказа (04.12.2026)

Добавлен отдельный микросервис `paytest/` («PayTest API») с собственным простым фронтендом и SQLite-хранилищем:

- `POST /orders/checkout` больше **не создаёт заказ**. Он проверяет корзину и остатки, создаёт платёжную сессию в PayTest и возвращает `{payment_id, checkout_url, amount, currency}`; корзина остаётся нетронутой.
- Пользователь переходит на `checkout_url` (`http://localhost:8100/pay/{id}`), вводит карту; страница и API валидируют номер (13–19 цифр + Луна), срок действия и CVV.
- После подтверждения PayTest вызывает `POST /api/v1/payments/webhook` маркетплейса с общим ключом. Маркетплейс **перепроверяет** платёж через `GET /api/payments/{id}` PayTest, сверяет сумму со своей записью и только затем создаёт заказ, списывает остатки и очищает корзину.
- Webhook идемпотентен: повторный вызов возвращает тот же заказ.
- Тестовые карты: `4242 4242 4242 4242` — успех, `4242 4242 4242 0000` — отказ (корзина сохраняется, заказ не создаётся).
- Количество товара по умолчанию при добавлении в корзину — ровно **1** (и на странице товара, и в `cartStore.addItem`); в `ProductView` количество ограничивается остатком.
- Новая таблица `payments` (миграция `0002_payments`) хранит платёжные сессии, их статус и связь с заказом.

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

PayTest API (обязателен для оформления заказа):

```bash
cd marketplace/paytest
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8100
```

Из корня репозитория:

```bash
python -m uvicorn app.main:app --app-dir paytest --host 127.0.0.1 --port 8100
```

- API маркетплейса: http://localhost:8000 (Swagger: `/docs`, health: `/health`, метрики: `/metrics`)
- PayTest API: http://localhost:8100 (страница оплаты `/pay/{id}`, Swagger `/docs`, health `/health`)
- Frontend: http://localhost:5173

Проверка:

```bash
curl http://localhost:8000/health
curl http://localhost:8100/health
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

# PayTest API
PAYTEST_API_KEY=paytest-dev-key
PAYTEST_BASE_URL=http://127.0.0.1:8100
PAYTEST_CALLBACK_URL=http://127.0.0.1:8000/api/v1/payments/webhook
FRONTEND_BASE_URL=http://localhost:5173
```

`PAYTEST_API_KEY` должен совпадать у маркетплейса и PayTest. `PAYTEST_BASE_URL` — адрес PayTest из backend, `PAYTEST_CALLBACK_URL` — адрес webhook маркетплейса из PayTest (в Docker это внутренние имена `http://paytest:8100` и `http://backend:8000/...`).

`JWT_SECRET` обязателен и должен быть заменён в продакшене. Остальные настройки 1С (`sync_api_key`, `onec_base_url`, `onec_username`, `onec_password`) опциональны; при пустом `onec_base_url` заказы сохраняются локально с `onec_status=pending`.

---

## 4. Автотесты

### Backend — 39 тестов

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
- платежи: создание сессии без заказа, сохранение корзины, нехватка stock, недоступность PayTest (503), webhook с неверным ключом (401), неизвестный/неоплаченный платёж, несовпадение суммы, идемпотентность, приватность статуса;
- заказы: создание только после webhook (списание stock, очистка корзины, список/детали), приватность заказов, 401;
- `/health` и `/metrics`.

Каждый тест получает свою in-memory SQLite БД и подменяет `get_db`; реальная `backend/marketplace.db` не затрагивается. PayTest и 1С подменяются моками.

### PayTest API — 22 теста

```bash
cd marketplace/paytest
python -m unittest discover -s tests -t . -v
```

Покрыто: создание/чтение платежа, обязательный API-ключ, валидация суммы, страница оплаты (сумма, форма, скрытие формы после оплаты), Luhn, срок действия, CVV, бренд карты, успешная оплата с callback, идемпотентность подтверждения, отказ тестовой карты (402), недоступность callback (предупреждение), персистентность SQLite.

### Frontend — 37 тестов

```bash
cd marketplace/frontend
npm test
```

`npm test` = `node --test --test-isolation=none tests`. Покрыто:

- `src/utils/storage.js` — токен и guest-cart-token;
- `src/utils/errors.js` — строковые/массивные ошибки FastAPI, сеть, fallback;
- `src/api/client.js` — Bearer, `X-Cart-Token` только для `/cart`, 401-разлогин, исключение login/register;
- `src/stores/auth.js` — login, register, восстановление сессии, ошибки, logout;
- `src/stores/cart.js` — загрузка, merge гостевой корзины, количество по умолчанию = 1, ошибки;
- `src/stores/orders.js` — запуск checkout и получение платёжной сессии, ошибки;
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

1. `db` (postgres:16-alpine), `redis` (redis:7-alpine) и `paytest` (FastAPI, SQLite в томе `paytest_data`) стартуют с healthcheck'ами;
2. backend получает `DATABASE_URL=postgresql+asyncpg://shop:shop@db:5432/shop` из `environment` в compose;
3. backend получает `PAYTEST_BASE_URL=http://paytest:8100` и `PAYTEST_CALLBACK_URL=http://backend:8000/api/v1/payments/webhook`;
4. контейнер backend выполняет `alembic upgrade head` и запускает uvicorn;
5. frontend проксирует `/api` на `http://backend:8000`; страница оплаты открывается на `http://localhost:8100`.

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
├── api/v1/endpoints/   # auth, cart, catalog, orders, payments, sync
├── services/           # auth, cart, catalog, order, payment
├── crud/               # crud_user, crud_cart, crud_product, crud_order, crud_payment, base
├── models/             # User, Category, Product, Cart, CartItem, Order, OrderItem, Payment
├── schemas/            # Pydantic v2
├── core/               # config, database, security, redis, metrics
├── integrations/1c/    # client.py, sync.py
├── integrations/paytest/ # client.py (create/get payment)
└── scripts/seed.py     # тестовые категории/товары

backend/tests/          # unittest: base, auth, catalog, cart/orders, payments
backend/alembic/        # env.py + 0001_initial + 0002_payments

paytest/                # отдельный микросервис PayTest API
├── app/
│   ├── main.py         # uvicorn app.main:app
│   ├── factory.py      # create_app() для тестов
│   ├── config.py       # PAYTEST_* env
│   ├── store.py        # SQLite-хранилище платежей
│   ├── validation.py   # Luhn, срок действия, CVV
│   ├── service.py      # подтверждение + callback в маркетплейс
│   └── page.py         # HTML-страница оплаты
├── tests/              # unittest: API, валидация, страница
├── Dockerfile
└── paytest.db          # локальное хранилище (gitignored)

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

### Auth и оплата API

| Метод | Путь | Ответ |
|-------|------|-------|
| POST | `/api/v1/auth/register` | `201 {access_token, token_type}` |
| POST | `/api/v1/auth/login` | `200 {access_token, token_type}` |
| GET | `/api/v1/auth/me` | `200 {id, email, full_name}` |
| POST | `/api/v1/orders/checkout` | `201 {payment_id, checkout_url, amount, currency}` |
| POST | `/api/v1/payments/webhook` | `200 {status, order_id}` (нужен `X-PayTest-Key`) |
| GET | `/api/v1/payments/{payment_id}` | `200 {status, order_id, amount, currency}` |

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
8. Добавить товар в корзину, изменить количество, удалить → список и сумма обновляются. По умолчанию добавляется **1 шт.**
9. Оформить заказ → редирект на `http://localhost:8100/pay/{id}`. Ввести `4242 4242 4242 4242`, срок `12/30`, CVV `123` → «Оплата подтверждена», возврат в `/orders?paid=1`, заказ создан, корзина пуста, остаток уменьшен.
10. Повторить оформление и ввести `4242 4242 4242 0000` → отказ (402), корзина сохраняется, заказ не создаётся.
11. Ввести невалидный номер (`4242 4242 4242 4241`), прошедший срок или CVV из 1 цифры → ошибка валидации на странице PayTest.
12. `/orders` → список заказов; чужой заказ по id → 404.

Для гостевой корзины нужен Redis (см. ниже); авторизованная корзина работает без него.

---

## 8. Известные ограничения

| Ограничение | Детали / решение |
|-------------|------------------|
| Гостевая корзина требует Redis | Без Redis запросы гостя к `/cart` возвращают 503 `Cart storage is unavailable`. Авторизованная корзина хранится в основной БД. Для локальной работы: `docker run -p 6379:6379 redis:7-alpine` |
| Нет refresh-токенов | Только access-токен на 60 минут; по истечении — повторный вход |
| `JWT_SECRET` по умолчанию dev-only | Обязательно заменить в продакшене |
| 1С не настроена | Заказы сохраняются локально, `onec_status=pending`; синхронизация — при заполнении переменных 1С |
| PayTest — имитация | Реальные карты/деньги не используются; данные карты валидируются, но не сохраняются (только last4 и бренд). Платёж хранится в `paytest/paytest.db` |
| PayTest недоступен | `POST /orders/checkout` вернёт 503, заказ не создаётся; корзина остаётся |
| Callback не дошёл | PayTest помечает платёж оплаченным и показывает предупреждение; заказ не создаётся до повторного подтверждения |
| Гонка остатков | Остаток проверяется при создании сессии и повторно при создании заказа; если товар раскупили между шагами — webhook вернёт 409, платёж останется неподтверждённым для заказа |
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

# PayTest API
cd paytest
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8100
python -m unittest discover -s tests -t . -v

# Frontend
cd frontend
npm install
npm run dev
npm test

# Docker
docker compose up -d --build
docker compose logs -f backend paytest
docker compose exec backend alembic current
docker compose down

# SQLite (быстрый просмотр)
python -c "import sqlite3; c=sqlite3.connect('backend/marketplace.db'); print(c.execute('select id,email from users').fetchall())"
python -c "import sqlite3; c=sqlite3.connect('paytest/paytest.db'); print(c.execute('select id,status from payments').fetchall())"
```

---

## 10. Ближайшие задачи

1. **Закоммитить текущие изменения** — сейчас всё лежит в рабочем дереве (см. раздел 11), коммита не было.
2. **Проверить оплату в браузере** по чек-листу из раздела 7: `4242 4242 4242 4242` — успех, `4242 4242 4242 0000` — отказ.
3. **Поднять Redis** и проверить гостевую корзину: `docker run --rm -p 6379:6379 redis:7-alpine`. Без Redis анонимные `/cart` и `/cart/merge` дают 503 — это ожидаемо, авторизованная корзина работает.
4. **Проверить Docker + PostgreSQL** на машине с Docker: `docker compose up -d --build`, затем `docker compose logs -f backend paytest`.
5. Refresh-токены или продление сессии; хранение токена в httpOnly cookie (сейчас localStorage).
6. Гостевая корзина без Redis (SQLite/Postgres) или fallback, чтобы не требовать Redis локально.
7. Улучшить оплату: выбор способа оплаты, сохранение карты (токенизация), 3-D Secure-имитация, отмена платежа, повторный callback.
8. UI повторной синхронизации заказа с 1С (`POST /orders/{id}/sync` уже есть).
9. Админка каталога/заказов и списка платежей.
10. CI: `unittest` (backend + paytest) + `node --test` + сборка фронтенда; прогон на PostgreSQL.
11. Production-сборка frontend (nginx) вместо `vite dev` в Docker.
12. Расширение тестов: merge гостевой корзины при логине (с Redis), синхронизация 1С, отмена платежа.

---

## 11. Git

- `origin: https://github.com/Linar-S/marketplace.git`
- Ветка: `main`
- Последний коммит: `09ad058` (`docs: add section 13 about Vue 3 frontend`)
- **Всё, что сделано в этой сессии, не закоммичено.** Рабочее дерево содержит изменения из разделов 2–12.

### Новые файлы

| Файл | Назначение |
|------|------------|
| `paytest/` | отдельный микросервис PayTest API (app, tests, Dockerfile, README) |
| `backend/app/core/metrics.py` | Prometheus-метрики на ASGI-middleware |
| `backend/app/models/payment.py` | модель платёжной сессии |
| `backend/app/crud/crud_payment.py` | запросы к платежам |
| `backend/app/schemas/payment.py` | Pydantic-схемы оплаты |
| `backend/app/services/payment.py` | создание сессии, проверка webhook, создание заказа |
| `backend/app/integrations/paytest/client.py` | HTTP-клиент PayTest |
| `backend/app/api/v1/endpoints/payments.py` | webhook и статус платежа |
| `backend/alembic/versions/0002_payments.py` | таблица `payments` |
| `backend/tests/test_payments.py` | тесты оплаты (10) |
| `backend/tests/` | 39 автотестов (auth, catalog, cart/orders, payments) |
| `backend/.dockerignore` | исключения для Docker-сборки |
| `frontend/src/utils/storage.js` | токен + guest-cart-token в localStorage |
| `frontend/src/utils/errors.js` | разбор ошибок FastAPI/Pydantic |
| `frontend/tests/orders.store.test.js` | тесты запуска оплаты |
| `frontend/tests/` | 37 автотестов (storage, errors, client, stores, SFC) |
| `frontend/.dockerignore` | исключения для Docker-сборки |

### Изменённые файлы

- **Backend:** `app/main.py`, `app/core/config.py`, `app/core/database.py`, `app/crud/crud_cart.py`, `app/schemas/user.py`, `app/services/order.py`, `app/api/v1/endpoints/orders.py`, `app/api/v1/endpoints/payments.py`, `app/api/v1/router.py`, `app/api/deps.py`, `models/__init__.py`, `requirements.txt`, `alembic/env.py`, `Dockerfile`.
- **Frontend:** `src/App.vue`, `src/router/index.js`, `src/api/{client,auth,cart,catalog,orders}.js`, `src/stores/{auth,cart,orders}.js`, `src/components/ui/{Button,Input}.vue`, `src/views/Auth/{Login,Register}View.vue`, `src/views/Cart/CartView.vue`, `src/views/Orders/OrdersView.vue`, `src/views/Product/ProductView.vue`, `src/utils/errors.js`, `vite.config.js`, `Dockerfile`, `package.json`.
- **Инфраструктура/доки:** `docker-compose.yml`, `.env`, `.env.example`, `HANDOFF.md`.

### Удалено

- `backend/app/api/v1/endpoints/oreders.py` — пустой файл с опечаткой в имени, нигде не использовался.

### Перед коммитом

- `git status` не должен содержать `backend/marketplace.db`, `paytest/paytest.db`, `.env`, `node_modules`, `__pycache__`.
- В рабочем дереве есть посторонние untracked-элементы, которые **не относятся к изменениям проекта**: `.dsh-code-index/` (индекс среды) и корневой `package-lock.json`. Их не добавлять.
- В `backend/marketplace.db` остались данные ручной проверки пользователя (`test@test.ru`, 4 заказа) — это локальная БД, она не коммитится. Таблица `payments` пуста (тестовые платежи удалены).

---

## 12. Состояние на момент передачи (04.12.2026, 13:05)

### Что запущено

| Сервис | Команда | Адрес | Статус |
|--------|---------|-------|--------|
| Backend | `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` из `backend/` | http://127.0.0.1:8000 | работает |
| PayTest API | `python -m uvicorn app.main:app --host 127.0.0.1 --port 8100` из `paytest/` | http://localhost:8100 | работает |
| Frontend | `npm run dev` из `frontend/` | http://localhost:5173 | работает (Vite 6.4.6) |

Проверено вручную:

- `GET /health` → `200 {"status":"ok"}`
- `GET http://127.0.0.1:8100/health` → `200 {"status":"ok","service":"PayTest API"}`
- `GET /api/v1/catalog/products` → `200`, 3 товара
- `GET http://localhost:5173/` → `200`
- `GET http://localhost:5173/api/v1/catalog/products` (Vite-прокси) → `200`
- регистрация → `201`, `GET /auth/me` → `200`, повторный вход → `200` — через прокси фронтенда
- сквозной сценарий оплаты: корзина (1 шт.) → checkout → страница PayTest → карта `4242 4242 4242 4242` → webhook → заказ создан, корзина пуста, остаток уменьшен
- отказ: карта `4242 4242 4242 0000` → `402`, заказ не создан, корзина сохранена
- при живом фронтенде работает HMR Vite: правки в `frontend/src` подхватываются без перезапуска

### База данных

`backend/marketplace.db` (SQLite), миграция `0002_payments (head)`.

| Таблица | Содержимое |
|---------|------------|
| categories | 2 |
| products | 3 (остатки: смартфон 9, ноутбук 5, футболка 48) |
| users | 1: `test@test.ru` (Linar S) |
| orders | 4 |
| payments | 0 (тестовые платежи удалены) |
| cart_items / carts | пусто |

PayTest-хранилище `paytest/paytest.db` пустое (тестовые платежи удалены).

**Не удалять пользователя и заказы без необходимости** — это данные ручного тестирования. Если нужна чистая БД:

```powershell
cd backend
Remove-Item marketplace.db   # если нужна чистая БД
python -m alembic upgrade head
```

### Как остановить и перезапустить

В обычном терминале — `Ctrl+C`. В текущей сессии DSH все три процесса запущены как фоновые задачи; их можно остановить по портам:

```powershell
# найти PID и остановить (Windows)
Get-NetTCPConnection -LocalPort 8000,8100,5173 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess }
```

Перезапуск:

```powershell
# Backend (терминал 1)
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# PayTest API (терминал 2)
cd paytest
python -m uvicorn app.main:app --host 127.0.0.1 --port 8100

# Frontend (терминал 3)
cd frontend
npm run dev
```

> В песочнице DSH для Vite нужен полный доступ (иначе esbuild падает с `spawn EPERM`). На обычной машине это не требуется.

### Если хочешь продолжить с этого места

1. Открой http://localhost:5173/register и пройди чек-лист из раздела 7.
2. Добавь товар в корзину (по умолчанию 1 шт.) → «Оформить заказ» → откроется http://localhost:8100/pay/... → карта `4242 4242 4242 4242`, срок `12/30`, CVV `123` → вернёшься в `/orders?paid=1`, заказ уже в списке.
3. Проверь отказ: снова оформи заказ и введи `4242 4242 4242 0000` → 402, корзина сохранится.
4. Проверь гостевую корзину — сейчас она даёт 503, потому что Redis не запущен:
   ```bash
   docker run --rm -p 6379:6379 redis:7-alpine
   ```
5. Посмотри логи: backend показывает запросы фронтенда и webhook, PayTest — подтверждения и callback.
6. Закоммить изменения (раздел 11), затем переходи к задачам из раздела 10.
7. Docker/PostgreSQL проверять на машине с Docker: `docker compose up -d --build` (в этой сессии Docker CLI недоступен).

### Быстрые проверки состояния

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8100/health
curl http://127.0.0.1:8000/api/v1/catalog/products
curl http://localhost:5173/api/v1/catalog/products
curl http://127.0.0.1:8000/metrics
```

```bash
cd backend
python -m unittest discover -s tests -t . -v   # 39 тестов
cd ../paytest
python -m unittest discover -s tests -t . -v   # 22 теста
cd ../frontend
npm test                                        # 37 тестов
```

---

## 13. Как устроена оплата (PayTest API)

### Поток

1. Пользователь авторизован, в корзине есть товар.
2. Frontend вызывает `POST /api/v1/orders/checkout` (JWT).
3. Marketplace проверяет корзину и остатки, считает сумму и вызывает PayTest `POST /api/payments` (заголовок `X-API-Key`).
4. PayTest создаёт платёж (`pt_...`) и возвращает `checkout_url`.
5. Marketplace сохраняет `payments` со статусом `pending` и возвращает frontend `{payment_id, checkout_url, amount, currency}`.
6. Браузер открывает `checkout_url` — HTML-страницу PayTest. Пользователь вводит карту; JS и API проверяют:
   - номер: 13–19 цифр + алгоритм Луна;
   - срок: `ММ/ГГ`, не истёк;
   - CVV: 3–4 цифры;
   - карта с окончанием `0000` — тестовый отказ (402).
7. PayTest помечает платёж `paid` и вызывает `POST /api/v1/payments/webhook` маркетплейса с `X-PayTest-Key`.
8. Marketplace повторно запрашивает `GET /api/payments/{id}` у PayTest, сверяет статус `paid` и сумму с записью `payments`, затем в одной транзакции:
   - создаёт `orders` + `order_items`;
   - уменьшает остатки;
   - очищает корзину;
   - ставит платежу `status=paid`, `order_id`, `paid_at`;
   - после commit отправляет заказ в 1С (если настроена).
9. PayTest возвращает странице `order_id`, страница показывает успех и редиректит на `FRONTEND_BASE_URL/orders?paid=1`.

### Компоненты

| Компонент | Файлы |
|-----------|-------|
| Платёжная сессия | `backend/app/models/payment.py`, `backend/app/crud/crud_payment.py` |
| Бизнес-логика | `backend/app/services/payment.py` |
| HTTP-клиент PayTest | `backend/app/integrations/paytest/client.py` |
| Webhook/статус | `backend/app/api/v1/endpoints/payments.py` |
| PayTest API | `paytest/app/factory.py`, `paytest/app/service.py` |
| Валидация карты | `paytest/app/validation.py` |
| Страница оплаты | `paytest/app/page.py` |

### Безопасность и идемпотентность

- Webhook требует общий `PAYTEST_API_KEY`; тело callback не считается доказательством оплаты.
- Сумма и статус всегда перепроверяются в PayTest.
- Повторный webhook возвращает существующий заказ (по `payments.order_id`), дубликатов нет.
- Данные карты не сохраняются: только `last4` и бренд.
- Если PayTest недоступен при checkout — 503, заказ не создаётся.
- Если callback не дошёл — платёж остаётся `paid` у PayTest с предупреждением; заказ не создаётся, пока webhook не будет повторён.

### Частые проблемы

| Симптом | Причина / решение |
|---------|-------------------|
| `503 Payment service is unavailable` при оформлении | PayTest не запущен или неверный `PAYTEST_BASE_URL` |
| Webhook отвечает 401 | Не совпадает `PAYTEST_API_KEY` у backend и PayTest |
| Оплата прошла, заказа нет | Неверный `PAYTEST_CALLBACK_URL` (в Docker — `http://backend:8000/...`, локально — `http://127.0.0.1:8000/...`) |
| `409 Payment amount does not match` | Сумма в PayTest не совпала с сохранённой сессией (товар/корзина изменились) |
| Страница оплаты не открывается | Проверь `PAYTEST_PUBLIC_BASE_URL` (для браузера — `http://localhost:8100`) |

### Пример запроса checkout

```bash
curl -X POST http://127.0.0.1:8000/api/v1/orders/checkout \
  -H "Authorization: Bearer <JWT>"
```

```json
{
  "payment_id": "pt_...",
  "checkout_url": "http://localhost:8100/pay/pt_...",
  "amount": "29990.00",
  "currency": "RUB"
}
```

Заказ в этот момент ещё **не создан** — он появится только после подтверждения оплаты.
