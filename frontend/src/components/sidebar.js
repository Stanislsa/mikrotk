import { getTemplate } from '../templates/index.js';
import { renderIcons } from '../utils/icons.js';
import { safeHref } from '../utils/dom.js';
import { storage, STORAGE_KEYS } from '../utils/storage.js';

export class Sidebar {
  constructor(container, options = {}) {
    this.container = typeof container === 'string' ? document.querySelector(container) : container;
    this.items = options.items || [];
    this.activeItem = options.activeItem || null;
    this.onItemClick = options.onItemClick || null;
    this.collapsed = options.collapsed ?? Boolean(storage.get(STORAGE_KEYS.SIDEBAR_COLLAPSED, false));
    this.abortController = new AbortController();
    this.ready = this.init();
  }

  async init() {
    await this.render();
    this.attachEvents();
  }

  async render() {
    if (!this.container) return;
    this.container.innerHTML = getTemplate('sidebar');
    const nav = this.container.querySelector('.sidebar-nav');
    nav?.replaceChildren(...this.items.map((entry) => {
      const group = Array.isArray(entry.items) ? entry : { group: '', items: [entry] };
      const section = document.createElement('section'); section.className = 'nav-group';
      const heading = document.createElement('h2'); heading.className = 'nav-group-title'; heading.textContent = group.group || '';
      section.append(heading, ...(group.items || []).map((item) => this.renderNavItem(item)));
      return section;
    }));
    this.container.querySelector('.theme-toggle')?.setAttribute('aria-pressed', String(document.documentElement.classList.contains('dark')));
    this.container.classList.toggle('collapsed', this.collapsed);
    renderIcons();
  }

  renderNavItem(item) {
    const hasChildren = Array.isArray(item.children) && item.children.length > 0;
    const wrapper = document.createElement('div');
    wrapper.className = `nav-item${this.activeItem === item.id ? ' active' : ''}${hasChildren ? ' has-children' : ''}`;
    wrapper.dataset.id = String(item.id);
    const link = document.createElement('a');
    link.className = 'nav-link';
    link.href = safeHref(item.href);
    link.title = `${item.label}${item.available ? '' : ' — en attente du backend'}`;
    link.setAttribute('aria-label', link.title);
    if (this.activeItem === item.id) link.setAttribute('aria-current', 'page');
    if (item.icon) {
      const icon = document.createElement('i');
      icon.dataset.lucide = String(item.icon);
      link.append(icon);
    }
    const label = document.createElement('span');
    label.className = 'nav-text';
    label.textContent = item.label == null ? '' : String(item.label);
    link.append(label);
    if (item.available === false) {
      const marker = document.createElement('span'); marker.className = 'nav-pending'; marker.setAttribute('aria-hidden', 'true'); marker.textContent = '·'; link.append(marker);
    }
    if (hasChildren) {
      const arrow = document.createElement('i');
      arrow.dataset.lucide = 'chevron-down';
      arrow.className = 'nav-arrow';
      link.append(arrow);
    }
    wrapper.append(link);
    if (hasChildren) {
      const children = document.createElement('div');
      children.className = 'nav-children';
      children.append(...item.children.map((child) => this.renderNavItem(child)));
      wrapper.append(children);
    }
    return wrapper;
  }

  attachEvents() {
    if (!this.container || this.eventsAttached) return;
    this.eventsAttached = true;
    const options = { signal: this.abortController.signal };
    this.container.addEventListener('click', (event) => {
      const target = event.target instanceof Element ? event.target : event.target.parentElement;
      if (target?.closest('.sidebar-toggle')) { this.toggle(); return; }
      if (target?.closest('.theme-toggle')) { this.toggleTheme(); return; }
      const link = target?.closest('.nav-link');
      if (!link || !this.container.contains(link)) return;
      event.preventDefault();
      const item = link.closest('.nav-item');
      if (item?.classList.contains('has-children')) item.classList.toggle('expanded');
      this.onItemClick?.(item?.dataset.id, link.getAttribute('href'), event);
    }, options);
  }

  toggle() {
    this.collapsed = !this.collapsed;
    storage.set(STORAGE_KEYS.SIDEBAR_COLLAPSED, this.collapsed);
    this.container?.classList.toggle('collapsed', this.collapsed);
    this.container?.querySelector('.sidebar-toggle')?.setAttribute('aria-expanded', String(!this.collapsed));
  }

  toggleTheme() {
    const enabled = document.documentElement.classList.toggle('dark');
    storage.set(STORAGE_KEYS.THEME, enabled ? 'dark' : 'light');
    this.container?.querySelector('.theme-toggle')?.setAttribute('aria-pressed', String(enabled));
  }

  async setActiveItem(itemId) {
    this.activeItem = itemId;
    this.container?.querySelectorAll('.nav-item').forEach((item) => {
      const active = item.dataset.id === String(itemId);
      item.classList.toggle('active', active);
      const link = item.querySelector('.nav-link');
      if (active) link?.setAttribute('aria-current', 'page');
      else link?.removeAttribute('aria-current');
    });
  }

  async updateItems(items) {
    this.items = Array.isArray(items) ? items : [];
    await this.render();
  }

  destroy() {
    this.abortController.abort();
    this.eventsAttached = false;
  }
}
