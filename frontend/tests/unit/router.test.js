import { afterEach, describe, expect, it, vi } from 'vitest';
import { normalizePath, routeForPath, Router } from '../../src/router.js';
import { safeHref } from '../../src/utils/dom.js';

afterEach(() => vi.unstubAllGlobals());

describe('routage natif', () => {
  it('normalise les chemins et résout les sous-routes explicites', () => {
    expect(normalizePath('/network/dhcp/')).toBe('/network/dhcp');
    expect(routeForPath('/network/dhcp')?.id).toBe('dhcp');
    expect(routeForPath('/absente')).toBeNull();
  });
  it('déclare les parcours d’administration et marque les modules sans API comme indisponibles', () => {
    expect(routeForPath('/admin/users')).toMatchObject({ permission: 'users.read' });
    expect(routeForPath('/admin/roles')?.permission).toBe('roles.read');
    expect(routeForPath('/routers')?.permission).toBe('routers.read');
    expect(routeForPath('/routers')?.load).toBeTypeOf('function');
  });
  it('refuse les URL de navigation externes', () => {
    expect(safeHref('javascript:alert(1)')).toBe('#');
    expect(safeHref('//example.invalid')).toBe('#');
    expect(safeHref('/\\\\example.invalid')).toBe('#');
    expect(safeHref('/dashboard')).toBe('/dashboard');
  });
  it('remplace la racine par le dashboard et suit pushState/popstate', async () => {
    const listeners = new Map(); const location = { pathname: '/' };
    const history = {
      state: { keep: true },
      pushState(state, _title, path) { this.state = state; location.pathname = path; },
      replaceState(state, _title, path) { this.state = state; location.pathname = path; },
    };
    vi.stubGlobal('window', { location, history, addEventListener: (name, fn) => listeners.set(name, fn), removeEventListener: (name) => listeners.delete(name) });
    const visited = vi.fn(); const router = new Router(visited);
    await router.start();
    expect(history.state).toEqual({ keep: true }); expect(location.pathname).toBe('/dashboard');
    expect(visited.mock.lastCall[0].id).toBe('dashboard');
    await router.navigate('/network/dhcp', { state: { selected: 3 } });
    expect(location.pathname).toBe('/network/dhcp'); expect(history.state).toEqual({ selected: 3 });
    location.pathname = '/dashboard'; listeners.get('popstate')(); await Promise.resolve();
    expect(visited.mock.lastCall[0].id).toBe('dashboard');
    router.destroy(); expect(listeners.has('popstate')).toBe(false);
  });
});
