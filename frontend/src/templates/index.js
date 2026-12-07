import sidebar from './sidebar.html?raw';
import header from './header.html?raw';
import card from './card.html?raw';
import modal from './modal.html?raw';
import navItem from './nav-item.html?raw';
import dashboard from './dashboard.html?raw';

export const templates = Object.freeze({ sidebar, header, card, modal, navItem, dashboard });

export function getTemplate(name) {
  const value = templates[name];
  if (typeof value !== 'string') throw new Error(`Template inconnu : ${name}`);
  return value;
}
