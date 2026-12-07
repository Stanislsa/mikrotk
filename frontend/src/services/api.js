const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';
const DEFAULT_TIMEOUT_MS = 15_000;

export class ApiService {
  constructor(baseUrl = API_BASE_URL, { timeout = DEFAULT_TIMEOUT_MS } = {}) {
    this.baseUrl = String(baseUrl).replace(/\/+$/, '');
    this.timeout = timeout;
    this.defaultHeaders = { Accept: 'application/json' };
    this.csrfToken = null;
  }

  buildUrl(endpoint, query = {}) {
    const path = `${this.baseUrl}/${String(endpoint).replace(/^\/+/, '')}`;
    const params = new URLSearchParams();
    Object.entries(query || {}).forEach(([key, value]) => {
      if (value == null) return;
      if (Array.isArray(value)) value.forEach((entry) => params.append(key, String(entry)));
      else params.set(key, String(value));
    });
    const search = params.toString();
    return search ? `${path}?${search}` : path;
  }

  async handleResponse(response) {
    const text = response.status === 204 || response.status === 205 ? '' : await response.text();
    let payload = text || null;
    if (text) {
      try { payload = JSON.parse(text); } catch { /* réponse texte */ }
    }
    if (!response.ok) {
      const detail = payload && typeof payload === 'object'
        ? payload.error?.message ?? payload.detail ?? payload.message : null;
      const message = Array.isArray(detail)
        ? detail.map((item) => item.msg || JSON.stringify(item)).join('; ')
        : typeof detail === 'string' ? detail : `Erreur HTTP ${response.status}`;
      throw new ApiError(response.status, message, payload);
    }
    return payload;
  }

  async request(method, endpoint, data, options = {}) {
    const { headers = {}, query, timeout = this.timeout, signal, ...fetchOptions } = options;
    const requestHeaders = { ...this.defaultHeaders, ...headers };
    const normalizedMethod = method.toUpperCase();
    try {
    if (!['GET', 'HEAD', 'OPTIONS'].includes(normalizedMethod)) {
      if (!this.csrfToken && !String(endpoint).replace(/^\/+/, '').startsWith('auth/csrf')) {
        const csrfResponse = await this.get('/auth/csrf');
        this.setCsrfToken(csrfResponse?.csrf_token);
      }
      if (this.csrfToken && !Object.keys(requestHeaders).some((key) => key.toLowerCase() === 'x-csrf-token')) {
        requestHeaders['X-CSRF-Token'] = this.csrfToken;
      }
    }
    const config = { ...fetchOptions, method: normalizedMethod, headers: requestHeaders, credentials: 'include' };
    if (data !== undefined) {
      config.body = JSON.stringify(data);
      if (!Object.keys(requestHeaders).some((key) => key.toLowerCase() === 'content-type')) {
        requestHeaders['Content-Type'] = 'application/json';
      }
    }
    if (signal) config.signal = signal;
    else if (timeout > 0) config.signal = AbortSignal.timeout(timeout);
      const result = await this.handleResponse(await fetch(this.buildUrl(endpoint, query), config));
      if (normalizedMethod === 'POST' && String(endpoint).replace(/^\/+/, '') === 'auth/login' && result?.csrf_token) {
        this.setCsrfToken(result.csrf_token);
      }
      return result;
    } catch (error) {
      if (error instanceof ApiError) this.dispatchApiError(error, endpoint);
      if (error.name === 'TimeoutError') throw new Error(`La requête a dépassé ${timeout} ms.`, { cause: error });
      if (error.name === 'AbortError') throw new Error('La requête a été interrompue.', { cause: error });
      if (error instanceof TypeError) throw new Error('Réseau indisponible ou serveur API inaccessible.', { cause: error });
      throw error;
    }
  }

  setCsrfToken(token) { this.csrfToken = typeof token === 'string' && token ? token : null; }
  clearCsrfToken() { this.csrfToken = null; }

  dispatchApiError(error, endpoint) {
    if (typeof window === 'undefined' || typeof window.dispatchEvent !== 'function' || typeof CustomEvent === 'undefined') return;
    if (error.status === 401 && String(endpoint).replace(/^\/+/, '') === 'auth/login') return;
    if (error.status === 401 || error.status === 403) {
      window.dispatchEvent(new CustomEvent(error.status === 401 ? 'api:unauthorized' : 'api:forbidden', {
        detail: { status: error.status, endpoint: String(endpoint) },
      }));
    }
  }

  get(endpoint, options = {}) { return this.request('GET', endpoint, undefined, options); }
  post(endpoint, data, options = {}) { return this.request('POST', endpoint, data, options); }
  put(endpoint, data, options = {}) { return this.request('PUT', endpoint, data, options); }
  patch(endpoint, data, options = {}) { return this.request('PATCH', endpoint, data, options); }
  delete(endpoint, options = {}) { return this.request('DELETE', endpoint, undefined, options); }
}

export class ApiError extends Error {
  constructor(status, message, payload = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.payload = payload;
  }
}

export const api = new ApiService();
export const healthCheck = () => api.get('/health');

export const usersApi = {
  list: (query = {}) => api.get('/users', { query }),
  get: (id) => api.get(`/users/${encodeURIComponent(id)}`),
  create: (data) => api.post('/users', data),
  update: (id, data) => api.patch(`/users/${encodeURIComponent(id)}`, data),
  deactivate: (id) => api.delete(`/users/${encodeURIComponent(id)}`),
};

export const administrationApi = {
  roles: () => api.get('/roles'),
  permissions: () => api.get('/permissions'),
  sessions: () => api.get('/auth/sessions'),
  revokeSession: (id) => api.delete(`/auth/sessions/${encodeURIComponent(id)}`),
};

export const routersApi = {
  list: (query = {}) => api.get('/routers', { query }),
  get: (id) => api.get(`/routers/${encodeURIComponent(id)}`),
  create: (data) => api.post('/routers', data),
  update: (id, data) => api.patch(`/routers/${encodeURIComponent(id)}`, data),
  delete: (id) => api.delete(`/routers/${encodeURIComponent(id)}`),
  testConnection: (id) => api.post(`/routers/${encodeURIComponent(id)}/test-connection`),
  systemInfo: (id) => api.get(`/routers/${encodeURIComponent(id)}/system-info`),
};

export const interfacesApi = {
  list: (routerId) => api.get(`/routers/${encodeURIComponent(routerId)}/interfaces`),
  enable: (routerId, name) => api.post(`/routers/${encodeURIComponent(routerId)}/interfaces/${encodeURIComponent(name)}/enable`),
  disable: (routerId, name) => api.post(`/routers/${encodeURIComponent(routerId)}/interfaces/${encodeURIComponent(name)}/disable`),
};

export default api;
