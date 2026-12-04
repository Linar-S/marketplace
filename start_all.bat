@echo off
echo Запуск всех сервисов...

:: 1. Запуск основного бэкенда (backend)
:: Предполагается, что он работает на порту 8000
start "Backend - FastAPI" cmd /k "cd backend && call venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"

:: 2. Запуск сервиса paytest
:: Работает на порту 8001 (как вы указывали)
start "Paytest - FastAPI" cmd /k "cd paytest && call venv\Scripts\activate && uvicorn app.main:app --reload --port 8001"

:: 3. Запуск фронтенда (Vue.js / Node.js)
start "Frontend - Vue" cmd /k "cd frontend && npm run dev"

echo Все процессы запущены!
pause