/**
 * Local Storage Utilities
 * Wrapper for localStorage with error handling
 */

const STORAGE_PREFIX = 'mikrotik_manager_';

class Storage {
  constructor() {
    this.available = this.checkAvailability();
  }

  checkAvailability() {
    try {
      const test = '__storage_test__';
      localStorage.setItem(test, test);
      localStorage.removeItem(test);
      return true;
    } catch (e) {
      console.warn('LocalStorage not available:', e);
      return false;
    }
  }

  getKey(key) {
    return STORAGE_PREFIX + key;
  }

  set(key, value) {
    if (!this.available) return false;
    
    try {
      const serialized = JSON.stringify(value);
      localStorage.setItem(this.getKey(key), serialized);
      return true;
    } catch (e) {
      console.error('Failed to set localStorage:', e);
      return false;
    }
  }

  get(key, defaultValue = null) {
    if (!this.available) return defaultValue;
    
    try {
      const item = localStorage.getItem(this.getKey(key));
      if (item === null) return defaultValue;
      return JSON.parse(item);
    } catch (e) {
      console.error('Failed to get localStorage:', e);
      return defaultValue;
    }
  }

  remove(key) {
    if (!this.available) return false;
    
    try {
      localStorage.removeItem(this.getKey(key));
      return true;
    } catch (e) {
      console.error('Failed to remove from localStorage:', e);
      return false;
    }
  }

  clear() {
    if (!this.available) return false;
    
    try {
      Object.keys(localStorage)
        .filter(key => key.startsWith(STORAGE_PREFIX))
        .forEach(key => localStorage.removeItem(key));
      return true;
    } catch (e) {
      console.error('Failed to clear localStorage:', e);
      return false;
    }
  }
}

export const storage = new Storage();

// Common storage keys
export const STORAGE_KEYS = {
  TOKEN: 'auth_token',
  USER: 'user',
  THEME: 'theme',
  SIDEBAR_COLLAPSED: 'sidebar_collapsed',
  PREFERENCES: 'preferences',
};
