import { AxiosError } from 'axios'

let installedGlobals = null

/**
 * Node has no localStorage/EventTarget-backed window. The modules under test
 * access both lazily, so installing the stubs before calling them is enough.
 *
 * The stubs are a process-wide singleton: test files share one Node process
 * with `--test-isolation=none`, and re-creating the window would leave event
 * listeners attached to an object the modules no longer use.
 */
export function installBrowserGlobals() {
  if (installedGlobals) return installedGlobals

  const values = new Map()

  const localStorage = {
    getItem: (key) => (values.has(key) ? values.get(key) : null),
    setItem: (key, value) => values.set(key, String(value)),
    removeItem: (key) => values.delete(key),
    clear: () => values.clear(),
    key: (index) => [...values.keys()][index] ?? null,
    get length() {
      return values.size
    },
  }

  const windowStub = new EventTarget()

  Object.defineProperty(globalThis, 'localStorage', {
    value: localStorage,
    configurable: true,
    writable: true,
  })
  Object.defineProperty(globalThis, 'window', {
    value: windowStub,
    configurable: true,
    writable: true,
  })

  installedGlobals = { values, localStorage, window: windowStub }
  return installedGlobals
}

export function okResponse(config, data, status = 200) {
  return { data, status, statusText: 'OK', headers: {}, config }
}

export function failedResponse(config, status, detail) {
  return new AxiosError(
    `Request failed with status code ${status}`,
    'ERR_BAD_REQUEST',
    config,
    null,
    {
      data: { detail },
      status,
      statusText: 'Error',
      headers: {},
      config,
    },
  )
}

/**
 * Installs a tiny routing adapter on the shared axios instance.
 * `routes` maps a request path to `{ status, data }` or a function(config).
 */
export function installAdapter(apiClient, routes) {
  apiClient.defaults.adapter = async (config) => {
    const route = routes[config.url]
    if (!route) {
      throw failedResponse(config, 404, `No mock for ${config.url}`)
    }
    const result = typeof route === 'function' ? await route(config) : route
    if (result.status && result.status >= 400) {
      throw failedResponse(config, result.status, result.data?.detail ?? 'error')
    }
    return okResponse(config, result.data, result.status ?? 200)
  }
}
