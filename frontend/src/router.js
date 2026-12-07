const unavailable = (title, endpoint) => ({ title, endpoint, load: () => import('./pages/unavailable.js') });
const definitions = [
  { id: 'login', path: '/login', title: 'Connexion', subtitle: 'Authentification requise', load: () => import('./pages/login.js') },
  { id: 'dashboard', path: '/dashboard', title: 'Vue d’ensemble', subtitle: 'État de la plateforme', load: () => import('./pages/dashboard/index.js') },
  { id: 'routers', path: '/routers', title: 'Routeurs MikroTik', subtitle: 'Inventaire et accès RouterOS', permission: 'routers.read', load: () => import('./pages/routers/index.js') },
  ...[
    ['interfaces', '/interfaces', 'Interfaces réseau', '/routers/{router_id}/interfaces'],
    ['addresses', '/addresses', 'Adresses IP', '/routers/{router_id}/ip/addresses'],
    ['bridges', '/bridges', 'Bridges et VLAN', '/routers/{router_id}/bridge'],
    ['dhcp', '/dhcp', 'DHCP', '/routers/{router_id}/dhcp'],
    ['dns', '/dns', 'DNS', '/routers/{router_id}/dns'],
    ['routing', '/routing', 'Routage', '/routers/{router_id}/routes'],
    ['nat', '/nat', 'NAT', '/routers/{router_id}/firewall/nat'],
    ['firewall', '/firewall', 'Pare-feu', '/routers/{router_id}/firewall/filter'],
    ['hotspot', '/hotspot', 'HotSpot', '/routers/{router_id}/hotspot'],
    ['radius', '/radius', 'RADIUS', '/routers/{router_id}/radius'],
    ['network-users', '/network-users', 'Utilisateurs réseau', '/routers/{router_id}/hotspot/users'],
    ['diagnostics', '/diagnostics', 'Diagnostics', '/routers/{router_id}/network/ping'],
    ['backups', '/backups', 'Sauvegardes', '/routers/{router_id}/backups'],
    ['events', '/events', 'Journaux et événements', '/events'],
  ].map(([id, path, title, endpoint]) => ({ id, path, subtitle: 'Module en attente de son contrat backend', ...unavailable(title, endpoint) })),
  { id: 'dhcp', path: '/network/dhcp', title: 'DHCP', subtitle: 'Module en attente de son contrat backend', ...unavailable('DHCP', '/routers/{router_id}/dhcp') },
  { id: 'arp', path: '/network/arp', title: 'Table ARP', subtitle: 'Module en attente de son contrat backend', ...unavailable('Table ARP', '/routers/{router_id}/arp') },
  { id: 'users', path: '/admin/users', title: 'Comptes administrateurs', subtitle: 'Gestion des accès', permission: 'users.read', load: () => import('./pages/admin/users.js') },
  { id: 'roles', path: '/admin/roles', title: 'Rôles et permissions', subtitle: 'Catalogue des accès', permission: 'roles.read', load: () => import('./pages/admin/roles.js') },
  { id: 'sessions', path: '/admin/sessions', title: 'Sessions', subtitle: 'Sécurité du compte', load: () => import('./pages/admin/sessions.js') },
  { id: 'settings', path: '/settings', title: 'Préférences', subtitle: 'Préférences locales', load: () => import('./pages/settings.js') },
];

export const routes = Object.freeze(definitions.map((route) => Object.freeze(route)));
const routesByPath = new Map(routes.map((route) => [route.path, route]));

export function normalizePath(pathname) {
  let path;
  try { path = decodeURIComponent(new URL(pathname, 'http://localhost').pathname); }
  catch { return null; }
  if (!path.startsWith('/') || path.startsWith('//')) return null;
  return path.length > 1 ? path.replace(/\/+$/, '') : path;
}

export function routeForPath(pathname) {
  const path = normalizePath(pathname);
  return path ? routesByPath.get(path) ?? null : null;
}

export class Router {
  constructor(onRoute) {
    this.onRoute = onRoute;
    this.started = false;
    this.handlePopState = () => { void this.dispatch(window.location.pathname); };
  }
  start() {
    if (!this.started) { window.addEventListener('popstate', this.handlePopState); this.started = true; }
    if (normalizePath(window.location.pathname) === '/') return this.navigate('/dashboard', { replace: true, state: window.history.state || {} });
    return this.dispatch(window.location.pathname);
  }
  async navigate(path, { replace = false, state = {} } = {}) {
    const normalized = normalizePath(path);
    if (!normalized) return this.dispatch('/__invalid__');
    if (replace) window.history.replaceState(state, '', normalized); else window.history.pushState(state, '', normalized);
    return this.dispatch(normalized);
  }
  async dispatch(pathname) {
    const path = normalizePath(pathname); return this.onRoute(path ? routeForPath(path) : null, path);
  }
  destroy() { if (this.started) window.removeEventListener('popstate', this.handlePopState); this.started = false; }
}
