import assert from 'node:assert/strict'
import { beforeEach, describe, it } from 'node:test'

import { createPinia, setActivePinia } from 'pinia'

import apiClient from '../src/api/client.js'
import { useAuthStore } from '../src/stores/auth.js'
import { getToken } from '../src/utils/storage.js'
import { installAdapter, installBrowserGlobals } from './helpers.js'

const browser = installBrowserGlobals()

const USER = { id: 1, email: 'user@example.com', full_name: 'Иван Иванов' }
const EMPTY_CART = { items: [], total: '0.00' }

function routes(overrides = {}) {
  return {
    '/auth/login': { data: { access_token: 'token-1', token_type: 'bearer' } },
    '/auth/register': { data: { access_token: 'token-2', token_type: 'bearer' } },
    '/auth/me': { data: USER },
    '/cart': { data: EMPTY_CART },
    ...overrides,
  }
}

describe('auth store', () => {
  beforeEach(() => {
    browser.localStorage.clear()
    setActivePinia(createPinia())
  })

  it('logs in, stores the token and loads the profile', async () => {
    installAdapter(apiClient, routes())
    const store = useAuthStore()

    await store.login('user@example.com', 'password123')

    assert.equal(store.isAuthenticated, true)
    assert.equal(store.token, 'token-1')
    assert.equal(getToken(), 'token-1')
    assert.deepEqual(store.user, USER)
    assert.equal(store.error, null)
  })

  it('registers and automatically signs the user in', async () => {
    installAdapter(apiClient, routes())
    const store = useAuthStore()

    await store.register('new@example.com', 'password123', 'Новый Пользователь')

    assert.equal(store.token, 'token-2')
    assert.deepEqual(store.user, USER)
  })

  it('shows a localised error for wrong credentials', async () => {
    installAdapter(
      apiClient,
      routes({
        '/auth/login': { status: 401, data: { detail: 'Invalid email or password' } },
      }),
    )
    const store = useAuthStore()

    await assert.rejects(store.login('user@example.com', 'wrong'))

    assert.equal(store.error, 'Неверный email или пароль')
    assert.equal(store.isAuthenticated, false)
    assert.equal(getToken(), null)
  })

  it('drops an expired token when fetching the profile', async () => {
    browser.localStorage.setItem('token', 'expired-token')
    installAdapter(
      apiClient,
      routes({ '/auth/me': { status: 401, data: { detail: 'Invalid or expired token' } } }),
    )
    const store = useAuthStore()

    await assert.rejects(store.fetchUser())

    assert.equal(store.user, null)
    assert.equal(store.isAuthenticated, false)
    assert.equal(getToken(), null)
  })

  it('restores the session from a persisted token exactly once', async () => {
    browser.localStorage.setItem('token', 'token-1')
    let meCalls = 0
    installAdapter(
      apiClient,
      routes({
        '/auth/me': () => {
          meCalls += 1
          return { data: USER }
        },
      }),
    )
    const store = useAuthStore()

    await store.ensureSession()
    await store.ensureSession()

    assert.equal(meCalls, 1)
    assert.deepEqual(store.user, USER)
    assert.equal(store.initialized, true)
  })

  it('clears all state on logout', async () => {
    installAdapter(apiClient, routes())
    const store = useAuthStore()
    await store.login('user@example.com', 'password123')

    store.logout()

    assert.equal(store.user, null)
    assert.equal(store.token, null)
    assert.equal(store.isAuthenticated, false)
    assert.equal(getToken(), null)
  })
})
