import { api, ApiError } from './api.js';

export class AuthService {
  constructor(apiClient = api) {
    this.api = apiClient;
    this.user = null;
  }

  async refresh() {
    try {
      this.user = await this.api.get('/auth/me');
      return this.user;
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        this.clear();
        return null;
      }
      throw error;
    }
  }

  async login(credentials) {
    const response = await this.api.post('/auth/login', credentials);
    this.user = response.user;
    this.api.setCsrfToken(response.csrf_token);
    return this.user;
  }

  async logout() {
    try {
      await this.api.post('/auth/logout');
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 401)) throw error;
    }
    this.clear();
  }

  clear() {
    this.user = null;
    this.api.clearCsrfToken();
  }
}

export const auth = new AuthService();
