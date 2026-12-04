import assert from 'node:assert/strict'
import { beforeEach, describe, it } from 'node:test'

import { createPinia, setActivePinia } from 'pinia'

import apiClient from '../src/api/client.js'
import { useOrdersStore } from '../src/stores/orders.js'
import { installAdapter, installBrowserGlobals } from './helpers.js'

installBrowserGlobals()

const SESSION = {
  payment_id: 'pt_123',
  checkout_url: 'http://localhost:8100/pay/pt_123',
  amount: '1999.00',
  currency: 'RUB',
}

describe('orders store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('starts checkout and returns the PayTest session', async () => {
    installAdapter(apiClient, { '/orders/checkout': { data: SESSION } })
    const store = useOrdersStore()

    const session = await store.startCheckout()

    assert.equal(session.payment_id, 'pt_123')
    assert.equal(session.checkout_url, 'http://localhost:8100/pay/pt_123')
    assert.deepEqual(store.orders, [])
    assert.equal(store.error, null)
  })

  it('exposes checkout errors', async () => {
    installAdapter(apiClient, {
      '/orders/checkout': { status: 503, data: { detail: 'Payment service is unavailable' } },
    })
    const store = useOrdersStore()

    await assert.rejects(store.startCheckout())
    assert.equal(store.error, 'Сервис оплаты недоступен. Попробуйте позже.')
  })
})
