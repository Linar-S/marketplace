import assert from 'node:assert/strict'
import { describe, it } from 'node:test'

import { extractErrorMessage } from '../src/utils/errors.js'

describe('extractErrorMessage', () => {
  it('returns a string detail as is', () => {
    const error = { response: { data: { detail: 'Invalid email or password' } } }
    assert.equal(extractErrorMessage(error), 'Неверный email или пароль')
  })

  it('keeps unknown string details', () => {
    const error = { response: { data: { detail: 'Something unexpected happened' } } }
    assert.equal(extractErrorMessage(error), 'Something unexpected happened')
  })

  it('joins pydantic validation errors', () => {
    const error = {
      response: {
        data: {
          detail: [
            { loc: ['body', 'email'], msg: 'value is not a valid email address' },
            { loc: ['body', 'password'], msg: 'String should have at least 8 characters' },
          ],
        },
      },
    }

    const message = extractErrorMessage(error)
    assert.match(message, /email: value is not a valid email address/)
    assert.match(message, /password: String should have at least 8 characters/)
  })

  it('handles network errors', () => {
    assert.equal(
      extractErrorMessage({ code: 'ERR_NETWORK' }),
      'Сервер недоступен, проверьте, что backend запущен',
    )
  })

  it('falls back to the provided message', () => {
    assert.equal(extractErrorMessage(new Error('boom'), 'Ошибка входа'), 'Ошибка входа')
    assert.equal(extractErrorMessage({}, 'Ошибка входа'), 'Ошибка входа')
  })
})
