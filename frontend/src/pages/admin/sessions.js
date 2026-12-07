import { administrationApi } from '../../services/api.js';
import { notify } from '../../components/notification.js';

const el = (tag, text, cls) => { const n = document.createElement(tag); if (text != null) n.textContent = text; if (cls) n.className = cls; return n; };
const format = (value) => value ? new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) : '—';

export default async function renderSessions(container) {
  const abort = new AbortController(); const page = el('section', null, 'admin-page');
  const intro = el('div', null, 'page-intro'); intro.append(el('p', 'SÉCURITÉ', 'eyebrow'), el('h2', 'Sessions actives'), el('p', 'Sessions associées à votre compte. Les adresses IP et les informations de navigateur ne sont pas fournies par l’API.'));
  const status = el('p', 'Chargement des sessions…', 'inline-status'); status.setAttribute('role', 'status');
  const wrap = el('div', null, 'table-wrap'); const table = el('table', null, 'data-table');
  const head = el('thead'); const tr = el('tr'); ['Créée le', 'Dernière activité', 'Expire le', 'État', ''].forEach((name) => tr.append(el('th', name))); head.append(tr); table.append(head);
  const body = el('tbody'); table.append(body); wrap.append(table); page.append(intro, status, wrap); container.replaceChildren(page);
  async function load() {
    status.textContent = 'Chargement des sessions…'; body.replaceChildren();
    try {
      const sessions = await administrationApi.sessions();
      const isLive = (session) => !session.revoked_at && new Date(session.expires_at).getTime() > Date.now();
      status.textContent = `${sessions.filter(isLive).length} session(s) active(s)`;
      sessions.forEach((session) => {
        const live = isLive(session);
        const state = !live ? (session.revoked_at ? 'Révoquée' : 'Expirée') : session.is_current ? 'Session actuelle' : 'Active';
        const row = el('tr'); row.append(el('td', format(session.created_at)), el('td', format(session.last_activity_at)), el('td', format(session.expires_at)), el('td', state, `status-tag ${live ? 'status-ready' : ''}`));
        const actionCell = el('td');
        if (!session.is_current && live) { const button = el('button', 'Révoquer', 'btn btn-danger btn-sm'); button.type = 'button'; button.dataset.id = session.id; actionCell.append(button); }
        else actionCell.textContent = session.is_current ? 'Utilisez Déconnexion pour terminer cette session.' : '—';
        row.append(actionCell); body.append(row);
      });
      if (!sessions.length) { const row = el('tr'); row.append(el('td', 'Aucune session.' )); body.append(row); }
    } catch (error) { status.textContent = error.message || 'Impossible de charger les sessions.'; }
  }
  body.addEventListener('click', async (event) => {
    const button = event.target.closest('button[data-id]'); if (!button) return;
    if (button.dataset.confirmed !== 'true') { button.dataset.confirmed = 'true'; button.textContent = 'Confirmer la révocation'; return; }
    button.disabled = true;
    try { await administrationApi.revokeSession(button.dataset.id); notify.success('Session révoquée.'); await load(); }
    catch (error) { notify.error(error.message || 'Révocation impossible.'); button.disabled = false; }
  }, { signal: abort.signal });
  await load(); return () => abort.abort();
}
