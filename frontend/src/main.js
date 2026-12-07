import './styles/main.css';
import { Sidebar } from './components/sidebar.js';
import { Header } from './components/header.js';
import { notify } from './components/notification.js';
import { Router } from './router.js';
import { renderIcons } from './utils/icons.js';
import { storage, STORAGE_KEYS } from './utils/storage.js';
import { auth } from './services/auth.js';

const navigationItems = [
  { group: 'Vue générale', items: [{ id: 'dashboard', label: 'Tableau de bord', icon: 'layout-dashboard', href: '/dashboard', available: true }] },
  { group: 'Infrastructure', items: [
    ['routers','Routeurs','router','/routers'], ['interfaces','Interfaces','network','/interfaces'], ['addresses','Adresses IP','network','/addresses'], ['bridges','Bridges & VLAN','network','/bridges'], ['dhcp','DHCP','server','/dhcp'], ['dns','DNS','globe','/dns'], ['routing','Routage','network','/routing'], ['nat','NAT','globe','/nat'], ['firewall','Firewall','shield','/firewall'], ['hotspot','HotSpot','wifi','/hotspot'], ['radius','RADIUS','shield','/radius'], ['network-users','Usagers réseau','users','/network-users'],
  ].map(([id,label,icon,href]) => ({ id,label,icon,href,available:id==='routers',permission:id==='routers'?'routers.read':undefined })) },
  { group: 'Opérations', items: [['diagnostics','Diagnostics','activity','/diagnostics'],['backups','Sauvegardes','hard-drive','/backups'],['events','Journaux & événements','list','/events']].map(([id,label,icon,href]) => ({id,label,icon,href,available:false})) },
  { group: 'Administration', items: [
    { id:'users',label:'Comptes',icon:'users',href:'/admin/users',permission:'users.read',available:true },
    { id:'roles',label:'Rôles & permissions',icon:'shield',href:'/admin/roles',permission:'roles.read',available:true },
    { id:'sessions',label:'Sessions',icon:'user',href:'/admin/sessions',available:true },
    { id:'settings',label:'Préférences',icon:'settings',href:'/settings',available:true },
  ] },
];

class App {
  constructor() {
    this.sidebar = null;
    this.header = null;
    this.router = null;
    this.renderSequence = 0;
    this.pageCleanup = null;
    this.events = new AbortController();
    this.handleUnauthorized = () => {
      if (!auth.user) return;
      auth.clear();
      notify.warning('Votre session a expiré. Connectez-vous à nouveau.');
      void this.router?.navigate('/login', { replace: true });
    };
    this.ready = this.init();
  }

  async init() {
    this.initTheme();
    const sidebarRoot = document.querySelector('#sidebar');
    const headerRoot = document.querySelector('#header');
    if (!sidebarRoot || !headerRoot || !document.querySelector('#content')) {
      throw new Error('La structure principale de l’application est incomplète.');
    }

    this.router = new Router((route, path) => this.renderRoute(route, path));
    this.sidebar = new Sidebar(sidebarRoot, {
      items: navigationItems,
      activeItem: 'dashboard',
      onItemClick: (_id, href) => { void this.router.navigate(href); },
    });
    await this.sidebar.ready;

    this.header = new Header(headerRoot, {
      title: 'Tableau de bord',
      subtitle: 'Vue d’ensemble de votre infrastructure',
      actions: [{ id: 'refresh', icon: 'refresh-cw', variant: 'btn-secondary', label: 'Actualiser' }],
    });
    await this.header.ready;
    headerRoot.addEventListener('header-action', (event) => this.handleHeaderAction(event.detail.action), { signal: this.events.signal });

    window.addEventListener('api:unauthorized', this.handleUnauthorized);
    try { await auth.refresh(); }
    catch (error) { console.error('Échec de la restauration de session:', error); }
    await this.sidebar.updateItems(navigationItems.map((group) => ({
      ...group,
      items: group.items.filter((item) => !item.permission || auth.user?.permissions?.includes(item.permission)),
    })));

    await this.router.start();
  }

  initTheme() {
    if (storage.get(STORAGE_KEYS.THEME, 'light') === 'dark') document.documentElement.classList.add('dark');
  }

  async renderRoute(route, path) {
    if (route?.id !== 'login' && !auth.user) {
      if (path !== '/login') await this.router?.navigate('/login', { replace: true });
      return;
    }
    if (route?.id === 'login' && auth.user) {
      await this.router?.navigate('/dashboard', { replace: true });
      return;
    }
    const sequence = ++this.renderSequence;
    const content = document.querySelector('#content');
    if (!content) return;
    const sidebarRoot = document.querySelector('#sidebar');
    const headerRoot = document.querySelector('#header');
    if (sidebarRoot) sidebarRoot.hidden = route?.id === 'login';
    if (headerRoot) headerRoot.hidden = route?.id === 'login';
    await this.header?.setUser(auth.user ? { name: auth.user.display_name, email: auth.user.username } : null);
    await this.sidebar?.setActiveItem(route?.id);
    await this.header?.setHeading(route?.title || 'Page introuvable', route?.subtitle || path || '');
    if (sequence !== this.renderSequence) return;
    if (route?.permission && !auth.user?.permissions?.includes(route.permission)) {
      this.renderMessage(content, 'Accès restreint', `Cette page requiert la permission ${route.permission}.`, '403');
      return;
    }
    this.pageCleanup?.();
    this.pageCleanup = null;
    content.replaceChildren();

    if (!route) {
      this.renderMessage(content, 'Page introuvable', 'Cette adresse ne correspond à aucune route de l’application.', '404');
      return;
    }
    if (!route.load) {
      this.renderMessage(content, route.title, 'Ce module n’est pas encore disponible. Aucune donnée métier n’est affichée.', 'En préparation');
      return;
    }

    const loading = document.createElement('p');
    loading.className = 'route-loading'; loading.setAttribute('role', 'status'); loading.textContent = 'Chargement…';
    content.append(loading);
    try {
      const page = await route.load();
      if (sequence !== this.renderSequence) return;
      content.replaceChildren();
      const cleanup = await page.default(content, {
        onLogin: () => this.router.navigate('/dashboard', { replace: true }),
        route,
      });
      if (sequence !== this.renderSequence) { cleanup?.(); return; }
      this.pageCleanup = cleanup;
      renderIcons();
    } catch (error) {
      if (sequence !== this.renderSequence) return;
      console.error(`Échec du chargement de la route ${path}:`, error);
      this.renderMessage(content, 'Erreur de chargement', 'La page n’a pas pu être chargée. Réessayez ou consultez les journaux.', 'Erreur');
    }
  }

  renderMessage(container, title, message, badge) {
    const section = document.createElement('section'); section.className = 'card route-message';
    const body = document.createElement('div'); body.className = 'card-body';
    const status = document.createElement('p'); status.className = 'route-status'; status.textContent = badge;
    const heading = document.createElement('h2'); heading.textContent = title;
    const description = document.createElement('p'); description.textContent = message;
    body.append(status, heading, description); section.append(body); container.replaceChildren(section);
  }

  handleHeaderAction(action) {
    if (action === 'refresh') void this.router?.dispatch(window.location.pathname);
    if (action === 'logout') void this.logout();
    if (action === 'settings') void this.router?.navigate('/settings');
  }

  async logout() {
    try {
      await auth.logout();
      notify.success('Déconnexion effectuée');
      await this.router?.navigate('/login', { replace: true });
    } catch (error) {
      notify.error(error.message || 'La déconnexion a échoué.');
    }
  }

  destroy() {
    this.pageCleanup?.();
    this.events.abort();
    window.removeEventListener('api:unauthorized', this.handleUnauthorized);
    this.router?.destroy(); this.sidebar?.destroy(); this.header?.destroy();
  }
}

async function bootstrap() {
  try {
    const app = new App();
    await app.ready;
    window.app = app;
  } catch (error) {
    console.error('Échec de l’initialisation de l’application:', error);
    const content = document.querySelector('#content');
    if (content) content.textContent = 'L’application n’a pas pu démarrer. Consultez les journaux.';
  }
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bootstrap, { once: true });
else void bootstrap();
