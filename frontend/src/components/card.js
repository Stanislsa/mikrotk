import { getTemplate } from '../templates/index.js';
import { renderIcons } from '../utils/icons.js';
import { setContent } from '../utils/dom.js';

export class Card {
  constructor(container, options = {}) {
    this.container = typeof container === 'string' ? document.querySelector(container) : container;
    this.title = options.title || '';
    this.subtitle = options.subtitle || '';
    this.content = options.content || '';
    this.footer = options.footer || '';
    this.actions = options.actions || [];
    this.variant = options.variant || 'default';
    this.abortController = new AbortController();
    this.eventsAttached = false;
    this.ready = this.render();
    this.attachEvents();
  }

  async render() {
    if (!this.container) return;
    this.container.innerHTML = getTemplate('card');
    this.container.className = `card card-${this.variant}`;
    const title = this.container.querySelector('.card-title h3');
    const subtitle = this.container.querySelector('.card-subtitle');
    if (title) title.textContent = this.title;
    if (subtitle) subtitle.textContent = this.subtitle;
    if (!this.title && !this.subtitle) this.container.querySelector('.card-header')?.remove();
    else if (!this.title) title?.remove();
    else if (!this.subtitle) subtitle?.remove();
    const actions = this.container.querySelector('.card-actions');
    if (actions) {
      actions.replaceChildren(...this.actions.map((action) => this.renderAction(action)));
      if (!this.actions.length) actions.remove();
    }
    setContent(this.container.querySelector('.card-body'), this.content);
    const footer = this.container.querySelector('.card-footer');
    if (footer) { setContent(footer, this.footer); if (!this.footer) footer.remove(); }
    this.attachEvents();
    renderIcons();
  }

  renderAction(action) {
    const button = document.createElement('button'); button.type = 'button';
    button.className = `btn btn-sm ${action.variant || 'btn-secondary'}`;
    button.dataset.action = String(action.id || ''); button.disabled = Boolean(action.disabled);
    if (action.icon) { const icon = document.createElement('i'); icon.dataset.lucide = String(action.icon); button.append(icon); }
    const label = document.createElement('span'); label.textContent = action.label == null ? '' : String(action.label); button.append(label);
    return button;
  }

  attachEvents() {
    if (!this.container || this.eventsAttached) return;
    this.eventsAttached = true;
    this.container.addEventListener('click', (event) => {
      const target = event.target instanceof Element ? event.target : event.target.parentElement;
      const button = target?.closest('[data-action]');
      if (button && this.container.contains(button)) this.handleAction(button.dataset.action, event);
    }, { signal: this.abortController.signal });
  }

  handleAction(action, event) {
    this.container?.dispatchEvent(new CustomEvent('card-action', { bubbles: true, detail: { action, event } }));
  }

  setContent(content) { this.content = content; setContent(this.container?.querySelector('.card-body'), content); }
  async setTitle(title) { this.title = title; await this.render(); }
  setVariant(variant) { this.variant = variant; if (this.container) this.container.className = `card card-${variant}`; }
  destroy() { this.abortController.abort(); this.eventsAttached = false; }
}
