import { describe, expect, it, vi } from 'vitest';
import { AuthService } from '../../src/services/auth.js';
import { ApiError } from '../../src/services/api.js';

describe('session d’authentification frontend', () => {
  it('restaure l’identité côté serveur sans jeton navigateur', async () => {
    const client = { get: vi.fn().mockResolvedValue({ id: '1', username: 'admin' }), clearCsrfToken: vi.fn() };
    const auth = new AuthService(client);
    await expect(auth.refresh()).resolves.toEqual({ id: '1', username: 'admin' });
    expect(auth.user.username).toBe('admin');
  });

  it('traite un 401 de session comme une absence de connexion', async () => {
    const client = { get: vi.fn().mockRejectedValue(new ApiError(401, 'Session absente')), clearCsrfToken: vi.fn() };
    const auth = new AuthService(client);
    await expect(auth.refresh()).resolves.toBeNull();
    expect(auth.user).toBeNull();
    expect(client.clearCsrfToken).toHaveBeenCalledOnce();
  });

  it('garde uniquement le profil en mémoire et efface le CSRF à la déconnexion', async () => {
    const client = {
      post: vi.fn().mockResolvedValue(null),
      clearCsrfToken: vi.fn(),
    };
    const auth = new AuthService(client);
    auth.user = { id: '1' };
    await auth.logout();
    expect(client.post).toHaveBeenCalledWith('/auth/logout');
    expect(auth.user).toBeNull();
    expect(client.clearCsrfToken).toHaveBeenCalledOnce();
  });
});
