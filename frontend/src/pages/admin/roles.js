import { administrationApi } from '../../services/api.js';
import { auth } from '../../services/auth.js';

const el = (tag, text, cls) => { const n = document.createElement(tag); if (text != null) n.textContent = text; if (cls) n.className = cls; return n; };

export default async function renderRoles(container) {
  const page = el('section', null, 'admin-page');
  page.append(el('div', null, 'page-intro'));
  page.firstChild.append(el('p', 'ADMINISTRATION', 'eyebrow'), el('h2', 'Rôles et permissions'), el('p', 'Catalogue fourni par le backend. La modification des associations rôle-permission n’est pas exposée par l’API.'));
  const grid = el('div', null, 'grid grid-cols-2 gap-6 roles-grid');
  const roleCard = el('section', null, 'card'); roleCard.append(el('h3', 'Rôles disponibles'));
  const permCard = el('section', null, 'card'); permCard.append(el('h3', 'Permissions disponibles'));
  const roleList = el('div', 'Chargement…', 'definition-list'); const permList = el('div', 'Chargement…', 'permission-list');
  roleCard.append(roleList); permCard.append(permList); grid.append(roleCard, permCard); page.append(grid);
  const note = el('p', 'Consultation uniquement : les endpoints exposent le catalogue, sans opérations de création ni d’affectation.', 'data-integrity-note'); page.append(note); container.replaceChildren(page);
  const jobs = [];
  if (auth.user?.permissions?.includes('roles.read')) jobs.push(administrationApi.roles().then((roles) => { roleList.replaceChildren(...roles.map((role) => { const row = el('article', null, 'definition-row'); row.append(el('strong', role.name), el('span', role.description || 'Aucune description fournie')); return row; })); }).catch((error) => { roleList.textContent = error.message || 'Rôles indisponibles.'; }));
  else roleList.textContent = 'Votre session ne dispose pas de roles.read.';
  if (auth.user?.permissions?.includes('permissions.read')) jobs.push(administrationApi.permissions().then((permissions) => { permList.replaceChildren(...permissions.map((permission) => { const row = el('article', null, 'permission-row'); row.append(el('code', permission.code), el('span', permission.description || '')); return row; })); }).catch((error) => { permList.textContent = error.message || 'Permissions indisponibles.'; }));
  else permList.textContent = 'Votre session ne dispose pas de permissions.read.';
  await Promise.all(jobs);
}
