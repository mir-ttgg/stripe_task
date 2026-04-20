# Django + Stripe

Небольшой сервис на Django, который отдаёт HTML-страницу товара с кнопкой **Buy**
и через Stripe Checkout оформляет оплату. Есть поддержка заказов с несколькими
позициями, скидки, налоги, две валюты (USD/EUR) с разными Stripe-ключами
и альтернативный поток оплаты через Payment Intent.

## Что внутри

- `Item` — товар с полями `name`, `description`, `price`, `currency`
- `Order` — заказ из нескольких `Item` через `OrderItem`, с опциональными
  `Discount` и `Tax`
- `Discount` / `Tax` — связываются с заказом и прокидываются в Stripe
  (по `stripe_coupon_id` / `stripe_tax_rate_id`, либо купон создаётся на лету)
- Разные Stripe-ключи на валюту (см. `STRIPE_KEYS` в `core/settings.py`)
- Админка Django для всех моделей

## Эндпойнты

| Метод | URL | Что делает |
| --- | --- | --- |
| `GET` | `/item/<id>/` | HTML страница товара с кнопкой Buy |
| `GET` | `/buy/<id>/` | `{"id": "cs_..."}` — Stripe Checkout Session |
| `GET` | `/pay/<id>/` | HTML с оплатой через Payment Intent + Stripe Elements |
| `GET` | `/intent/<id>/` | `{"client_secret": "...", "publishable_key": "..."}` |
| `GET` | `/order/<id>/` | HTML страница заказа |
| `GET` | `/buy/order/<id>/` | Stripe Checkout Session для заказа |
| `GET` | `/admin/` | Админка |

Суперпользователь создаётся автоматически на старте, если заданы переменные
`DJANGO_SUPERUSER_USERNAME` / `DJANGO_SUPERUSER_PASSWORD`.

## Переменные окружения

| Переменная | Назначение |
| --- | --- |
| `DJANGO_SECRET_KEY` | Секрет Django |
| `DJANGO_DEBUG` | `1` в dev, `0` в проде |
| `DJANGO_ALLOWED_HOSTS` | Через запятую |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Для HTTPS (через запятую) |
| `STRIPE_PUBLIC_KEY_USD` / `STRIPE_SECRET_KEY_USD` | Ключи Stripe для USD |
| `STRIPE_PUBLIC_KEY_EUR` / `STRIPE_SECRET_KEY_EUR` | Ключи Stripe для EUR |
| `DJANGO_SUPERUSER_USERNAME` / `_EMAIL` / `_PASSWORD` | Для авто-создания админа |

## Заметки по реализации

- Скидка подтягивается из Stripe по `stripe_coupon_id`, либо купон создаётся
  на лету из `percent_off` / `amount_off`.
- Налоги прикрепляются к каждому line item через `tax_rates` — берётся
  `stripe_tax_rate_id` из модели `Tax`.
- Валюты заказа должны совпадать между всеми позициями — иначе страница
  заказа отдаст 404.
- Для production в Dockerfile стоит `whitenoise` и `gunicorn`.
