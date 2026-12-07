import { renderIcons } from '../utils/icons.js';

export class Notification {
  constructor(options = {}) {
    this.position = options.position || 'top-right';
    this.duration = options.duration ?? 4000;
    this.ownsContainer = !document.querySelector('.notification-container');
    this.container = this.createContainer();
    this.timers = new Map();
  }

  createContainer() {
    let container = document.querySelector('.notification-container');
    if (!container) {
      container = document.createElement('div');
      container.className = `notification-container notification-${this.position}`;
      container.setAttribute('aria-live', 'polite');
      container.setAttribute('aria-relevant', 'additions text');
      document.body.append(container);
    }
    return container;
  }

  show(message, options = {}) {
    const type = ['success', 'error', 'warning', 'info'].includes(options.type) ? options.type : 'info';
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.setAttribute('role', type === 'error' ? 'alert' : 'status');
    const content = document.createElement('div'); content.className = 'notification-content';
    if (options.title) { const title = document.createElement('div'); title.className = 'notification-title'; title.textContent = String(options.title); content.append(title); }
    const messageElement = document.createElement('div'); messageElement.className = 'notification-message';
    messageElement.textContent = message == null ? '' : String(message); content.append(messageElement);
    const actions = Array.isArray(options.actions) ? options.actions : [];
    if (actions.length) {
      const actionContainer = document.createElement('div'); actionContainer.className = 'notification-actions';
      actions.forEach((action) => {
        const button = document.createElement('button'); button.type = 'button';
        button.className = `btn btn-sm ${action.variant || 'btn-secondary'}`;
        button.textContent = action.label == null ? '' : String(action.label);
        button.addEventListener('click', (event) => action.handler?.(event));
        actionContainer.append(button);
      });
      content.append(actionContainer);
    }
    const close = document.createElement('button'); close.type = 'button'; close.className = 'notification-close';
    close.setAttribute('aria-label', 'Fermer la notification');
    const closeIcon = document.createElement('i'); closeIcon.dataset.lucide = 'x'; close.append(closeIcon);
    close.addEventListener('click', () => this.dismiss(notification));
    notification.append(content, close); this.container.append(notification);
    requestAnimationFrame(() => notification.classList.add('show'));
    renderIcons();
    const duration = options.duration ?? this.duration;
    if (duration > 0) this.timers.set(notification, setTimeout(() => this.dismiss(notification), duration));
    return notification;
  }

  success(message, options = {}) { return this.show(message, { ...options, type: 'success' }); }
  error(message, options = {}) { return this.show(message, { ...options, type: 'error' }); }
  warning(message, options = {}) { return this.show(message, { ...options, type: 'warning' }); }
  info(message, options = {}) { return this.show(message, { ...options, type: 'info' }); }

  dismiss(notification) {
    if (!notification || notification.dataset.closing === 'true') return;
    const timer = this.timers.get(notification);
    if (timer) clearTimeout(timer);
    notification.dataset.closing = 'true';
    notification.classList.remove('show'); notification.classList.add('hide');
    this.timers.set(notification, setTimeout(() => {
      this.timers.delete(notification);
      notification.remove();
    }, 300));
  }

  clear() { this.container.querySelectorAll('.notification').forEach((item) => this.dismiss(item)); }

  destroy() {
    for (const [notification, timer] of this.timers) { clearTimeout(timer); notification.remove(); }
    this.timers.clear();
    if (this.ownsContainer) this.container.remove();
  }
}

export const notify = new Notification();
