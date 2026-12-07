import { afterEach, describe, expect, it, vi } from 'vitest';
import api, { ApiError, ApiService, administrationApi, healthCheck, interfacesApi, routersApi, usersApi } from '../../src/services/api.js';

afterEach(() => vi.unstubAllGlobals());
describe('service HTTP', () => {
  it('appelle la route de santé JSON connue', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{"status":"ok"}', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    await expect(healthCheck()).resolves.toEqual({ status: 'ok' });
    expect(fetchMock.mock.calls[0][0]).toContain('/api/v1/health');
  });
  it('remonte le statut HTTP en cas d’erreur non JSON', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('échec', { status: 503 })));
    await expect(api.get('/health')).rejects.toThrow('HTTP 503');
  });
  it('encode les paramètres de query string', () => {
    const service = new ApiService('/api/v1');
    expect(service.buildUrl('/routers/routeur%201/stats/history', { period: '24 heures' }))
      .toBe('/api/v1/routers/routeur%201/stats/history?period=24+heures');
  });
  it('compose les appels utilisateurs et administration selon les routes backend présentes', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{"items":[],"total":0,"limit":25,"offset":5}', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    await usersApi.list({ limit: 25, offset: 5, search: 'équipe A' });
    expect(fetchMock.mock.calls[0][0]).toContain('/users?limit=25&offset=5&search=');
    expect(new URL(fetchMock.mock.calls[0][0], 'http://local').searchParams.get('search')).toBe('équipe A');
    expect(administrationApi.roles).toBeTypeOf('function');
    expect(administrationApi.permissions).toBeTypeOf('function');
    expect(administrationApi.sessions).toBeTypeOf('function');
  });
  it('compose les routes de gestion RouterOS et encode les identifiants', async () => {
    api.setCsrfToken('csrf-test');
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(new Response('[]', { status: 200 })));
    vi.stubGlobal('fetch', fetchMock);
    await routersApi.list({ search: 'routeur test' });
    await routersApi.get('id/avec espace');
    await routersApi.testConnection('router-1');
    await interfacesApi.disable('router-1', 'ether/1');
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      '/api/v1/routers?search=routeur+test',
      '/api/v1/routers/id%2Favec%20espace',
      '/api/v1/routers/router-1/test-connection',
      '/api/v1/routers/router-1/interfaces/ether%2F1/disable',
    ]);
    api.clearCsrfToken();
  });
  it('accepte une réponse sans corps', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    await expect(api.delete('/resource')).resolves.toBeNull();
  });
  it('inclut les cookies et obtient puis renouvelle le CSRF en mémoire', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response('{"csrf_token":"pre-auth"}', { status: 200 }))
      .mockResolvedValueOnce(new Response('{"user":{"username":"tester"},"csrf_token":"session-csrf"}', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    const service = new ApiService('/api/v1');
    const result = await service.post('/auth/login', { username: 'tester', password: 'password' });
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[0][1].credentials).toBe('include');
    expect(fetchMock.mock.calls[1][1].credentials).toBe('include');
    expect(fetchMock.mock.calls[1][1].headers['X-CSRF-Token']).toBe('pre-auth');
    expect(service.csrfToken).toBe('session-csrf');
    expect(result.user.username).toBe('tester');
  });
  it('expose le statut pour les gestionnaires 401/403', async () => {
    const service = new ApiService('/api/v1');
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{"detail":"permission insuffisante"}', { status: 403 })));
    await expect(service.get('/users')).rejects.toMatchObject({ name: 'ApiError', status: 403 });
    await expect(service.handleResponse(new Response('{"error":{"message":"Indisponible"}}', { status: 503 })))
      .rejects.toBeInstanceOf(ApiError);
  });
});
