import { interfacesApi, routersApi } from '../../services/api.js';
import { auth } from '../../services/auth.js';
import { Modal } from '../../components/modal.js';
import { notify } from '../../components/notification.js';
import { renderIcons } from '../../utils/icons.js';

const el = (tag, text, className) => {
  const element = document.createElement(tag);
  if (text != null) element.textContent = text;
  if (className) element.className = className;
  return element;
};
const can = (permission) => auth.user?.permissions?.includes(permission) === true;
const formatDate = (value) => value ? new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) : '—';
const formatBytes = (value) => value == null ? '—' : (value / 1024 / 1024).toLocaleString('fr-FR', { maximumFractionDigits: 0 }) + ' Mo';

function inputField(form, { id, label, value = '', type = 'text', required = false, min, max, autocomplete }) {
  const wrapper = el('div', null, 'form-field');
  const input = el('input', null, 'input');
  input.id = id; input.name = id; input.type = type; input.value = value; input.required = required;
  if (min != null) input.min = String(min);
  if (max != null && type === 'number') input.max = String(max);
  if (max != null && type !== 'number') input.maxLength = Number(max);
  if (autocomplete) input.autocomplete = autocomplete;
  const caption = el('label', label); caption.htmlFor = id;
  wrapper.append(caption, input); form.append(wrapper);
  return input;
}

async function createModal(title, contentNode, size = 'large') {
  const modal = new Modal({ title, size, content: '' });
  modal.pageEvents = new AbortController();
  modal.onClose = () => { modal.pageEvents.abort(); modal.destroy(); };
  await modal.ready;
  modal.element.querySelector('.modal-body').replaceChildren(contentNode);
  modal.open();
  return modal;
}

export default async function renderRouters(container) {
  const abort = new AbortController();
  let disposed = false; let requestSequence = 0; let debounce = null; let query = '';
  const canManage = can('routers.manage');
  const canReadConfig = can('router.config.read');
  const page = el('section', null, 'routers-page');
  const intro = el('div', null, 'page-intro');
  intro.append(el('p', 'INFRASTRUCTURE', 'eyebrow'), el('h2', 'Routeurs MikroTik'), el('p', 'Inventaire des équipements enregistrés et état de leur dernière vérification.'));
  const toolbar = el('div', null, 'table-toolbar router-toolbar');
  const search = el('input', null, 'input search-input'); search.type = 'search'; search.placeholder = 'Rechercher par nom, hôte ou identifiant'; search.setAttribute('aria-label', 'Rechercher les routeurs');
  const controls = el('div', null, 'router-toolbar-actions');
  const refresh = el('button', 'Actualiser', 'btn btn-secondary'); refresh.type = 'button'; controls.append(refresh);
  if (canManage) { const add = el('button', 'Ajouter un routeur', 'btn btn-primary'); add.type = 'button'; add.dataset.action = 'add'; controls.append(add); }
  toolbar.append(search, controls);
  const status = el('p', 'Chargement des routeurs…', 'inline-status'); status.setAttribute('role', 'status');
  const wrap = el('div', null, 'table-wrap');
  const table = el('table', null, 'data-table router-table');
  const thead = el('thead'); const head = el('tr');
  ['Nom', 'Hôte', 'Port', 'État', 'Dernière connexion', ...(canManage || canReadConfig ? ['Actions'] : [])]
    .forEach((label) => { const th = el('th', label); th.scope = 'col'; head.append(th); });
  thead.append(head); table.append(thead);
  const tbody = el('tbody'); table.append(tbody); wrap.append(table);
  page.append(intro, toolbar, status, wrap);
  container.replaceChildren(page);

  async function load() {
    const sequence = ++requestSequence;
    status.textContent = 'Chargement des routeurs…'; tbody.replaceChildren();
    try {
      const routers = await routersApi.list({ search: query || undefined });
      if (disposed || sequence !== requestSequence) return;
      status.textContent = routers.length + ' routeur' + (routers.length === 1 ? '' : 's') + ' enregistré' + (routers.length === 1 ? '' : 's');
      routers.forEach((router) => {
        const row = el('tr');
        const nameCell = el('td', null, 'router-name-cell');
        nameCell.append(el('strong', router.name));
        if (router.is_mock) nameCell.append(el('span', 'SIMULÉ', 'simulation-tag'));
        row.append(nameCell, el('td', router.host, 'mono-cell'), el('td', String(router.port), 'mono-cell'));
        const state = el('td', null, 'router-state-cell');
        state.append(el('span', router.is_active ? (router.last_error ? 'À vérifier' : 'Actif') : 'Désactivé', 'status-tag ' + (router.is_active && !router.last_error ? 'status-ready' : '')));
        if (router.last_error) state.append(el('small', router.last_error === 'connection_failed' ? 'Dernier test en échec' : 'Dernière opération en échec'));
        row.append(state, el('td', formatDate(router.last_connected_at)));
        if (canManage || canReadConfig) {
          const actions = el('td', null, 'row-actions router-actions');
          if (canReadConfig) { const details = el('button', 'Détails', 'btn btn-secondary btn-sm'); details.type = 'button'; details.dataset.action = 'details'; details.dataset.id = router.id; actions.append(details); }
          if (canManage) {
            const test = el('button', 'Tester', 'btn btn-secondary btn-sm'); test.type = 'button'; test.dataset.action = 'test'; test.dataset.id = router.id;
            const edit = el('button', 'Modifier', 'btn btn-secondary btn-sm'); edit.type = 'button'; edit.dataset.action = 'edit'; edit.dataset.id = router.id;
            const remove = el('button', 'Supprimer', 'btn btn-danger btn-sm'); remove.type = 'button'; remove.dataset.action = 'delete'; remove.dataset.id = router.id;
            actions.append(test, edit, remove);
          }
          row.append(actions);
        }
        tbody.append(row);
      });
      if (!routers.length) {
        const empty = el('div', null, 'router-empty-state');
        empty.append(el('span', 'AUCUN ÉQUIPEMENT', 'eyebrow'), el('h3', query ? 'Aucun résultat' : 'Aucun routeur enregistré'), el('p', query ? 'Modifiez les termes de recherche.' : 'Ajoutez un routeur pour commencer. Aucun équipement ni état de connexion n’est simulé.'));
        const row = el('tr'); const cell = el('td'); cell.colSpan = canManage || canReadConfig ? 6 : 5; cell.append(empty); row.append(cell); tbody.append(row);
      }
    } catch (error) {
      if (!disposed && sequence === requestSequence) status.textContent = error.message || 'Impossible de charger les routeurs.';
    }
  }

  function closeModal(modal) { if (modal?.isOpen()) modal.close(); else modal?.destroy(); }

  async function showForm(router = null) {
    const form = el('form', null, 'router-form');
    const formId = 'router-form-' + globalThis.crypto.randomUUID();
    form.id = formId;
    const name = inputField(form, { id: formId + '-name', label: 'Nom du routeur', value: router?.name || '', max: 128, required: true });
    const host = inputField(form, { id: formId + '-host', label: 'Adresse IP ou nom DNS', value: router?.host || '', max: 255, required: true });
    const port = inputField(form, { id: formId + '-port', label: 'Port API', value: String(router?.port ?? 8728), type: 'number', min: 1, max: 65535, required: true });
    const username = inputField(form, { id: formId + '-username', label: 'Identifiant RouterOS', value: router?.username || '', max: 64, required: true, autocomplete: 'username' });
    const password = inputField(form, { id: formId + '-password', label: router ? 'Nouveau mot de passe (laisser vide pour conserver)' : 'Mot de passe RouterOS', type: 'password', max: 128, required: !router, autocomplete: 'new-password' });
    const options = el('div', null, 'router-form-options');
    const mock = el('input'); mock.type = 'checkbox'; mock.id = formId + '-mock'; mock.name = 'is_mock'; mock.checked = router?.is_mock === true;
    const mockLabel = el('label', 'Mode simulation'); mockLabel.htmlFor = mock.id;
    const active = el('input'); active.type = 'checkbox'; active.id = formId + '-active'; active.name = 'is_active'; active.checked = router?.is_active !== false;
    const activeLabel = el('label', 'Routeur actif'); activeLabel.htmlFor = active.id;
    const mockField = el('div', null, 'checkbox-field'); mockField.append(mock, mockLabel);
    const activeField = el('div', null, 'checkbox-field'); activeField.append(active, activeLabel);
    options.append(mockField, activeField); form.append(options);
    const help = el('p', router ? 'Le mot de passe n’est jamais relu ni affiché. Un champ vide conserve le secret enregistré.' : 'Les identifiants sont chiffrés avant leur stockage. Le mode simulation est signalé dans toute l’interface.', 'data-integrity-note');
    const transportWarning = el('p', '', 'router-transport-warning');
    const updateTransportWarning = () => {
      const physical = !mock.checked && Number(port.value) === 8728;
      transportWarning.textContent = physical
        ? 'Attention : le port API 8728 utilise une connexion sans chiffrement TLS. Préférez le port 8729 avec un certificat valide.'
        : '';
      transportWarning.hidden = !physical;
    };
    port.addEventListener('input', updateTransportWarning);
    mock.addEventListener('change', updateTransportWarning);
    updateTransportWarning();
    form.append(help, transportWarning);
    const footer = el('div', null, 'modal-actions');
    const cancel = el('button', 'Annuler', 'btn btn-secondary'); cancel.type = 'button';
    const submit = el('button', router ? 'Enregistrer' : 'Ajouter', 'btn btn-primary'); submit.type = 'submit'; submit.form = formId;
    footer.append(cancel, submit);
    const modal = await createModal(router ? 'Modifier le routeur' : 'Ajouter un routeur', form);
    modal.element.querySelector('.modal-footer').replaceChildren(footer);
    mock.addEventListener('change', () => { password.required = !router && !mock.checked; });
    renderIcons();
    cancel.addEventListener('click', () => closeModal(modal), { signal: modal.pageEvents.signal });
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (!form.reportValidity()) return;
      password.setCustomValidity('');
      submit.disabled = true;
      const payload = {
        name: name.value.trim(), host: host.value.trim(), port: Number(port.value),
        username: username.value.trim(), is_active: active.checked, is_mock: mock.checked,
      };
      if (password.value) payload.password = password.value;
      else if (!router && mock.checked) payload.password = '';
      try {
        if (router) await routersApi.update(router.id, payload);
        else await routersApi.create(payload);
        closeModal(modal);
        notify.success(router ? 'Routeur mis à jour.' : 'Routeur ajouté.');
        await load();
      } catch (error) { notify.error(error.message || 'Enregistrement du routeur impossible.'); }
      finally { submit.disabled = false; }
    }, { signal: modal.pageEvents.signal });
    name.focus();
  }

  async function showConfirmation(title, message, confirmText, action) {
    const content = el('div', null, 'confirm-content'); content.append(el('p', message));
    const footer = el('div', null, 'modal-actions');
    const cancel = el('button', 'Annuler', 'btn btn-secondary'); cancel.type = 'button';
    const confirm = el('button', confirmText, 'btn btn-danger'); confirm.type = 'button';
    footer.append(cancel, confirm);
    const modal = await createModal(title, content);
    modal.element.querySelector('.modal-footer').replaceChildren(footer);
    renderIcons();
    cancel.addEventListener('click', () => closeModal(modal), { signal: modal.pageEvents.signal });
    confirm.addEventListener('click', async () => {
      confirm.disabled = true;
      try { await action(); closeModal(modal); await load(); }
      catch (error) { notify.error(error.message || 'Opération impossible.'); confirm.disabled = false; }
    }, { signal: modal.pageEvents.signal });
  }

  async function showDetails(router) {
    const content = el('section', null, 'router-detail');
    const banner = el('div', null, 'router-detail-banner');
    banner.append(el('span', router.is_mock ? 'ENVIRONNEMENT SIMULÉ' : 'ÉQUIPEMENT ROUTEROS', 'eyebrow ' + (router.is_mock ? 'simulation-label' : '')));
    const detailStatus = el('p', 'Chargement des données du routeur…', 'inline-status'); detailStatus.setAttribute('role', 'status');
    const system = el('div', null, 'router-system-grid');
    const interfaces = el('div', null, 'router-interfaces');
    content.append(banner, detailStatus, system, interfaces);
    const modal = await createModal(router.name, content);
    try {
      const [info, rows] = await Promise.all([
        routersApi.systemInfo(router.id),
        canReadConfig ? interfacesApi.list(router.id) : Promise.resolve(null),
      ]);
      detailStatus.textContent = info.is_mock ? 'Résultats du simulateur — aucune connexion à un équipement physique.' : 'Informations retournées par le routeur.';
      const uptime = info.uptime_seconds == null ? '—' : Math.floor(info.uptime_seconds / 86400) + ' j ' + Math.floor((info.uptime_seconds % 86400) / 3600) + ' h';
      [['Modèle', info.board_name], ['Version RouterOS', info.version], ['CPU', info.cpu],
        ['Mémoire totale', formatBytes(info.memory_bytes)], ['Mémoire libre', formatBytes(info.free_memory_bytes)],
        ['Temps de fonctionnement', uptime]].forEach(([label, value]) => {
        const item = el('div', null, 'router-system-item'); item.append(el('span', label), el('strong', value || '—')); system.append(item);
      });
      if (rows) {
        interfaces.append(el('h3', 'Interfaces'));
        if (!rows.length) interfaces.append(el('p', 'Aucune interface retournée par le routeur.'));
        rows.forEach((item) => {
          const row = el('div', null, 'router-interface-row');
          row.append(el('strong', item.name), el('span', item.type), el('span', item.mac_address || '—', 'mono-cell'),
            el('span', (item.is_running ? 'En ligne' : 'Hors ligne') + ' · ' + (item.is_enabled ? 'Activée' : 'Désactivée'), 'status-tag ' + (item.is_running ? 'status-ready' : '')));
          if (can('router.config.write')) {
            const toggle = el('button', item.is_enabled ? 'Désactiver' : 'Activer', item.is_enabled ? 'btn btn-danger btn-sm' : 'btn btn-secondary btn-sm');
            toggle.type = 'button'; toggle.dataset.pending = 'false';
            toggle.addEventListener('click', async () => {
              if (toggle.dataset.pending !== 'true') { toggle.dataset.pending = 'true'; toggle.textContent = 'Confirmer ' + (item.is_enabled ? 'désactivation' : 'activation'); return; }
              toggle.disabled = true;
              try {
                if (item.is_enabled) await interfacesApi.disable(router.id, item.name);
                else await interfacesApi.enable(router.id, item.name);
                notify.success('Interface ' + item.name + ' mise à jour' + (info.is_mock ? ' (simulation).' : '.'));
                closeModal(modal); await showDetails(router);
              } catch (error) { notify.error(error.message || 'Modification de l’interface impossible.'); toggle.disabled = false; }
            }, { signal: modal.pageEvents.signal });
            row.append(toggle);
          }
          interfaces.append(row);
        });
      }
    } catch (error) { detailStatus.textContent = error.message || 'Les informations du routeur sont indisponibles.'; }
    renderIcons();
  }

  async function onAction(event) {
    const button = event.target.closest('button[data-action]');
    if (!button) return;
    if (button.dataset.action === 'add') { await showForm(); return; }
    const router = await routersApi.get(button.dataset.id).catch((error) => { notify.error(error.message); return null; });
    if (!router) return;
    if (button.dataset.action === 'edit') await showForm(router);
    if (button.dataset.action === 'details') await showDetails(router);
    if (button.dataset.action === 'test') {
      button.disabled = true; button.textContent = 'Test…';
      try {
        const result = await routersApi.testConnection(router.id);
        notify[result.success ? 'success' : 'warning'](result.message, { title: result.is_mock ? 'Simulation' : 'Test de connexion' });
        await load();
      } catch (error) { notify.error(error.message || 'Test de connexion impossible.'); }
      finally { button.disabled = false; }
    }
    if (button.dataset.action === 'delete') {
      await showConfirmation(
        'Supprimer le routeur',
        'Supprimer « ' + router.name + ' » de l’inventaire ? Cette action ne modifie pas l’équipement MikroTik.',
        'Supprimer',
        async () => { await routersApi.delete(router.id); notify.success('Routeur supprimé de l’inventaire.'); },
      );
    }
  }

  page.addEventListener('click', (event) => { void onAction(event); }, { signal: abort.signal });
  search.addEventListener('input', () => {
    query = search.value.trim(); clearTimeout(debounce);
    debounce = setTimeout(() => { void load(); }, 250);
  }, { signal: abort.signal });
  refresh.addEventListener('click', () => { void load(); }, { signal: abort.signal });
  await load();
  return () => { disposed = true; requestSequence += 1; clearTimeout(debounce); abort.abort(); };
}
