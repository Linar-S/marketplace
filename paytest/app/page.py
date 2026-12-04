"""HTML rendered by PayTest API.

No template engine: the page is small, and keeping it in one module makes the
simulator easy to read. All dynamic values are escaped before insertion.
"""

from __future__ import annotations

import html
import json

from app.store import PaymentRecord

PAGE_TEMPLATE = """<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>PayTest API — оплата</title>
  <style>
    :root { color-scheme: light; }
    * { box-sizing: border-box; }
    body {
      margin: 0; min-height: 100vh; display: flex; align-items: center; justify-content: center;
      font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
      background: linear-gradient(135deg, #eef2ff 0%, #f7f8fc 50%, #e8f7f1 100%);
      color: #171923; padding: 24px;
    }
    .card { width: 100%; max-width: 430px; background: #fff; border-radius: 18px;
      box-shadow: 0 20px 50px rgba(23, 25, 35, .12); padding: 28px; }
    .brand { display: flex; align-items: center; gap: 10px; margin-bottom: 18px; }
    .logo { width: 38px; height: 38px; border-radius: 10px; background: #4f46e5; color: #fff;
      display: grid; place-items: center; font-weight: 800; font-size: 18px; }
    .brand h1 { margin: 0; font-size: 19px; }
    .brand p { margin: 2px 0 0; font-size: 12px; color: #6b7280; }
    .amount { font-size: 34px; font-weight: 800; letter-spacing: -.5px; margin: 8px 0 4px; }
    .description { color: #6b7280; font-size: 14px; margin-bottom: 22px; }
    .banner { border-radius: 10px; padding: 11px 14px; font-size: 13px; line-height: 1.45; margin-bottom: 18px; }
    .banner.pending { background: #eef2ff; color: #3730a3; }
    .banner.declined { background: #fef2f2; color: #b91c1c; }
    .banner.paid { background: #ecfdf5; color: #047857; }
    .banner.error { background: #fef2f2; color: #b91c1c; }
    label { display: block; font-size: 13px; font-weight: 600; margin: 14px 0 6px; }
    input { width: 100%; padding: 12px 13px; border: 1px solid #d1d5db; border-radius: 10px;
      font-size: 15px; font-family: inherit; outline: none; background: #fff; }
    input:focus { border-color: #4f46e5; box-shadow: 0 0 0 3px rgba(79, 70, 229, .12); }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    button { width: 100%; margin-top: 22px; padding: 13px 16px; border: 0; border-radius: 11px;
      background: #4f46e5; color: #fff; font-size: 15px; font-weight: 700; cursor: pointer;
      font-family: inherit; }
    button:disabled { opacity: .55; cursor: wait; }
    .hint { margin-top: 18px; padding: 13px; border-radius: 10px; background: #f9fafb;
      border: 1px dashed #d1d5db; font-size: 12px; color: #4b5563; line-height: 1.55; }
    .hint code { background: #eef2ff; padding: 1px 5px; border-radius: 5px; color: #3730a3; }
    .back { display: inline-block; margin-top: 18px; font-size: 13px; color: #4f46e5; text-decoration: none; }
    .back:hover { text-decoration: underline; }
    .error-box { margin-top: 14px; font-size: 13px; color: #b91c1c; }
    .success { text-align: center; padding: 10px 0 4px; }
    .success .check { width: 58px; height: 58px; margin: 0 auto 14px; border-radius: 50%;
      background: #10b981; color: #fff; display: grid; place-items: center; font-size: 30px; }
    .success h2 { margin: 0 0 8px; font-size: 21px; }
    .success p { margin: 0 0 6px; color: #4b5563; font-size: 14px; line-height: 1.5; }
    .small { font-size: 12px; color: #6b7280; margin-top: 14px; }
    [hidden] { display: none !important; }
  </style>
</head>
<body>
  <main class="card">
    <div class="brand">
      <div class="logo">P</div>
      <div>
        <h1>PayTest API</h1>
        <p>Симулятор оплаты — реальные деньги не списываются</p>
      </div>
    </div>

    <div class="amount">__AMOUNT__ ₽</div>
    <div class="description">__DESCRIPTION__</div>

    __STATUS_BLOCK__

    <div id="success-box" class="success" hidden>
      <div class="check">✓</div>
      <h2>Оплата подтверждена</h2>
      <p id="success-text">Заказ создаётся…</p>
      <p class="small">Сейчас вернём вас в магазин.</p>
      <a class="back" href="__RETURN_URL_HTML__">Вернуться в магазин</a>
    </div>

    <form id="pay-form" __FORM_HIDDEN__ autocomplete="off">
      <label for="card_number">Номер карты</label>
      <input id="card_number" name="card_number" inputmode="numeric" autocomplete="cc-number"
             placeholder="4242 4242 4242 4242" maxlength="23" required>

      <div class="row">
        <div>
          <label for="expiry">Срок действия</label>
          <input id="expiry" name="expiry" inputmode="numeric" autocomplete="cc-exp"
                 placeholder="12/30" maxlength="7" required>
        </div>
        <div>
          <label for="cvv">CVV</label>
          <input id="cvv" name="cvv" type="password" inputmode="numeric" autocomplete="cc-csc"
                 placeholder="123" maxlength="4" required>
        </div>
      </div>

      <label for="cardholder">Имя на карте (необязательно)</label>
      <input id="cardholder" name="cardholder" autocomplete="cc-name" placeholder="IVAN IVANOV" maxlength="255">

      <button id="pay-button" type="submit">Оплатить __AMOUNT__ ₽</button>
      <div id="error-box" class="error-box" hidden></div>

      <div class="hint">
        Тестовые карты: успех — <code>4242 4242 4242 4242</code>,
        отказ — <code>4242 4242 4242 0000</code>.
        Можно ввести любой номер, проходящий проверку Луна; срок действия — будущий, CVV — 3–4 цифры.
      </div>
      <a class="back" href="__RETURN_URL_HTML__">← Вернуться в магазин</a>
    </form>
  </main>

  <script>
    (function () {
      const paymentId = __PAYMENT_ID_JSON__;
      const returnUrl = __RETURN_URL_JSON__;
      const form = document.getElementById('pay-form');
      if (!form) return;

      const cardInput = document.getElementById('card_number');
      const expiryInput = document.getElementById('expiry');
      const cvvInput = document.getElementById('cvv');
      const holderInput = document.getElementById('cardholder');
      const errorBox = document.getElementById('error-box');
      const payButton = document.getElementById('pay-button');
      const successBox = document.getElementById('success-box');
      const successText = document.getElementById('success-text');

      function luhn(value) {
        const digits = value.replace(/\\D/g, '');
        if (!digits) return false;
        let sum = 0;
        for (let i = 0; i < digits.length; i++) {
          let digit = Number(digits[digits.length - 1 - i]);
          if (i % 2 === 1) {
            digit *= 2;
            if (digit > 9) digit -= 9;
          }
          sum += digit;
        }
        return sum % 10 === 0;
      }

      function formatCard(value) {
        const digits = value.replace(/\\D/g, '').slice(0, 19);
        return digits.replace(/(.{4})/g, '$1 ').trim();
      }

      function showError(messages) {
        errorBox.textContent = messages.join(' ');
        errorBox.hidden = false;
      }

      function detailMessages(detail) {
        if (typeof detail === 'string') return [detail];
        if (Array.isArray(detail)) {
          return detail.map(function (item) {
            if (typeof item === 'string') return item;
            return item && item.msg ? item.msg : 'Проверьте данные карты';
          });
        }
        return ['Не удалось проверить данные карты'];
      }

      cardInput.addEventListener('input', function () {
        cardInput.value = formatCard(cardInput.value);
      });

      expiryInput.addEventListener('input', function () {
        const digits = expiryInput.value.replace(/\\D/g, '').slice(0, 4);
        expiryInput.value = digits.length > 2 ? digits.slice(0, 2) + '/' + digits.slice(2) : digits;
      });

      form.addEventListener('submit', async function (event) {
        event.preventDefault();
        errorBox.hidden = true;

        const digits = cardInput.value.replace(/\\D/g, '');
        if (digits.length < 13 || digits.length > 19 || !luhn(digits)) {
          showError(['Проверьте номер карты: он должен содержать 13–19 цифр и проходить проверку Луна.']);
          return;
        }
        if (!/^\\d{2}\\/\\d{2}$/.test(expiryInput.value)) {
          showError(['Срок действия должен быть в формате ММ/ГГ.']);
          return;
        }
        if (!/^\\d{3,4}$/.test(cvvInput.value)) {
          showError(['CVV должен содержать 3 или 4 цифры.']);
          return;
        }

        payButton.disabled = true;
        payButton.textContent = 'Проводим оплату…';

        try {
          const response = await fetch('/api/payments/' + encodeURIComponent(paymentId) + '/confirm', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              card_number: digits,
              expiry: expiryInput.value,
              cvv: cvvInput.value,
              cardholder: holderInput.value || null
            })
          });
          const data = await response.json().catch(function () { return {}; });

          if (!response.ok) {
            if (response.status === 402) {
              showError([data.message || 'Карта отклонена банком.']);
            } else {
              showError(detailMessages(data.detail));
            }
            return;
          }

          form.hidden = true;
          successBox.hidden = false;
          let redirect = true;
          if (data.order_id) {
            successText.textContent = 'Заказ #' + data.order_id + ' создан и оплачен.';
          } else if (data.warning) {
            successText.textContent = data.warning;
            redirect = false;
          } else {
            successText.textContent = 'Заказ создаётся…';
          }
          if (redirect) {
            setTimeout(function () { window.location.href = returnUrl; }, 1800);
          }
        } catch (error) {
          showError(['Не удалось связаться с PayTest API. Попробуйте ещё раз.']);
        } finally {
          payButton.disabled = false;
          payButton.textContent = 'Оплатить __AMOUNT__ ₽';
        }
      });
    })();
  </script>
</body>
</html>
"""


def _amount(record: PaymentRecord) -> str:
    return f"{record.amount:.2f}"


def _status_block(record: PaymentRecord) -> str:
    if record.status == "paid":
        order = f"Заказ #{html.escape(record.order_id)} создан. " if record.order_id else "Заказ создаётся. "
        return (
            '<div class="banner paid"><strong>Оплата уже подтверждена.</strong> '
            f"{order}Можно вернуться в магазин.</div>"
        )
    if record.status == "declined":
        return (
            '<div class="banner declined"><strong>Предыдущая попытка отклонена.</strong> '
            "Можно ввести другую карту и попробовать снова.</div>"
        )
    return (
        '<div class="banner pending">Введите данные карты и подтвердите оплату. '
        "Это тестовый платёж, деньги не списываются.</div>"
    )


def render_checkout_page(record: PaymentRecord) -> str:
    paid = record.status == "paid"
    return (
        PAGE_TEMPLATE.replace("__AMOUNT__", _amount(record))
        .replace("__DESCRIPTION__", html.escape(record.description or "Оплата заказа"))
        .replace("__STATUS_BLOCK__", _status_block(record))
        .replace("__FORM_HIDDEN__", "hidden" if paid else "")
        .replace("__RETURN_URL_HTML__", html.escape(record.return_url, quote=True))
        .replace("__RETURN_URL_JSON__", json.dumps(record.return_url))
        .replace("__PAYMENT_ID_JSON__", json.dumps(record.id))
    )


LANDING_PAGE = """<!doctype html>
<html lang="ru">
<head><meta charset="utf-8"><title>PayTest API</title>
<style>body{font-family:system-ui,sans-serif;max-width:640px;margin:60px auto;padding:0 20px;color:#171923}
code{background:#eef2ff;padding:2px 6px;border-radius:6px}a{color:#4f46e5}</style></head>
<body>
  <h1>PayTest API</h1>
  <p>Микросервис-симулятор оплаты. Реальные деньги не списываются.</p>
  <ul>
    <li><a href="/docs">Swagger / OpenAPI</a></li>
    <li><a href="/health">Health check</a></li>
  </ul>
  <p>Страница оплаты открывается по адресу <code>/pay/{payment_id}</code> и создаётся
  маркетплейсом через <code>POST /api/payments</code>.</p>
  <p>Тестовые карты: успех — <code>4242 4242 4242 4242</code>, отказ — <code>4242 4242 4242 0000</code>.</p>
</body>
</html>
"""
