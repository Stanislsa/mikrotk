import { storage, STORAGE_KEYS } from '../utils/storage.js';

const el = (tag, text, cls) => { const n = document.createElement(tag); if (text != null) n.textContent = text; if (cls) n.className = cls; return n; };

export default function renderSettings(container) {
  const page = el('section', null, 'admin-page');
  const intro = el('div', null, 'page-intro'); intro.append(el('p', 'PRÉFÉRENCES', 'eyebrow'), el('h2', 'Préférences d’affichage'), el('p', 'Le thème choisi est enregistré localement sur cet appareil.'));
  const card = el('section', null, 'card preference-card'); card.append(el('h3', 'Apparence'));
  const label = el('label', null, 'theme-preference'); label.htmlFor = 'theme-select'; label.append(el('span', 'Thème de l’interface'));
  const select = el('select', null, 'input'); select.id = 'theme-select'; const currentTheme = storage.get(STORAGE_KEYS.THEME, 'light'); select.append(...[['light','Clair'],['dark','Sombre']].map(([value,text]) => { const o=el('option',text); o.value=value; o.selected=currentTheme === value; return o; }));
  select.addEventListener('change', () => { const dark = select.value === 'dark'; document.documentElement.classList.toggle('dark', dark); storage.set(STORAGE_KEYS.THEME, select.value); });
  label.append(select); card.append(label, el('p', 'Les préférences sont stockées dans le navigateur et ne sont pas synchronisées par l’API.', 'data-integrity-note'));
  page.append(intro, card); container.replaceChildren(page);
}

