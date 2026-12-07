import { getTemplate } from '../templates/index.js';
import { renderIcons } from '../utils/icons.js';
import { setContent } from '../utils/dom.js';

export class Modal {
  constructor(options = {}) {
    this.id = options.id || `modal-${Date.now()}`;
    this.title = options.title || '';
    this.content = options.content || '';
    this.footer = options.footer || '';
    this.size = options.size || 'medium';
    this.closeOnOverlay = options.closeOnOverlay !== false;
    this.onClose = options.onClose || null;
    this.onConfirm = options.onConfirm || null;
    this.abortController = new AbortController();
    this.destroyed = false;
    this.opened = false;
    this.previousOverflow = '';
    this.element = null;
    this.overlay = null;
    this.ready = this.create();
  }

  create() {
    const fragment = document.createElement('template');
    fragment.innerHTML = getTemplate('modal');
    this.overlay = fragment.content.firstElementChild;
    if (!this.overlay) throw new Error('Le template de la fenêtre modale est invalide.');
    this.overlay.id = this.id;
    this.overlay.setAttribute('aria-hidden', 'true');
    this.element = this.overlay.querySelector('.modal');
    if (!this.element) throw new Error('Le template ne contient pas de fenêtre modale.');
    this.element.className = `modal modal-${this.size}`;
    this.element.setAttribute('role', 'dialog');
    this.element.setAttribute('aria-modal', 'true');
    this.element.tabIndex = -1;
    const title = this.element.querySelector('.modal-header h2');
    if (title) { title.id = `${this.id}-title`; title.textContent = this.title; this.element.setAttribute('aria-labelledby', title.id); }
    setContent(this.element.querySelector('.modal-body'), this.content);
    const footer = this.element.querySelector('.modal-footer');
    if (footer) { setContent(footer, this.footer); if (!this.footer) footer.remove(); }
    document.body.append(this.overlay);
    this.attachEvents();
    renderIcons();
  }

  attachEvents() {
    this.overlay.addEventListener('click', (event) => {
      const target = event.target instanceof Element ? event.target : null;
      if (target?.closest('.modal-close')) { this.close(); return; }
      const confirm = target?.closest('[data-confirm]');
      if (confirm && this.element.contains(confirm)) { this.onConfirm?.(event); return; }
      if (this.closeOnOverlay && target && !this.element.contains(target)) this.close();
    }, { signal: this.abortController.signal });
    document.addEventListener('keydown', (event) => {
      if (!this.opened) return;
      if (event.key === 'Escape') { event.preventDefault(); this.close(); return; }
      if (event.key !== 'Tab') return;
      const focusable = [...this.element.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')];
      if (!focusable.length) { event.preventDefault(); this.element.focus(); return; }
      const first = focusable[0]; const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    }, { signal: this.abortController.signal });
  }

  open() {
    if (this.destroyed || this.opened) return;
    this.triggerElement = document.activeElement;
    this.previousOverflow = document.body.style.overflow;
    this.overlay.classList.add('active');
    this.overlay.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    this.opened = true;
    (this.overlay.querySelector('.modal-close') || this.element).focus();
  }

  close() {
    if (!this.opened) return;
    this.overlay.classList.remove('active');
    this.overlay.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = this.previousOverflow;
    this.opened = false;
    if (this.triggerElement?.isConnected) this.triggerElement.focus();
    this.onClose?.();
  }

  isOpen() { return this.opened; }
  setContent(content) { this.content = content; setContent(this.element?.querySelector('.modal-body'), content); }
  setTitle(title) {
    this.title = title;
    const heading = this.element?.querySelector('.modal-header h2');
    if (heading) heading.textContent = title;
  }
  async setFooter(footer) {
    this.footer = footer;
    let element = this.element?.querySelector('.modal-footer');
    if (!footer) { element?.remove(); return; }
    if (!element) { element = document.createElement('div'); element.className = 'modal-footer'; this.element.append(element); }
    setContent(element, footer);
  }
  destroy() {
    if (this.destroyed) return;
    this.close();
    this.destroyed = true;
    this.abortController.abort();
    this.overlay?.remove();
  }
}
