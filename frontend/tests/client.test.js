import assert from 'node:assert/strict'
import { beforeEach, describe, it } from 'node:test'

import apiClient, { UNAUTHORIZED_EVENT } from '../src/api/client.js'
import { getToken, setToken } from '../src/utils/storage.js'
import { installBrowserGlobals, okResponse, failedResponse } from './helpers.js'

const browser = installBrowserGlobals()

function captureAdapter(seen) {
  apiClient.defaults.adapter = async (config) => {
    seen.push(config)
    return okResponse(config, {})
  }
}

describe('api client', () => {
  beforeEach(() => {
    browser.localStorage.clear()
    apiClient.defaults.adapter = undefined
  })

  it('attaches the bearer token to requests', async () => {
    setToken('jwt-abc')
    const seen = []
    captureAdapter(seen)

    await apiClient.get('/orders')

    assert.equal(seen[0].headers.Authorization, 'Bearer jwt-abc')
  })

  it('sends the guest cart token only to cart endpoints', async () => {
    setToken('jwt-abc')
    browser.localStorage.setItem('cart_token', 'cart-123')
    const seen = []
    captureAdapter(seen)

    await apiClient.get('/orders')
    await apiClient.get('/cart')

    assert.equal(seen[0].headers['X-Cart-Token'], undefined)
    assert.equal(seen[1].headers['X-Cart-Token'], 'cart-123')
  })

  it('clears the token and emits an event on a 401 response', async () => {
    setToken('expired-token')
    apiClient.defaults.adapter = async (config) => {
      throw failedResponse(config, 401, 'Invalid or expired token')
    }

    let notified = 0
    const listener = () => {
      notified += 1
    }
    browser.window.addEventListener(UNAUTHORIZED_EVENT, listener)

    await assert.rejects(apiClient.get('/orders'))

    browser.window.removeEventListener(UNAUTHORIZED_EVENT, listener)
    assert.equal(getToken(), null)
    assert.equal(notified, 1)
  })

  it('does not log the user out when login itself returns 401', async () => {
    setToken('existing-token')
    apiClient.defaults.adapter = async (config) => {
      throw failedResponse(config, 401, 'Invalid email or password')
    }

    let notified = 0
    const listener = () => {
      notified += 1
    }
    browser.window.addEventListener(UNAUTHORIZED_EVENT, listener)

    await assert.rejects(apiClient.post('/auth/login', { email: 'a@b.c', password: 'bad' }))

    browser.window.removeEventListener(UNAUTHORIZED_EVENT, listener)
    assert.equal(getToken(), 'existing-token')
    assert.equal(notified, 0)
  })
})
