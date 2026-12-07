const el = (tag, text, cls) => { const n = document.createElement(tag); if (text != null) n.textContent = text; if (cls) n.className = cls; return n; };

export default function renderUnavailable(container, { route } = {}) {
  const page = el('section', null, 'unavailable-page');
  const eyebrow = el('p', 'MODULE EN ATTENTE', 'eyebrow');
  const title = el('h2', route?.title || 'Fonctionnalité indisponible');
  const summary = el('p', 'Cette fonction sera activée lorsque son contrat sera implémenté côté backend. Aucun appareil ni aucune opération ne sont simulés.', 'unavailable-lead');
  const card = el('article', null, 'card endpoint-card'); card.append(el('span', 'ENDPOINT REQUIS', 'eyebrow'), el('code', `GET /api/v1${route?.endpoint || '/…'}`), el('p', 'Les opérations de création, modification et suppression nécessiteront également des endpoints dédiés, protégés par authentification, CSRF et permissions.'));
  page.append(eyebrow, title, summary, card); container.replaceChildren(page);
}
