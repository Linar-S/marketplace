# PayTest API

Микросервис-симулятор оплаты для маркетплейса. Реальные деньги не списываются.

- Порт: `8100`
- Swagger: http://localhost:8100/docs
- Health: http://localhost:8100/health
- Хранилище: SQLite (`paytest/paytest.db` по умолчанию)

## Запуск

```bash
cd paytest
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8100
```

Или из корня проекта:

```bash
python -m uvicorn app.main:app --app-dir paytest --host 127.0.0.1 --port 8100
```

## API

| Метод | Путь | Описание |
|-------|------|----------|
| `POST` | `/api/payments` | Создать платёж (нужен `X-API-Key`) |
| `GET` | `/api/payments/{id}` | Статус платежа (нужен `X-API-Key`) |
| `POST` | `/api/payments/{id}/confirm` | Подтвердить оплату данными карты |
| `GET` | `/pay/{id}` | HTML-страница оплаты |
| `GET` | `/health` | Проверка живости |

После подтверждения PayTest вызывает `callback_url` маркетплейса с заголовком
`X-PayTest-Key`; маркетплейс сам перепроверяет платёж через `GET /api/payments/{id}`
и только после этого создаёт заказ.

## Тестовые карты

| Карта | Результат |
|-------|-----------|
| `4242 4242 4242 4242` | успех |
| `4242 4242 4242 0000` | отказ |
| любой Luhn-валидный номер | успех |

Срок действия — будущая дата в формате `ММ/ГГ`, CVV — 3–4 цифры.

## Переменные окружения

| Переменная | По умолчанию | Назначение |
|------------|--------------|------------|
| `PAYTEST_API_KEY` | `paytest-dev-key` | общий ключ с маркетплейсом |
| `PAYTEST_PUBLIC_BASE_URL` | `http://localhost:8100` | публичный адрес для `checkout_url` |
| `PAYTEST_DATABASE_PATH` | `paytest/paytest.db` | путь к SQLite |
| `PAYTEST_CALLBACK_TIMEOUT_SECONDS` | `10` | таймаут callback в маркетплейс |

## Тесты

```bash
cd paytest
python -m unittest discover -s tests -t . -v
```
