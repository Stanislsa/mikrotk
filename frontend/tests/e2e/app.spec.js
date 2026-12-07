import { expect, test } from '@playwright/test';

test('une route protégée exige une session et propose le formulaire de connexion', async ({ page }) => {
  await page.goto('/dashboard');
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole('heading', { name: 'Connexion' })).toBeVisible();
  await expect(page.getByLabel("Nom d'utilisateur")).toBeVisible();
  await expect(page.getByLabel('Mot de passe')).toHaveAttribute('type', 'password');
});

test('une route inconnue ne contourne pas la protection de session', async ({ page }) => {
  await page.goto('/route-inconnue');
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole('heading', { name: 'Connexion' })).toBeVisible();
});

test('les composants structurels se chargent en développement et restent sûrs', async ({ page }) => {
  await page.goto('http://127.0.0.1:5173/tests/fixtures/components.html');
  await page.waitForFunction(() => Boolean(window.fixture));
  await expect(page.locator('#sidebar img, #header img, #card img, .modal-overlay img')).toHaveCount(0);
  await expect(page.locator('#card')).toContainText('Enregistrer');
  await expect(page.locator('#table .tabulator-cell')).toContainText('Routeur de test');
  await page.locator('#sidebar a').click();
  await expect.poll(() => page.evaluate(() => window.fixture.events.nav.length)).toBe(1);
  await page.evaluate(() => window.fixture.table.setData([{ name: 'Routeur actualisé' }]));
  await expect(page.locator('#table .tabulator-cell')).toContainText('Routeur actualisé');
  await page.locator('#sidebar').evaluate(() => window.fixture.sidebar.updateItems([{ id: 'safe2', label: 'Mis à jour', href: '/dashboard' }]));
  await page.locator('#sidebar a').click();
  await expect.poll(() => page.evaluate(() => window.fixture.events.nav.length)).toBe(2);
  await page.locator('#header').evaluate(() => Promise.all([window.fixture.header.setHeading('Nouveau', 'Sous-titre'), window.fixture.header.setHeading('Encore', '')]));
  await page.getByRole('button', { name: 'Action sûre' }).click();
  await expect.poll(() => page.evaluate(() => window.fixture.events.header)).toBe(1);
  await page.locator('#card').evaluate((element) => element.querySelector('[data-action="save"]').click());
  await expect.poll(() => page.evaluate(() => window.fixture.events.card)).toBe(1);
  await page.getByRole('button', { name: 'Ouvrir la fenêtre' }).click();
  await expect(page.getByRole('dialog', { name: 'Confirmation' })).toBeVisible();
  await page.getByRole('button', { name: 'Confirmer' }).click();
  await expect.poll(() => page.evaluate(() => window.fixture.events.confirmed)).toBe(1);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toBeHidden();
  await expect(page.getByRole('button', { name: 'Ouvrir la fenêtre' })).toBeFocused();
  await page.getByRole('button', { name: 'Ouvrir la fenêtre' }).click();
  await page.locator('.modal-overlay').click({ position: { x: 2, y: 2 } });
  await expect(page.getByRole('dialog')).toBeHidden();
  await page.evaluate(() => {
    window.fixture.modal.destroy(); window.fixture.table.destroy();
    window.fixture.sidebar.destroy(); window.fixture.header.destroy(); window.fixture.card.destroy();
  });
  await page.evaluate(() => window.fixture.notification.show('<img src=x>', { duration: 0 }));
  await expect(page.locator('.notification img')).toHaveCount(0);
  await expect(page.locator('.notification-message')).toContainText('<img src=x>');
  await page.evaluate(() => { window.fixture.notification.clear(); window.fixture.notification.destroy(); });
  await expect(page.locator('.notification-message')).toHaveCount(0);
  await expect(page.locator('.notification img')).toHaveCount(0);
});

test('le dashboard et les comptes utilisent les réponses API de test et restent utilisables sur mobile', async ({ page }) => {
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request(); const url = new URL(request.url()); const path = url.pathname.replace('/api/v1', '');
    if (path === '/auth/me') return route.fulfill({ json: { id: 'test-user', username: 'fixture.admin', display_name: 'Administrateur de test', is_active: true, roles: ['admin'], permissions: ['users.read', 'users.manage', 'roles.read', 'roles.manage', 'permissions.read'] } });
    if (path === '/health') return route.fulfill({ json: { status: 'ok', service: 'mikrotik-manager-api' } });
    if (path === '/roles') return route.fulfill({ json: [{ id: 'test-role', name: 'admin', description: 'Rôle de test' }] });
    if (path === '/auth/csrf') return route.fulfill({ json: { csrf_token: 'test-csrf' } });
    if (path === '/users' && request.method() === 'GET') return route.fulfill({ json: { items: [{ id: 'test-account', username: 'fixture.operator', display_name: 'Compte de test', is_active: true, created_at: '2026-01-01T00:00:00Z', role_names: ['operator'] }], total: 1, limit: 50, offset: 0 } });
    if (path === '/users' && request.method() === 'POST') return route.fulfill({ status: 201, json: { id: 'created-test-user', username: 'fixture.new', display_name: 'Nouveau compte de test', is_active: true, created_at: '2026-01-02T00:00:00Z', role_names: [] } });
    return route.fulfill({ status: 404, json: { detail: 'Route absente du scénario de test.' } });
  });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { name: 'Bonjour Administrateur de test' })).toBeVisible();
  await expect(page.locator('.metric-value')).toHaveText('Opérationnelle');
  await expect(page.getByText('En attente de connexion API').first()).toBeVisible();
  await page.getByRole('link', { name: 'Comptes' }).click();
  await expect(page.getByRole('heading', { name: 'Comptes administrateurs' })).toBeVisible();
  await expect(page.getByLabel('Nom affiché de fixture.operator')).toHaveValue('Compte de test');
  await page.getByLabel('Nom affiché', { exact: true }).fill('Nouveau compte de test');
  await page.getByLabel('Identifiant', { exact: true }).fill('fixture.new');
  await page.getByLabel('Mot de passe · 12 caractères minimum').fill('motdepasse-test-securise');
  await page.getByRole('button', { name: 'Créer le compte' }).click();
  await expect(page.getByText('Compte créé.')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test('le module Routeurs identifie la simulation et lit les données via les contrats API', async ({ page }) => {
  const calls = [];
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request(); const url = new URL(request.url()); const path = url.pathname.replace('/api/v1', '');
    calls.push({ path, method: request.method() });
    if (path === '/auth/me') return route.fulfill({ json: {
      id: 'test-user', username: 'fixture.admin', display_name: 'Administrateur de test', is_active: true,
      roles: ['admin'], permissions: ['routers.read', 'routers.manage', 'router.config.read', 'router.config.write'],
    } });
    if (path === '/routers' && request.method() === 'GET') return route.fulfill({ json: [{
      id: 'mock-router-1', name: 'Routeur de simulation', host: '192.0.2.10', port: 8728, username: 'demo',
      is_active: true, is_mock: true, last_connected_at: null, last_error: null,
      created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z',
    }] });
    if (path === '/routers/mock-router-1' && request.method() === 'GET') return route.fulfill({ json: {
      id: 'mock-router-1', name: 'Routeur de simulation', host: '192.0.2.10', port: 8728, username: 'demo',
      is_active: true, is_mock: true, last_connected_at: null, last_error: null,
      created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z',
    } });
    if (path === '/routers/mock-router-1/system-info') return route.fulfill({ json: {
      router_id: 'mock-router-1', is_mock: true, board_name: 'Routeur de simulation', version: 'SIMULÉ',
      cpu: 'SIMULÉ', memory_bytes: null, free_memory_bytes: null, uptime_seconds: null,
    } });
    if (path === '/routers/mock-router-1/interfaces') return route.fulfill({ json: [{
      name: 'ether1', type: 'ether', is_running: true, is_enabled: true, mtu: 1500, mac_address: '02:00:00:00:00:01',
    }] });
    if (path === '/auth/csrf') return route.fulfill({ json: { csrf_token: 'test-csrf' } });
    return route.fulfill({ status: 404, json: { detail: 'Route absente du scénario de test.' } });
  });
  await page.goto('/routers');
  await expect(page.getByText('Routeur de simulation', { exact: true }).first()).toBeVisible();
  await expect(page.getByText('SIMULÉ')).toBeVisible();
  await page.getByRole('button', { name: 'Détails' }).click();
  await expect(page.getByRole('dialog', { name: 'Routeur de simulation' })).toBeVisible();
  await expect(page.getByText('Aucune connexion à un équipement physique.')).toBeVisible();
  await expect(page.getByText('ether1')).toBeVisible();
  expect(calls.some(({ path }) => path.includes('test-connection'))).toBe(false);
});
