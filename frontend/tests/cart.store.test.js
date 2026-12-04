import assert from 'node:assert/strict'
import { beforeEach, describe, it } from 'node:test'

import { createPinia, setActivePinia } from 'pinia'

import apiClient from '../src/api/client.js'
import { useCartStore } from '../src/stores/cart.js'
import { getCartToken } from '../src/utils/storage.js'
import { installAdapter, installBrowserGlobals } from './helpers.js'

const browser = installBrowserGlobals()

const CART = {
  items: [
    {
      product_id: 1,
      name: 'Смартфон',
      slug: 'smartphone',
      price: '29990.00',
      stock: 10,
      quantity: 2,
      line_total: '59980.00',
    },
  ],
  total: '59980.00',
}

describe('cart store', () => {
  beforeEach(() => {
    browser.localStorage.clear()
    setActivePinia(createPinia())
  })

  it('loads the cart and computes the item count', async () => {
    installAdapter(apiClient, { '/cart': { data: CART } })
    const store = useCartStore()

    await store.fetchCart()

    assert.equal(store.items.length, 1)
    assert.equal(store.itemCount, 2)
    assert.equal(store.total, '59980.00')
  })

  it('moves a guest cart into the account and clears the guest token', async () => {
    browser.localStorage.setItem('cart_token', '11111111-1111-4111-8111-111111111111')
    installAdapter(apiClient, { '/cart/merge': { data: CART } })
    const store = useCartStore()

    await store.mergeGuest()

    assert.equal(store.items.length, 1)
    assert.equal(getCartToken(), null)
  })

  it('adds exactly one item when quantity is omitted', async () => {
    let body = null
    installAdapter(apiClient, {
      '/cart/items': (config) => {
        body = JSON.parse(config.data)
        return { data: CART }
      },
    })
    const store = useCartStore()

    await store.addItem(1)

    assert.equal(body.product_id, 1)
    assert.equal(body.quantity, 1)
  })

  it('exposes backend errors to the view', async () => {
    installAdapter(apiClient, {
      '/cart/items': { status: 409, data: { detail: 'Not enough stock for Смартфон' } },
    })
    const store = useCartStore()

    await assert.rejects(store.addItem(1, 99))

    assert.equal(store.error, 'Not enough stock for Смартфон')
  })
})
