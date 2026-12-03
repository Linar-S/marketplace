import assert from 'node:assert/strict'
import { beforeEach, describe, it } from 'node:test'

import { installBrowserGlobals } from './helpers.js'
import {
  ensureCartToken,
  getCartToken,
  getToken,
  setCartToken,
  setToken,
} from '../src/utils/storage.js'

const browser = installBrowserGlobals()

describe('storage', () => {
  beforeEach(() => {
    browser.localStorage.clear()
  })

  it('persists and clears the auth token', () => {
    assert.equal(getToken(), null)

    setToken('jwt-token')
    assert.equal(getToken(), 'jwt-token')
    assert.equal(browser.localStorage.getItem('token'), 'jwt-token')

    setToken(null)
    assert.equal(getToken(), null)
    assert.equal(browser.localStorage.getItem('token'), null)
  })

  it('generates a guest cart token once and reuses it', () => {
    const first = ensureCartToken()
    const second = ensureCartToken()

    assert.match(first, /^[0-9a-f-]{36}$/i)
    assert.equal(first, second)
    assert.equal(getCartToken(), first)
  })

  it('keeps an existing cart token', () => {
    setCartToken('11111111-1111-4111-8111-111111111111')
    browser.localStorage.setItem('cart_token', '11111111-1111-4111-8111-111111111111')

    assert.equal(ensureCartToken(), '11111111-1111-4111-8111-111111111111')
  })
})
