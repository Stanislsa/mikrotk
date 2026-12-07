import { administrationApi, usersApi } from '../../services/api.js';
import { auth } from '../../services/auth.js';
import { notify } from '../../components/notification.js';

const el = (tag, text, cls) => { const n = document.createElement(tag); if (text != null) n.textContent = text; if (cls) n.className = cls; return n; };
const field = (id, label, control) => { control.id = id; const wrap = el('div', null, 'form-field'); const caption = el('label', label); caption.htmlFor = id; wrap.append(caption, control); return wrap; };
const date = (value) => value ? new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium' }).format(new Date(value)) : '—';

export default async function renderUsers(container) {
  const abort = new AbortController();
  let disposed = false; let loadSequence = 0; let debounceTimer = null;
  const canManage = auth.user?.permissions?.includes('users.manage');
  const page = el('section', null, 'admin-page');
  const heading = el('div', null, 'page-intro'); heading.append(el('p', 'ADMINISTRATION', 'eyebrow'), el('h2', 'Comptes administrateurs'), el('p', 'Consultez et gérez les comptes selon les permissions de votre session.'));
  const toolbar = el('div', null, 'table-toolbar');
  const search = el('input', null, 'input search-input'); search.type = 'search'; search.placeholder = 'Rechercher un compte'; search.setAttribute('aria-label', 'Rechercher un compte');
  const refresh = el('button', 'Actualiser', 'btn btn-secondary'); refresh.type = 'button'; toolbar.append(search, refresh);
  const status = el('p', 'Chargement des comptes…', 'inline-status'); status.setAttribute('role', 'status');
  const tableWrap = el('div', null, 'table-wrap');
  const table = el('table', null, 'data-table');
  const thead = el('thead'); const headRow = el('tr'); ['Nom', 'Identifiant', 'Rôles', 'État', 'Créé le', ...(canManage ? ['Actions'] : [])].forEach((name) => headRow.append(el('th', name))); thead.append(headRow); table.append(thead);
  const tbody = el('tbody'); table.append(tbody); tableWrap.append(table);
  const pagination = el('div', null, 'pagination-controls');
  const previous = el('button', 'Précédent', 'btn btn-secondary btn-sm'); previous.type = 'button';
  const pageLabel = el('span', '');
  const next = el('button', 'Suivant', 'btn btn-secondary btn-sm'); next.type = 'button';
  pagination.append(previous, pageLabel, next);
  page.append(heading);
  if (canManage) {
    const form = el('form', null, 'create-user-form card'); form.append(el('h3', 'Créer un compte'));
    const name = el('input', null, 'input'); name.name = 'display_name'; name.required = true; name.maxLength = 128;
    const username = el('input', null, 'input'); username.name = 'username'; username.required = true; username.minLength = 3; username.maxLength = 64; username.pattern = '[a-zA-Z0-9_.-]+'; username.autocomplete = 'username';
    const password = el('input', null, 'input'); password.type = 'password'; password.name = 'password'; password.required = true; password.minLength = 12; password.maxLength = 128; password.autocomplete = 'new-password';
    const roles = el('select', null, 'input'); roles.name = 'role_id'; const empty = el('option', 'Aucun rôle'); empty.value = ''; roles.append(empty);
    if (auth.user?.permissions?.includes('roles.read')) {
      try { (await administrationApi.roles()).forEach((role) => { const option = el('option', role.name); option.value = role.id; roles.append(option); }); }
      catch { roles.disabled = true; roles.title = 'Liste des rôles indisponible'; }
    } else roles.disabled = true;
    const submit = el('button', 'Créer le compte', 'btn btn-primary'); submit.type = 'submit';
    form.append(field('user-display-name','Nom affiché',name), field('user-username','Identifiant',username), field('user-password','Mot de passe · 12 caractères minimum',password), field('user-role','Rôle initial',roles), submit); page.append(form);
    form.addEventListener('submit', async (event) => {
      event.preventDefault(); if (!form.reportValidity()) return;
      submit.disabled = true;
      try {
        const roleId = roles.value;
        await usersApi.create({ display_name: name.value, username: username.value, password: password.value, role_ids: roleId ? [roleId] : [] });
        form.reset(); notify.success('Compte créé.'); await load();
      } catch (error) { notify.error(error.message || 'Création impossible.'); }
      finally { submit.disabled = false; }
    }, { signal: abort.signal });
  }
  page.append(toolbar, status, tableWrap, pagination); container.replaceChildren(page);

  let query = ''; let offset = 0; const limit = 50;
  async function load() {
    const sequence = ++loadSequence;
    status.textContent = 'Chargement des comptes…'; tbody.replaceChildren();
    try {
      const result = await usersApi.list({ limit, offset, search: query || undefined });
      if (disposed || sequence !== loadSequence) return;
      const first = result.total ? offset + 1 : 0; const last = Math.min(offset + result.items.length, result.total);
      status.textContent = `Affichage ${first}–${last} sur ${result.total} compte${result.total === 1 ? '' : 's'}`;
      pageLabel.textContent = `${Math.floor(offset / limit) + 1} / ${Math.max(1, Math.ceil(result.total / limit))}`;
      previous.disabled = offset === 0; next.disabled = offset + limit >= result.total;
      result.items.forEach((user) => {
        const tr = el('tr'); const nameCell = el('td');
        if (canManage) { const input = el('input', null, 'input compact-input'); input.value = user.display_name; input.maxLength = 128; input.setAttribute('aria-label', `Nom affiché de ${user.username}`); nameCell.append(input); nameCell.dataset.name = 'editable'; }
        else nameCell.textContent = user.display_name;
        tr.append(nameCell, el('td', user.username, 'mono-cell'), el('td', (user.role_names || []).join(', ') || '—'));
        tr.append(el('td', user.is_active ? 'Actif' : 'Désactivé', `status-tag ${user.is_active ? 'status-ready' : ''}`), el('td', date(user.created_at)));
        if (canManage) {
          const actions = el('td', null, 'row-actions');
          const update = el('button', 'Enregistrer', 'btn btn-secondary btn-sm'); update.type = 'button'; update.dataset.action = 'update'; update.dataset.id = user.id;
          const toggle = el('button', user.is_active ? 'Désactiver' : 'Réactiver', user.is_active ? 'btn btn-danger btn-sm' : 'btn btn-secondary btn-sm'); toggle.type = 'button'; toggle.dataset.action = 'toggle'; toggle.dataset.id = user.id; toggle.dataset.active = String(user.is_active);
          actions.append(update, toggle); tr.append(actions);
        }
        tbody.append(tr);
      });
      if (!result.items.length) { const row = el('tr'); const cell = el('td', 'Aucun compte ne correspond à cette recherche.'); cell.colSpan = canManage ? 6 : 5; row.append(cell); tbody.append(row); }
    } catch (error) { if (!disposed && sequence === loadSequence) status.textContent = error.message || 'Impossible de charger les comptes.'; }
  }
  search.addEventListener('input', () => { query = search.value.trim(); offset = 0; clearTimeout(debounceTimer); debounceTimer = setTimeout(() => void load(), 250); }, { signal: abort.signal });
  previous.addEventListener('click', () => { offset = Math.max(0, offset - limit); void load(); }, { signal: abort.signal });
  next.addEventListener('click', () => { offset += limit; void load(); }, { signal: abort.signal });
  refresh.addEventListener('click', () => void load(), { signal: abort.signal });
  table.addEventListener('click', async (event) => {
    const button = event.target.closest('button[data-action]'); if (!button) return;
    button.disabled = true;
    try {
      if (button.dataset.action === 'update') {
        const value = button.closest('tr').querySelector('[data-name="editable"] input').value.trim();
        if (!value) throw new Error('Le nom affiché est requis.');
        await usersApi.update(button.dataset.id, { display_name: value }); notify.success('Compte mis à jour.');
      } else if (button.dataset.action === 'toggle') {
        if (button.dataset.confirmed !== 'true') {
          button.dataset.confirmed = 'true'; button.textContent = button.dataset.active === 'true' ? 'Confirmer désactivation' : 'Confirmer réactivation';
          button.disabled = false; return;
        }
        const isActive = button.dataset.active === 'true';
        await usersApi.update(button.dataset.id, { is_active: !isActive }); notify.success(isActive ? 'Compte désactivé.' : 'Compte réactivé.');
      }
      await load();
    } catch (error) { notify.error(error.message || 'Opération impossible.'); button.disabled = false; }
  }, { signal: abort.signal });
  await load();
  return () => { disposed = true; clearTimeout(debounceTimer); abort.abort(); };
}
