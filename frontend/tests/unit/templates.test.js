import { describe, expect, it } from 'vitest';
import { getTemplate, templates } from '../../src/templates/index.js';

describe('templates inclus dans le build Vite', () => {
  it('importe les six templates sans requête réseau', () => {
    expect(Object.keys(templates)).toEqual(['sidebar', 'header', 'card', 'modal', 'navItem', 'dashboard']);
    for (const template of Object.values(templates)) expect(template.trim().startsWith('<')).toBe(true);
  });
  it('signale clairement un nom inconnu', () => { expect(() => getTemplate('absent')).toThrow('Template inconnu'); });
});
