export const TOKEN_KEY = 'token'
export const CART_TOKEN_KEY = 'cart_token'

const storage = () => (typeof localStorage === 'undefined' ? null : localStorage)

export function getToken() {
  return storage()?.getItem(TOKEN_KEY) || null
}

export function setToken(token) {
  const store = storage()
  if (!store) return
  if (token) {
    store.setItem(TOKEN_KEY, token)
  } else {
    store.removeItem(TOKEN_KEY)
  }
}

export function getCartToken() {
  return storage()?.getItem(CART_TOKEN_KEY) || null
}

export function setCartToken(token) {
  const store = storage()
  if (!store) return
  if (token) {
    store.setItem(CART_TOKEN_KEY, token)
  } else {
    store.removeItem(CART_TOKEN_KEY)
  }
}

function generateUuid() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (char) => {
    const random = (Math.random() * 16) | 0
    const value = char === 'x' ? random : (random & 0x3) | 0x8
    return value.toString(16)
  })
}

export function ensureCartToken() {
  const existing = getCartToken()
  if (existing) return existing
  const token = generateUuid()
  setCartToken(token)
  return token
}
