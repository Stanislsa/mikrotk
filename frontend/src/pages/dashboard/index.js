import { healthCheck } from '../../services/api.js';
import { auth } from '../../services/auth.js';

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text != null) element.textContent = text;
  if (className) element.className = className;
  return element;
}

export default async function renderDashboard(container) {
  const page = node('section', null, 'dashboard');
  const intro = node('div', null, 'page-intro');
  intro.append(node('p', 'CENTRE DE CONTRÔLE', 'eyebrow'), node('h2', `Bonjour ${auth.user?.display_name || 'Administrateur'}`), node('p', 'État de la plateforme et accès aux fonctions disponibles.'));
  const grid = node('div', null, 'grid grid-cols-3 gap-6 dashboard-grid');
  const tiles = [
    ['API', 'Vérification en cours', 'API_PROCESS'],
    ['Routeurs', 'En attente de connexion API', 'ROUTER_API'],
    ['Interfaces réseau', 'En attente de connexion API', 'NETWORK_API'],
  ];
  const apiState = node('div', 'Vérification…', 'metric-value'); apiState.setAttribute('role', 'status');
  tiles.forEach(([title, value], index) => {
    const card = node('article', null, 'card metric-card');
    card.append(node('span', `0${index + 1}`, 'metric-index'), node('h3', title), index === 0 ? apiState : node('p', value, 'metric-note'));
    grid.append(card);
  });
  const section = node('section', null, 'dashboard-section');
  const sectionHead = node('div', null, 'section-heading');
  sectionHead.append(node('div', null, 'section-title'));
  sectionHead.firstChild.append(node('p', 'PÉRIMÈTRE ACTUEL', 'eyebrow'), node('h3', 'Services disponibles'));
  section.append(sectionHead);
  const details = node('div', null, 'service-list');
  [['Authentification', 'Comptes, sessions et permissions'], ['Gestion des utilisateurs', 'Liste paginée, recherche, création et désactivation selon vos droits'], ['Gestion des routeurs', 'Aucun endpoint disponible dans cette version de l’API']].forEach(([title, detail], i) => {
    const row = node('div', null, 'service-row');
    const marker = node('span', '', `service-marker ${i < 2 ? 'is-ready' : ''}`); marker.setAttribute('aria-hidden', 'true');
    row.append(marker, node('div', null, 'service-copy'));
    row.lastChild.append(node('strong', title), node('span', detail));
    row.append(node('span', i < 2 ? 'Disponible' : 'En attente', `status-tag ${i < 2 ? 'status-ready' : ''}`));
    details.append(row);
  });
  section.append(details);
  const note = node('p', 'Les compteurs, alertes et graphiques apparaîtront lorsqu’une API fournira ces données. Aucun état réseau n’est simulé.', 'data-integrity-note');
  page.append(intro, grid, section, note);
  container.replaceChildren(page);
  try {
    const health = await healthCheck();
    apiState.textContent = health?.status === 'ok' ? 'Opérationnelle' : 'Réponse inattendue';
    apiState.classList.add(health?.status === 'ok' ? 'is-good' : 'is-warning');
  } catch {
    apiState.textContent = 'Indisponible';
    apiState.classList.add('is-bad');
  }
}
