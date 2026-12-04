const AUTH_MESSAGES = {
  'Invalid email or password': 'Неверный email или пароль',
  'An account with this email already exists': 'Аккаунт с таким email уже существует',
  'User is inactive': 'Аккаунт заблокирован',
  'Not authenticated': 'Требуется авторизация',
  'Invalid or expired token': 'Сессия истекла, войдите снова',
  'User is inactive or missing': 'Пользователь не найден или заблокирован',
  'Payment service is unavailable': 'Сервис оплаты недоступен. Попробуйте позже.',
  'Payment service error': 'Сервис оплаты вернул ошибку. Попробуйте позже.',
  'Payment service returned an invalid payment id': 'Сервис оплаты вернул некорректный платёж.',
  'Payment service returned an invalid checkout url': 'Сервис оплаты не вернул ссылку на оплату.',
  'Cart is empty': 'Корзина пуста',
}

/**
 * FastAPI may return `detail` as a string (HTTPException) or as an array
 * of validation errors (RequestValidationError). Normalise both into a
 * single human-readable message.
 */
export function extractErrorMessage(error, fallback = 'Что-то пошло не так') {
  const detail = error?.response?.data?.detail

  if (typeof detail === 'string' && detail) {
    return AUTH_MESSAGES[detail] || detail
  }

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === 'string') return item
        const field = Array.isArray(item?.loc) ? item.loc.filter((part) => part !== 'body').join('.') : ''
        const message = item?.msg || ''
        if (!message) return ''
        return field ? `${field}: ${message}` : message
      })
      .filter(Boolean)
    if (messages.length) return messages.join('; ')
  }

  if (detail && typeof detail === 'object' && typeof detail.msg === 'string') {
    return detail.msg
  }

  if (error?.code === 'ERR_NETWORK') {
    return 'Сервер недоступен, проверьте, что backend запущен'
  }

  return fallback
}
