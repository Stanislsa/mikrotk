import { getTemplate } from '../templates/index.js';
import { renderIcons } from '../utils/icons.js';

export class Header {
  constructor(container, options = {}) {
    this.container = typeof container === 'string' ? document.querySelector(container) : container;
    this.title = options.title || 'Tableau de bord';
    this.subtitle = options.subtitle || '';
    this.actions = options.actions || [];
    this.user = options.user || null;
    this.abortController = new AbortController();
    this.eventsAttached = false;
    this.ready = this.init();
  }

  async init() { await this.render(); this.attachEvents(); }

  async render() {
    if (!this.container) return;
    this.container.innerHTML = getTemplate('header');
    const title = this.container.querySelector('.header-title h1');
    if (title) title.textContent = this.title;
    const subtitle = this.container.querySelector('.header-subtitle');
    if (subtitle) {
      subtitle.textContent = this.subtitle;
      subtitle.hidden = !this.subtitle;
    }
    const actions = this.container.querySelector('.header-actions');
    if (actions) {
      actions.replaceChildren(...this.actions.map((action) => this.renderAction(action)));
      if (this.user) actions.append(this.renderUser());
    }
    this.attachEvents();
    renderIcons();
  }

  renderAction(action) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = `btn ${action.variant || 'btn-secondary'} ${action.size || 'btn-sm'}`;
    button.dataset.action = String(action.id || '');
    if (action.label) button.setAttribute('aria-label', String(action.label));
    button.disabled = Boolean(action.disabled);
    if (action.icon) { const icon = document.createElement('i'); icon.dataset.lucide = String(action.icon); button.append(icon); }
    const label = document.createElement('span'); label.textContent = action.label == null ? '' : String(action.label); button.append(label);
    return button;
  }

  renderUser() {
    const menu = document.createElement('div'); menu.className = 'user-menu';
    const avatar = document.createElement('button'); avatar.type = 'button'; avatar.className = 'user-avatar';
    avatar.setAttribute('aria-label', 'Menu utilisateur'); avatar.setAttribute('aria-expanded', 'false');
    const initial = document.createElement('span'); initial.textContent = String(this.user.name || 'U').charAt(0).toUpperCase(); avatar.append(initial);
    const dropdown = document.createElement('div'); dropdown.className = 'user-dropdown';
    const info = document.createElement('div'); info.className = 'user-info';
    const name = document.createElement('span'); name.className = 'user-name'; name.textContent = this.user.name || 'Utilisateur';
    const email = document.createElement('span'); email.className = 'user-email'; email.textContent = this.user.email || '';
    info.append(name, email);
    const choices = [['settings', 'Préférences', 'settings'], ['logout', 'Déconnexion', 'log-out']];
    dropdown.append(info);
    choices.forEach(([id, label, iconName]) => {
      const button = document.createElement('button'); button.type = 'button'; button.className = 'dropdown-item'; button.dataset.action = id;
      const icon = document.createElement('i'); icon.dataset.lucide = iconName;
      const text = document.createElement('span'); text.textContent = label; button.append(icon, text); dropdown.append(button);
    });
    menu.append(avatar, dropdown); return menu;
  }

  attachEvents() {
    if (!this.container || this.eventsAttached) return;
    this.eventsAttached = true;
    this.container.addEventListener('click', (event) => {
      const target = event.target instanceof Element ? event.target : event.target.parentElement;
      const actionButton = target?.closest('[data-action]');
      if (actionButton && this.container.contains(actionButton)) {
        this.handleAction(actionButton.dataset.action, event); return;
      }
      const avatar = target?.closest('.user-avatar');
      if (avatar) {
        const dropdown = this.container.querySelector('.user-dropdown');
        const expanded = dropdown?.classList.toggle('active') || false;
        avatar.setAttribute('aria-expanded', String(expanded));
      }
    }, { signal: this.abortController.signal });
    document.addEventListener('click', (event) => {
      if (!this.container.contains(event.target)) {
        this.container.querySelector('.user-dropdown')?.classList.remove('active');
        this.container.querySelector('.user-avatar')?.setAttribute('aria-expanded', 'false');
      }
    }, { signal: this.abortController.signal });
    document.addEventListener('keydown', (event) => {
      if (event.key !== 'Escape') return;
      this.container.querySelector('.user-dropdown')?.classList.remove('active');
      this.container.querySelector('.user-avatar')?.setAttribute('aria-expanded', 'false');
    }, { signal: this.abortController.signal });
  }

  handleAction(action, event) {
    this.container?.dispatchEvent(new CustomEvent('header-action', { bubbles: true, detail: { action, event } }));
  }

  async setHeading(title, subtitle = '') { this.title = title; this.subtitle = subtitle; await this.render(); }
  async setTitle(title) { this.title = title; await this.render(); }
  async setSubtitle(subtitle) { this.subtitle = subtitle; await this.render(); }
  async updateActions(actions) { this.actions = Array.isArray(actions) ? actions : []; await this.render(); }
  async setUser(user) { this.user = user; await this.render(); }
  destroy() { this.abortController.abort(); this.eventsAttached = false; }
}
