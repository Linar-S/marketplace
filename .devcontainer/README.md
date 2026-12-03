# DevContainer для Marketplace MVP

Эта конфигурация позволяет запускать проект в **GitHub Codespaces** или локальном VS Code с Dev Containers.

## Что входит

| Сервис | Описание | Порт |
|--------|----------|------|
| Backend (FastAPI) | API на Python 3.14, uvicorn | 8000 |
| PostgreSQL 16 | Основная БД | 5432 |
| Redis 7 | Кеш и гостевая корзина | 6379 |
| Frontend (Vue 3) | клиентская часть | 5173 |

## Быстрый старт в GitHub Codespaces

1. Откройте репозиторий на GitHub
2. Нажмите **Code → Codespaces → Create codespace on main**
3. Дождитесь завершения setup (postCreateCommand установит зависимости)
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
6. Backend будет доступен по адресу: `https://<codespace-name>-8000.app.github.dev`
7. Фронтенд (если нужно):
   ```bash
   cd frontend
   npm run dev -- --host 0.0.0.0
   ```

## Локальный запуск с Dev Container

1. Установите расширение **Dev Containers** в VS Code
2. Откройте папку проекта в VS Code
3. Нажмите `F1` → **Dev Containers: Reopen in Container**
4. Дождитесь завершения установки
5. Выполните шаги 4-6 из раздела выше

## Полезные команды

```bash
# Backend
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Alembic
alembic heads
alembic current
alembic upgrade head
alembic revision --autogenerate -m "описание"

# Frontend
cd frontend
npm run dev -- --host 0.0.0.0
```

## Переменные окружения

Обязательные переменные (создайте `.env` в корне проекта):

| Переменная | Значение по умолчанию в Codespaces |
|------------|-----------------------------------|
| `DATABASE_URL` | `postgresql+asyncpg://shop:shop@db:5432/shop` |
| `REDIS_URL` | `redis://redis:6379/0` |
| `CORS_ORIGINS` | `http://localhost:5173` |
| `JWT_SECRET` | `dev-secret-change-me` |

## Ограничения

- `.env` не коммитится в репозиторий (добавлен в `.gitignore`) — создайте его вручную
- `JWT_SECRET=dev-secret-change-me` подходит только для разработки, не для продакшена
- asyncpg==0.32.0 установлен вместо 0.30.0 (совместимость с Windows/cp314)